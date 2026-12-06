from collections.abc import Callable, Iterable, Iterator
from time import sleep
from typing import Any, Literal, TypedDict, Unpack
from urllib.parse import quote

import httpx

__all__ = ["BookInfo", "BookInfoError", "Options"]

BASE_URL = "https://shlf.bid"
RETRY_STATUSES = {429, 503}
MAX_RETRY_DELAY = 30

Json = dict[str, Any]


class Options(TypedDict, total=False):
    language: str
    author: int
    tag: str
    year_from: int
    year_to: int
    cover: bool
    sort: Literal["popular", "year", "newest", "title"]
    page: int
    limit: int


class BookInfoError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.status = status
        self.code = code
        self.message = message


def join(values: Iterable[Any]) -> str:
    return ",".join(map(str, values))


def to_error(response: httpx.Response) -> BookInfoError:
    try:
        error = response.json()["error"]
    except (ValueError, KeyError, TypeError):
        error = {"code": "http_error", "message": response.reason_phrase}
    return BookInfoError(response.status_code, error["code"], error["message"])


def retry_delay(response: httpx.Response, attempt: int) -> float:
    try:
        delay = float(response.headers["Retry-After"])
    except (KeyError, ValueError):
        delay = 2**attempt
    return min(delay, MAX_RETRY_DELAY)


class BookInfo:
    def __init__(
        self, base_url: str = BASE_URL, *, timeout: float = 10, retries: int = 2
    ):
        self.base_url = base_url.rstrip("/")
        self.retries = retries
        self.http = httpx.Client(
            base_url=f"{self.base_url}/api/v1", timeout=timeout, follow_redirects=True
        )

    def __enter__(self) -> "BookInfo":
        return self

    def __exit__(self, *exception: object) -> None:
        self.close()

    def close(self) -> None:
        self.http.close()

    def get(self, path: str, **params: Any) -> Json:
        params = {key: value for key, value in params.items() if value is not None}
        for attempt in range(self.retries + 1):
            response = self.http.get(path, params=params)
            if response.status_code not in RETRY_STATUSES:
                break
            if attempt < self.retries:
                sleep(retry_delay(response, attempt))
        if response.is_error:
            raise to_error(response)
        return response.json()

    def search(self, q: str, **options: Unpack[Options]) -> Json:
        return self.get("/search", q=q, **options)

    def suggest(self, q: str) -> Json:
        return self.get("/suggest", q=q)

    def work(self, work_id: int, **options: Unpack[Options]) -> Json:
        return self.get(f"/works/{work_id}", **options)

    def works(self, work_ids: Iterable[int], **options: Unpack[Options]) -> Json:
        return self.get("/works", ids=join(work_ids), **options)

    def isbn(self, isbn: str) -> Json:
        return self.get(f"/isbn/{quote(isbn, safe='')}")

    def isbns(self, isbns: Iterable[str]) -> Json:
        return self.get("/isbn", isbns=join(isbns))

    def check_isbn(self, isbn: str) -> Json:
        return self.get(f"/isbn/{quote(isbn, safe='')}/check")

    def search_series(self, q: str, **options: Unpack[Options]) -> Json:
        return self.get("/series", q=q, **options)

    def series(self, series_id: int, **options: Unpack[Options]) -> Json:
        return self.get(f"/series/{series_id}", **options)

    def search_authors(self, q: str, **options: Unpack[Options]) -> Json:
        return self.get("/authors", q=q, **options)

    def author(self, author_id: int, **options: Unpack[Options]) -> Json:
        return self.get(f"/authors/{author_id}", **options)

    def author_works(self, author_id: int, **options: Unpack[Options]) -> Json:
        return self.get(f"/authors/{author_id}/works", **options)

    def similar(self, work_id: int, **options: Unpack[Options]) -> Json:
        return self.get(f"/similar/{work_id}", **options)

    def recommend(self, work_ids: Iterable[int], **options: Unpack[Options]) -> Json:
        return self.get("/recommend", ids=join(work_ids), **options)

    def random(self, **options: Unpack[Options]) -> Json:
        return self.get("/random", **options)

    def catalogue(self, language: str, **options: Unpack[Options]) -> Json:
        return self.get(f"/catalogue/{quote(language, safe='')}", **options)

    def tags(self, **options: Unpack[Options]) -> Json:
        return self.get("/tags", **options)

    def languages(self) -> Json:
        return self.get("/languages")

    def paginate(
        self, method: Callable[..., Json], *args: Any, **options: Any
    ) -> Iterator[Json]:
        page = options.pop("page", 1)
        while True:
            data = method(*args, page=page, **options)
            yield from data["results"]
            if not data["more"]:
                return
            page += 1

    def cover_url(
        self, work_id: int, language: str, width: Literal[160, 320, 640] = 320
    ) -> str:
        return f"{self.base_url}/b/{work_id}/{language}/{width}.avif"

    def photo_url(self, author_id: int, width: Literal[96, 192] = 192) -> str:
        return f"{self.base_url}/a/{author_id}/{width}.avif"
