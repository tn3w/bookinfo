import os
import pickle

import httpx
import pytest

import bookinfo
from bookinfo import BookInfo, BookInfoError


def make_client(handler, **options):
    return BookInfo(transport=httpx.MockTransport(handler), **options)


def error_response(status, code, headers=None):
    body = {"error": {"code": code, "message": "nope"}}
    return httpx.Response(status, json=body, headers=headers)


@pytest.fixture(autouse=True)
def delays(monkeypatch):
    recorded = []
    monkeypatch.setattr(bookinfo, "sleep", recorded.append)
    return recorded


@pytest.mark.parametrize(
    ("call", "path", "params"),
    [
        (
            lambda client: client.search("dune", tag="fantasy", cover=True, year_to=1960),
            "/api/v1/search",
            {"q": "dune", "tag": "fantasy", "cover": "true", "year_to": "1960"},
        ),
        (lambda client: client.works([1, 2, 3]), "/api/v1/works", {"ids": "1,2,3"}),
        (
            lambda client: client.recommend((4, 5), limit=3),
            "/api/v1/recommend",
            {"ids": "4,5", "limit": "3"},
        ),
        (
            lambda client: client.author_works(7, sort="year"),
            "/api/v1/authors/7/works",
            {"sort": "year"},
        ),
        (
            lambda client: client.catalogue("de", tag="fantasy"),
            "/api/v1/catalogue/de",
            {"tag": "fantasy"},
        ),
        (lambda client: client.suggest("harry"), "/api/v1/suggest", {"q": "harry"}),
        (
            lambda client: client.isbns("0747532699"),
            "/api/v1/isbn",
            {"isbns": "0747532699"},
        ),
        (lambda client: client.similar(5, limit=3), "/api/v1/similar/5", {"limit": "3"}),
        (lambda client: client.series(5), "/api/v1/series/5", {}),
        (
            lambda client: client.search_authors("tolkien"),
            "/api/v1/authors",
            {"q": "tolkien"},
        ),
        (lambda client: client.tags(language="de"), "/api/v1/tags", {"language": "de"}),
        (lambda client: client.random(cover=False), "/api/v1/random", {"cover": "false"}),
        (
            lambda client: client.isbn("0-306/40615 2"),
            "/api/v1/isbn/0-306%2F40615%202",
            {},
        ),
    ],
)
def test_calls_build_the_documented_request(call, path, params):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={})

    call(make_client(handler))

    assert requests[0].url.raw_path.decode().split("?")[0] == path
    assert dict(requests[0].url.params) == params


@pytest.mark.parametrize(
    ("response", "status", "code"),
    [
        (error_response(404, "not_found"), 404, "not_found"),
        (httpx.Response(502, text="<html>bad gateway</html>"), 502, "http_error"),
        (httpx.Response(400, json={"error": "boom"}), 400, "http_error"),
        (httpx.Response(400, json={"error": {"message": "x"}}), 400, "http_error"),
    ],
)
def test_failed_requests_raise_book_info_error(response, status, code):
    client = make_client(lambda request: response)

    with pytest.raises(BookInfoError) as raised:
        client.work(1)

    assert (raised.value.status, raised.value.code) == (status, code)


def test_network_failures_are_retried_then_raise_book_info_error(delays):
    attempts = []

    def handler(request):
        attempts.append(request)
        raise httpx.ConnectError("connection refused")

    with pytest.raises(BookInfoError) as raised:
        make_client(handler).languages()

    assert (raised.value.status, raised.value.code) == (0, "network_error")
    assert "connection refused" in raised.value.message
    assert len(attempts) == 3
    assert delays == [1, 2]


def test_a_dropped_connection_is_retried_and_recovers():
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            raise httpx.RemoteProtocolError("server disconnected")
        return httpx.Response(200, json={"languages": []})

    assert make_client(handler).languages().languages == []
    assert len(calls) == 2


def test_requests_identify_the_library():
    agents = []

    def handler(request):
        agents.append(request.headers["User-Agent"])
        return httpx.Response(200, json={"languages": []})

    make_client(handler).languages()

    assert agents == [f"bookinfo/{bookinfo.__version__}"]


def test_errors_survive_pickling():
    error = pickle.loads(pickle.dumps(BookInfoError(404, "not_found", "gone")))

    assert (error.status, error.code, str(error)) == (404, "not_found", "not_found: gone")


@pytest.mark.parametrize("body", [[], {"results": 5}])
def test_unexpected_json_shapes_raise_book_info_error(body):
    client = make_client(lambda request: httpx.Response(200, json=body))

    with pytest.raises(BookInfoError, match="invalid_response"):
        client.search("dune")


