import io
import json
import pickle
from urllib.error import HTTPError, URLError

import pytest

import bookinfo
from bookinfo import BookInfo, BookInfoError


class FakeServer:
    def __init__(self):
        self.requests = []
        self.replies = [{}]

    def __call__(self, request, timeout):
        self.requests.append(request)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if callable(reply):
            reply = reply(request)
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(
            reply if isinstance(reply, bytes) else json.dumps(reply).encode()
        )

    @property
    def urls(self):
        return [request.full_url for request in self.requests]


@pytest.fixture(autouse=True)
def server(monkeypatch):
    fake = FakeServer()
    monkeypatch.setattr(bookinfo, "urlopen", fake)
    return fake


@pytest.fixture(autouse=True)
def delays(monkeypatch):
    recorded = []
    monkeypatch.setattr(bookinfo, "sleep", recorded.append)
    return recorded


def http_error(status, body=b"", headers=None):
    return HTTPError("url", status, "Bad Gateway", headers or {}, io.BytesIO(body))


def api_error(status, code, retry_after=None):
    body = json.dumps({"error": {"code": code, "message": "nope"}}).encode()
    return http_error(status, body, {"Retry-After": retry_after} if retry_after else None)


def work_json(work_id):
    return {"id": work_id, "language": "en", "title": "Dune", "url": "u", "authors": []}


def page_json(results, more=False):
    return {"page": 1, "limit": 20, "more": more, "results": results}


API = "https://shlf.bid/api/v1"


@pytest.mark.parametrize(
    ("call", "url"),
    [
        (
            lambda: bookinfo.search("dune", tag="sci fi", cover=True, language=None),
            f"{API}/search?q=dune&tag=sci+fi&cover=true",
        ),
        (lambda: bookinfo.works([1, 2, 3]), f"{API}/works?ids=1%2C2%2C3"),
        (lambda: bookinfo.recommend((4,), limit=3), f"{API}/recommend?ids=4&limit=3"),
        (lambda: bookinfo.isbns("0747532699"), f"{API}/isbn?isbns=0747532699"),
        (lambda: bookinfo.isbn("0-306/40615 2"), f"{API}/isbn/0-306%2F40615%202"),
        (lambda: bookinfo.random(cover=False), f"{API}/random?cover=false"),
        (lambda: bookinfo.catalogue("de", page=2), f"{API}/catalogue/de?page=2"),
    ],
)
def test_calls_build_the_documented_url(server, call, url):
    call()

    assert server.urls == [url]
    assert (
        server.requests[0].get_header("User-agent") == f"bookinfo/{bookinfo.__version__}"
    )


@pytest.mark.parametrize(
    ("reply", "status", "code"),
    [
        (api_error(404, "not_found"), 404, "not_found"),
        (http_error(400, b"<html>bad request</html>"), 400, "http_error"),
        (http_error(400, b'{"error": "boom"}'), 400, "http_error"),
        (b"<html>captcha", 200, "invalid_response"),
        ([], 200, "invalid_response"),
        ({"languages": 5}, 200, "invalid_response"),
    ],
)
def test_failures_raise_book_info_error(server, reply, status, code):
    server.replies = [reply]

    with pytest.raises(BookInfoError) as raised:
        bookinfo.languages()

    assert (raised.value.status, raised.value.code) == (status, code)


@pytest.mark.parametrize(
    ("reply", "code"),
    [
        (lambda request: api_error(503, "unavailable"), "unavailable"),
        (URLError("refused"), "network_error"),
    ],
)
def test_temporary_failures_back_off_then_give_up(server, delays, reply, code):
    server.replies = [reply]

    with pytest.raises(BookInfoError, match=code):
        bookinfo.languages()

    assert len(server.requests) == 3
    assert delays == [1, 2]


@pytest.mark.parametrize(("retry_after", "waited"), [("3", 3), ("9999", 30), ("-5", 0)])
def test_retry_after_is_honoured_within_limits(server, delays, retry_after, waited):
    server.replies = [api_error(429, "rate_limited", retry_after), {"languages": []}]

    assert bookinfo.languages().languages == []
    assert delays == [waited]


def test_client_errors_are_not_retried(server, delays):
    server.replies = [api_error(400, "invalid_parameter")]

    with pytest.raises(BookInfoError):
        bookinfo.search("x", limit=99)

    assert len(server.requests) == 1
    assert delays == []


def test_retries_can_be_disabled(server):
    server.replies = [ConnectionResetError("dropped")]

    with pytest.raises(BookInfoError, match="dropped"):
        BookInfo(retries=0).languages()

    assert len(server.requests) == 1


def test_errors_carry_their_details_and_survive_pickling():
    error = pickle.loads(pickle.dumps(BookInfoError(429, "rate_limited", "slow", 5)))

    assert (error.status, error.retry_after, str(error)) == (429, 5, "rate_limited: slow")


def test_omitted_fields_are_none_at_every_level(server):
    server.replies = [
        {
            **work_json(5),
            "languages": [],
            "series": {"id": 5, "name": "Dune", "next": 6, "surprise": True},
            "editions": [{"isbn": "9780441172719"}],
        }
    ]

    work = bookinfo.work(5)

    assert work.year is None and work.awards is None and work.description is None
    assert work.series.previous is None and work.series.next == 6
    assert work.editions[0].isbn == "9780441172719" and work.editions[0].price is None


def test_result_lists_can_be_iterated_directly(server):
    server.replies = [page_json([work_json(1), work_json(2)])]

    page = bookinfo.search("dune")

    assert [book.id for book in page] == [1, 2] and len(page) == 2


def test_paginate_follows_pages_until_the_last_one(server):
    def reply(request):
        page = int(request.full_url.split("page=")[1])
        return page_json([work_json(page)], more=page < 3)

    server.replies = [reply]

    assert [book.id for book in bookinfo.paginate(bookinfo.search, "dune")] == [1, 2, 3]


def test_paginate_stops_at_the_last_page_the_api_allows(server):
    server.replies = [page_json([work_json(1)], more=True)]

    books = list(bookinfo.paginate(bookinfo.author_works, 7, page=49, sort="year"))

    assert len(books) == 2
    assert server.urls[-1] == f"{API}/authors/7/works?page=50&sort=year"


def test_every_method_has_a_module_level_function():
    methods = [name for name in vars(BookInfo) if not name.startswith("_")]

    assert all(
        getattr(bookinfo, name).__func__ is vars(BookInfo)[name] for name in methods
    )


def test_live_api_matches_the_models(monkeypatch):
    monkeypatch.undo()

    match = bookinfo.isbn("978-0-7475-3269-9")
    work = bookinfo.work(match.work)
    series = bookinfo.series(work.series.id)

    assert work.title == match.book.title
    assert work.authors[0].name == "J. K. Rowling"
    assert [volume.position for volume in series.works][:2] == [1, 2]
