from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Iterator
from http.client import HTTPException
from time import sleep
from typing import TYPE_CHECKING, Any, Literal, TypedDict, TypeVar
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from bookinfo.models import (
    Author,
    AuthorHits,
    AuthorWorksPage,
    CataloguePage,
    IsbnCheck,
    IsbnMatch,
    IsbnMatches,
    Languages,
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
    converter,
)

if TYPE_CHECKING:
    from typing_extensions import Unpack

__version__ = "2.0.0"
__all__ = ["BookInfo", "BookInfoError", "__version__"]

BASE_URL = "https://shlf.bid"
HEADERS = {"User-Agent": f"bookinfo/{__version__}", "Accept": "application/json"}
RETRY_STATUSES = {0, 429, 502, 503, 504}
MAX_RETRY_DELAY = 30
MAX_PAGE = 50

T = TypeVar("T")


class InLanguage(TypedDict, total=False):
    language: str | None


class Limit(TypedDict, total=False):
    limit: int | None


class Paging(Limit, total=False):
    page: int | None


class Filters(TypedDict, total=False):
    author: int | None
    tag: str | None
    year_from: int | None
    year_to: int | None
    cover: bool | None


class SearchOptions(InLanguage, Filters, Paging):
    pass


class RandomOptions(InLanguage, Filters):
    pass


class CatalogueOptions(Filters, Paging):
    pass


class SimilarOptions(InLanguage, Limit):
    pass


class AuthorWorksOptions(InLanguage, Paging, total=False):
    sort: Literal["popular", "year", "newest", "title"] | None


class BookInfoError(Exception):
    def __init__(
        self, status: int, code: str, message: str, retry_after: float | None = None
    ):
        super().__init__(status, code, message, retry_after)
        self.status = status
        self.code = code
        self.message = message
        self.retry_after = retry_after

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"


def _encode(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Iterable) and not isinstance(value, str):
        return ",".join(map(str, value))
    return str(value)


def _seconds(value: str) -> float | None:
    try:
        return max(0, min(float(value), MAX_RETRY_DELAY))
    except ValueError:
        return None


def _http_error(error: HTTPError) -> BookInfoError:
    retry_after = _seconds(error.headers.get("Retry-After", ""))
    try:
        body = json.load(error)["error"]
        return BookInfoError(error.code, body["code"], body["message"], retry_after)
    except (OSError, ValueError, KeyError, TypeError):
        return BookInfoError(error.code, "http_error", error.reason, retry_after)


def _download(url: str, timeout: float) -> bytes:
    try:
        with urlopen(Request(url, headers=HEADERS), timeout=timeout) as response:
            return response.read()
    except HTTPError as error:
        raise _http_error(error) from error
    except (OSError, HTTPException) as error:
        raise BookInfoError(0, "network_error", str(error) or repr(error)) from error


def _parse(model: type[T], body: bytes) -> T:
    try:
        return converter(model)(json.loads(body))
    except (ValueError, TypeError, AttributeError) as error:
        raise BookInfoError(200, "invalid_response", str(error)) from error


class BookInfo:
    def __init__(
        self, base_url: str = BASE_URL, *, timeout: float = 10, retries: int = 2
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = retries

    def _get(self, model: type[T], path: str, **params: Any) -> T:
        query = {
            key: _encode(value) for key, value in params.items() if value is not None
        }
        url = f"{self.base_url}/api/v1{path}"
        if query:
            url += f"?{urlencode(query)}"

        for attempt in range(self.retries):
            try:
                return _parse(model, _download(url, self.timeout))
            except BookInfoError as error:
                if error.status not in RETRY_STATUSES:
                    raise
                sleep(2**attempt if error.retry_after is None else error.retry_after)

        return _parse(model, _download(url, self.timeout))

    def search(self, q: str, **options: Unpack[SearchOptions]) -> SearchPage:
        return self._get(SearchPage, "/search", q=q, **options)

    def suggest(self, q: str) -> Suggestions:
        return self._get(Suggestions, "/suggest", q=q)

    def work(self, work_id: int, **options: Unpack[InLanguage]) -> Work:
        return self._get(Work, f"/works/{work_id}", **options)

    def works(self, work_ids: Iterable[int], **options: Unpack[InLanguage]) -> Works:
        return self._get(Works, "/works", ids=work_ids, **options)

    def isbn(self, isbn: str) -> IsbnMatch:
        return self._get(IsbnMatch, f"/isbn/{quote(isbn, safe='')}")

    def isbns(self, isbns: Iterable[str]) -> IsbnMatches:
        return self._get(IsbnMatches, "/isbn", isbns=isbns)

    def check_isbn(self, isbn: str) -> IsbnCheck:
        return self._get(IsbnCheck, f"/isbn/{quote(isbn, safe='')}/check")

    def search_series(self, q: str, **options: Unpack[Limit]) -> SeriesHits:
        return self._get(SeriesHits, "/series", q=q, **options)

    def series(self, series_id: int, **options: Unpack[InLanguage]) -> Series:
        return self._get(Series, f"/series/{series_id}", **options)

    def search_authors(self, q: str, **options: Unpack[Limit]) -> AuthorHits:
        return self._get(AuthorHits, "/authors", q=q, **options)

    def author(self, author_id: int, **options: Unpack[InLanguage]) -> Author:
        return self._get(Author, f"/authors/{author_id}", **options)

    def author_works(
        self, author_id: int, **options: Unpack[AuthorWorksOptions]
    ) -> AuthorWorksPage:
        return self._get(AuthorWorksPage, f"/authors/{author_id}/works", **options)

    def similar(self, work_id: int, **options: Unpack[SimilarOptions]) -> Similar:
        return self._get(Similar, f"/similar/{work_id}", **options)

    def recommend(
        self, work_ids: Iterable[int], **options: Unpack[SimilarOptions]
    ) -> Recommendations:
        return self._get(Recommendations, "/recommend", ids=work_ids, **options)

    def random(self, **options: Unpack[RandomOptions]) -> WorkSummary:
        return self._get(WorkSummary, "/random", **options)

    def catalogue(
        self, language: str, **options: Unpack[CatalogueOptions]
    ) -> CataloguePage:
        path = f"/catalogue/{quote(language, safe='')}"
        return self._get(CataloguePage, path, **options)

    def tags(self, **options: Unpack[InLanguage]) -> Tags:
        return self._get(Tags, "/tags", **options)

    def languages(self) -> Languages:
        return self._get(Languages, "/languages")

    def paginate(
        self, method: Callable[..., Page], *args: Any, **options: Any
    ) -> Iterator[WorkSummary]:
        page = options.pop("page", None) or 1
        while True:
            data = method(*args, page=page, **options)
            yield from data
            if not data.more or page >= MAX_PAGE:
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