def test_successful_but_malformed_answers_raise_book_info_error():
    client = make_client(lambda request: httpx.Response(200, text="<html>captcha"))

    with pytest.raises(BookInfoError) as raised:
        client.languages()

    assert (raised.value.status, raised.value.code) == (200, "invalid_response")


def test_moved_work_ids_are_followed():
    def handler(request):
        if request.url.path == "/api/v1/works/1":
            return httpx.Response(301, headers={"Location": "/api/v1/works/9"})
        return httpx.Response(200, json=work_json(9))

    assert make_client(handler).work(1).id == 9


@pytest.mark.parametrize(
    ("status", "retry_after", "waited"),
    [(429, "3", 3), (504, "9999", bookinfo.MAX_RETRY_DELAY), (502, "-5", 0)],
)
def test_temporary_failures_are_retried_after_a_sane_delay(
    delays, status, retry_after, waited
):
    responses = [
        error_response(status, "rate_limited", {"Retry-After": retry_after}),
        httpx.Response(200, json={"languages": []}),
    ]
    client = make_client(lambda request: responses.pop(0))

    assert client.languages().languages == []
    assert delays == [waited]


def test_retries_back_off_then_give_up(delays):
    calls = []

    def handler(request):
        calls.append(request)
        return error_response(503, "unavailable")

    client = make_client(handler, retries=2)

    with pytest.raises(BookInfoError, match="unavailable"):
        client.tags()

    assert len(calls) == 3
    assert delays == [1, 2]


def test_client_errors_are_not_retried(delays):
    calls = []

    def handler(request):
        calls.append(request)
        return error_response(400, "invalid_parameter")

    with pytest.raises(BookInfoError):
        make_client(handler).search("x", limit=99)

    assert len(calls) == 1
    assert delays == []


def test_paginate_yields_results_until_no_more_pages():
    def handler(request):
        page = int(request.url.params["page"])
        results = [work_json(page)]
        return httpx.Response(200, json=page_json(results, more=page < 3))

    client = make_client(handler)

    assert [work.id for work in client.paginate(client.search, "dune")] == [1, 2, 3]


def work_json(work_id):
    return {"id": work_id, "language": "en", "title": "Dune", "url": "u", "authors": []}


def page_json(results, more=False):
    return {"query": "dune", "page": 1, "limit": 20, "more": more, "results": results}


def test_omitted_fields_are_none_at_every_level():
    body = {
        **work_json(5),
        "languages": [],
        "series": {"id": 5, "name": "Dune", "next": 6},
        "editions": [{"isbn": "9780441172719"}],
        "description": {"language": "en", "text": "Spice."},
    }
    work = make_client(lambda request: httpx.Response(200, json=body)).work(5)

    assert work.year is None and work.cover is None and work.awards is None
    assert work.series.previous is None and work.series.next == 6
    assert work.editions[0].isbn == "9780441172719"
    assert work.editions[0].price is None
    assert work.description.text == "Spice."
    assert work.first_published is None


def test_unknown_response_fields_are_ignored():
    body = page_json([{**work_json(1), "surprise": True}])

    page = make_client(lambda request: httpx.Response(200, json=body)).search("dune")

    assert page.results[0].id == 1


def test_paginate_stops_at_the_last_page_the_api_allows():
    pages = []

    def handler(request):
        pages.append(int(request.url.params["page"]))
        return httpx.Response(200, json=page_json([work_json(1)], more=True))

    client = make_client(handler)

    assert len(list(client.paginate(client.search, "dune"))) == bookinfo.MAX_PAGE
    assert pages[-1] == bookinfo.MAX_PAGE


def test_every_method_has_a_module_level_function():
    methods = {
        name
        for name, value in vars(BookInfo).items()
        if callable(value)
        and name not in {"get", "send", "close"}
        and not name.startswith("_")
    }

    assert all(callable(getattr(bookinfo, name)) for name in methods)


def test_module_functions_share_the_default_client(monkeypatch):
    paths = []

    def handler(request):
        paths.append(request.url.path)
        return httpx.Response(200, json={"input": "x", "valid": True})

    monkeypatch.setattr(bookinfo.default_client, "http", make_client(handler).http)

    assert bookinfo.check_isbn("0-306-40615-2").valid
    assert paths == ["/api/v1/isbn/0-306-40615-2/check"]


@pytest.mark.skipif(not os.environ.get("BOOKINFO_LIVE"), reason="set BOOKINFO_LIVE=1")
def test_live_api_matches_the_models():
    with BookInfo() as books:
        match = books.isbn("978-0-7475-3269-9")
        work = books.work(match.work)
        series = books.series(work.series.id)

    assert work.title == match.book.title
    assert work.authors[0].name == "J. K. Rowling"
    assert [volume.position for volume in series.works][:2] == [1, 2]
