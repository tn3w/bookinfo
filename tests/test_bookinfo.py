import httpx
import pytest

import bookinfo
from bookinfo import BookInfo, BookInfoError


def make_client(handler, **options):
    client = BookInfo(**options)
    client.http = httpx.Client(
        base_url=client.http.base_url, transport=httpx.MockTransport(handler)
    )
    return client


def error_response(status, code="invalid_parameter", headers=None):
    body = {"error": {"code": code, "message": "nope"}}
    return httpx.Response(status, json=body, headers=headers)


@pytest.fixture(autouse=True)
def delays(monkeypatch):
    recorded = []
    monkeypatch.setattr(bookinfo, "sleep", recorded.append)
    return recorded


def test_search_sends_filters():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"results": [], "more": False})

    client = make_client(handler)
    client.search("dune", tag="fantasy", cover=True, year_to=1960)

    assert requests[0].url.path == "/api/v1/search"
    assert dict(requests[0].url.params) == {
        "q": "dune",
        "tag": "fantasy",
        "cover": "true",
        "year_to": "1960",
    }


def test_ids_are_comma_joined():
    seen = []

    def handler(request):
        seen.append(request.url.params)
        return httpx.Response(200, json={})

    client = make_client(handler)
    client.works([1, 2, 3])
    client.recommend((4, 5))
    client.isbns(["978-0-306-40615-7", "0306406152"])

    assert [params.get("ids") or params.get("isbns") for params in seen] == [
        "1,2,3",
        "4,5",
        "978-0-306-40615-7,0306406152",
    ]


def test_path_segments_are_quoted():
    paths = []

    def handler(request):
        paths.append(request.url.raw_path.decode())
        return httpx.Response(200, json={})

    client = make_client(handler)
    client.isbn("0-306/40615 2")
    client.check_isbn("abc")
    client.catalogue("de")

    assert paths == [
        "/api/v1/isbn/0-306%2F40615%202",
        "/api/v1/isbn/abc/check",
        "/api/v1/catalogue/de",
    ]


def test_error_body_becomes_exception():
    client = make_client(lambda request: error_response(404, "not_found"))

    with pytest.raises(BookInfoError) as raised:
        client.work(1)

    assert (raised.value.status, raised.value.code) == (404, "not_found")
    assert raised.value.message == "nope"


def test_non_json_error_still_raises():
    client = make_client(lambda request: httpx.Response(502, text="<html>"))

    with pytest.raises(BookInfoError) as raised:
        client.languages()

    assert (raised.value.status, raised.value.code) == (502, "http_error")


def test_rate_limit_is_retried_with_retry_after(delays):
    responses = [
        error_response(429, "rate_limited", {"Retry-After": "3"}),
        httpx.Response(200, json={"languages": []}),
    ]
    client = make_client(lambda request: responses.pop(0))

    assert client.languages() == {"languages": []}
    assert delays == [3]


def test_retries_give_up(delays):
    calls = []

    def handler(request):
        calls.append(request)
        return error_response(503, "unavailable")

    client = make_client(handler, retries=2)

    with pytest.raises(BookInfoError) as raised:
        client.tags()

    assert raised.value.code == "unavailable"
    assert len(calls) == 3
    assert delays == [1, 2]


def test_retry_delay_is_capped(delays):
    responses = [
        error_response(429, "rate_limited", {"Retry-After": "9999"}),
        httpx.Response(200, json={}),
    ]
    make_client(lambda request: responses.pop(0)).tags()

    assert delays == [bookinfo.MAX_RETRY_DELAY]


def test_client_errors_are_not_retried(delays):
    client = make_client(lambda request: error_response(400))

    with pytest.raises(BookInfoError):
        client.search("x", limit=99)

    assert delays == []


def test_paginate_follows_more():
    def handler(request):
        page = int(request.url.params["page"])
        return httpx.Response(200, json={"results": [{"id": page}], "more": page < 3})

    client = make_client(handler)

    assert list(client.paginate(client.search, "dune")) == [
        {"id": 1},
        {"id": 2},
        {"id": 3},
    ]


def test_asset_urls():
    client = BookInfo("https://example.org/")

    assert client.cover_url(12, "en") == "https://example.org/b/12/en/320.avif"
    assert client.cover_url(12, "de", 640) == "https://example.org/b/12/de/640.avif"
    assert client.photo_url(7) == "https://example.org/a/7/192.avif"
    assert client.photo_url(7, 96) == "https://example.org/a/7/96.avif"


def test_context_manager_closes_client():
    with BookInfo() as client:
        pass

    assert client.http.is_closed


def test_module_functions_use_the_default_client(monkeypatch):
    requests = []

    def handler(request):
        requests.append(request.url)
        return httpx.Response(200, json={"isbn": "9780306406157", "valid": True})

    default = make_client(handler)
    monkeypatch.setattr(bookinfo.default_client, "http", default.http)

    assert bookinfo.check_isbn("0-306-40615-2")["valid"]
    assert bookinfo.isbn("9780306406157")["isbn"] == "9780306406157"
    assert [url.path for url in requests] == [
        "/api/v1/isbn/0-306-40615-2/check",
        "/api/v1/isbn/9780306406157",
    ]
