import sys
from collections.abc import Callable, Iterable, Iterator
from time import sleep
from typing import Any, Literal
from urllib.parse import quote

import httpx

from bookinfo.models import (
    Author,
    AuthorHits,
    AuthorWorksPage,
    CataloguePage,
    IsbnCheck,
    IsbnMatch,
    IsbnMatches,
    Languages,
    Options,
    Page,
    Recommendations,
    SearchPage,
    Series,
    SeriesHits,
    Similar,
    Suggestions,
    Tags,
    Work,
    Works,
    WorkSummary,
)

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

BASE_URL = "https://shlf.bid"
RETRY_STATUSES = {429, 503}
MAX_RETRY_DELAY = 30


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

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exception: object) -> None:
        self.close()

    def close(self) -> None:
        self.http.close()

    def get(self, path: str, **params: Any) -> Any:
        response = self.http.get(path, params=params)
        for attempt in range(self.retries):
            if response.status_code not in RETRY_STATUSES:
                break
            sleep(retry_delay(response, attempt))
            response = self.http.get(path, params=params)
        if response.is_error:
            raise to_error(response)
        return response.json()

    def search(self, q: str, **options: Unpack[Options]) -> SearchPage:
        return self.get("/search", q=q, **options)

    def suggest(self, q: str) -> Suggestions:
        return self.get("/suggest", q=q)

    def work(self, work_id: int, **options: Unpack[Options]) -> Work:
        return self.get(f"/works/{work_id}", **options)

    def works(self, work_ids: Iterable[int], **options: Unpack[Options]) -> Works:
        return self.get("/works", ids=join(work_ids), **options)

    def isbn(self, isbn: str) -> IsbnMatch:
        return self.get(f"/isbn/{quote(isbn, safe='')}")

    def isbns(self, isbns: Iterable[str]) -> IsbnMatches:
        return self.get("/isbn", isbns=join(isbns))

    def check_isbn(self, isbn: str) -> IsbnCheck:
        return self.get(f"/isbn/{quote(isbn, safe='')}/check")

    def search_series(self, q: str, **options: Unpack[Options]) -> SeriesHits:
        return self.get("/series", q=q, **options)

    def series(self, series_id: int, **options: Unpack[Options]) -> Series:
        return self.get(f"/series/{series_id}", **options)

    def search_authors(self, q: str, **options: Unpack[Options]) -> AuthorHits:
        return self.get("/authors", q=q, **options)

    def author(self, author_id: int, **options: Unpack[Options]) -> Author:
        return self.get(f"/authors/{author_id}", **options)

    def author_works(self, author_id: int, **options: Unpack[Options]) -> AuthorWorksPage:
        return self.get(f"/authors/{author_id}/works", **options)

    def similar(self, work_id: int, **options: Unpack[Options]) -> Similar:
        return self.get(f"/similar/{work_id}", **options)

    def recommend(
        self, work_ids: Iterable[int], **options: Unpack[Options]
    ) -> Recommendations:
        return self.get("/recommend", ids=join(work_ids), **options)

    def random(self, **options: Unpack[Options]) -> WorkSummary:
        return self.get("/random", **options)

    def catalogue(self, language: str, /, **options: Unpack[Options]) -> CataloguePage:
        return self.get(f"/catalogue/{quote(language, safe='')}", **options)

    def tags(self, **options: Unpack[Options]) -> Tags:
        return self.get("/tags", **options)

    def languages(self) -> Languages:
        return self.get("/languages")

    def paginate(
        self, method: Callable[..., Page], *args: Any, **options: Any
    ) -> Iterator[WorkSummary]:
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


default_client = BookInfo()
search = default_client.search
suggest = default_client.suggest
work = default_client.work
works = default_client.works
isbn = default_client.isbn
isbns = default_client.isbns
check_isbn = default_client.check_isbn
search_series = default_client.search_series
series = default_client.series
search_authors = default_client.search_authors
author = default_client.author
author_works = default_client.author_works
similar = default_client.similar
recommend = default_client.recommend
random = default_client.random
catalogue = default_client.catalogue
tags = default_client.tags
languages = default_client.languages
paginate = default_client.paginate
cover_url = default_client.cover_url
photo_url = default_client.photo_url
