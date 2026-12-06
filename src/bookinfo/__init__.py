import sys
from collections.abc import Callable, Iterable, Iterator
from functools import cached_property
from time import sleep
from typing import Any, Literal, Optional, TypedDict, TypeVar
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

if sys.version_info >= (3, 11):
    from typing import Self, Unpack
else:
    from typing_extensions import Self, Unpack

__version__ = "1.0.0"
__all__ = ["BookInfo", "BookInfoError", "__version__"]

BASE_URL = "https://shlf.bid"
RETRY_STATUSES = {429, 502, 503, 504}
MAX_PAGE = 50
MAX_RETRY_DELAY = 30

T = TypeVar("T")


class InLanguage(TypedDict, total=False):
    language: str


class Limit(TypedDict, total=False):
    limit: int


class Paging(Limit, total=False):
    page: int


class Filters(TypedDict, total=False):
    author: int
    tag: str
    year_from: int
    year_to: int
    cover: bool


class SearchOptions(InLanguage, Filters, Paging):
    pass


class RandomOptions(InLanguage, Filters):
    pass


class CatalogueOptions(Filters, Paging):
    pass


class SimilarOptions(InLanguage, Limit):
    pass


class AuthorWorksOptions(InLanguage, Paging, total=False):
    sort: Literal["popular", "year", "newest", "title"]


class BookInfoError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(status, code, message)
        self.status = status
        self.code = code
        self.message = message

    def __str__(self) -> str:
        return f"{self.code}: {self.message}"


def _join(values: Iterable[Any]) -> str:
    if isinstance(values, str):
        return values
    return ",".join(map(str, values))


def _to_error(response: httpx.Response) -> BookInfoError:
    try:
        error = response.json()["error"]
        return BookInfoError(response.status_code, error["code"], error["message"])
    except (ValueError, KeyError, TypeError):
        return BookInfoError(response.status_code, "http_error", response.reason_phrase)


def _retry_delay(response: httpx.Response, attempt: int) -> float:
    try:
        delay = float(response.headers["Retry-After"])
    except (KeyError, ValueError):
        delay = 2**attempt
    return max(0, min(delay, MAX_RETRY_DELAY))


class BookInfo:
    def __init__(
        self,
        base_url: str = BASE_URL,
        *,
        timeout: float = 10,
        retries: int = 2,
        transport: Optional[httpx.BaseTransport] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = retries
        self.transport = transport

    @cached_property
    def http(self) -> httpx.Client:
        return httpx.Client(
            base_url=f"{self.base_url}/api/v1",
            timeout=self.timeout,
            follow_redirects=True,
            headers={"User-Agent": f"bookinfo/{__version__}"},
            transport=self.transport,
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exception: object) -> None:
        self.close()

    def close(self) -> None:
        self.http.close()

    def _fetch(self, path: str, params: dict[str, Any]) -> httpx.Response:
        attempt = 0
        while True:
            try:
                response = self.http.get(path, params=params)
            except httpx.RequestError as error:
                transient = isinstance(error, httpx.TransportError)
                if attempt >= self.retries or not transient:
                    message = str(error) or repr(error)
                    raise BookInfoError(0, "network_error", message) from error
                delay = 2**attempt
            else:
                if response.status_code not in RETRY_STATUSES or attempt >= self.retries:
                    return response
                delay = _retry_delay(response, attempt)
            sleep(delay)
            attempt += 1

    def _get(self, model: type[T], path: str, **params: Any) -> T:
        response = self._fetch(path, params)
        if response.is_error:
            raise _to_error(response)
        try:
            return converter(model)(response.json())
        except (ValueError, TypeError, AttributeError) as error:
            raise BookInfoError(
                response.status_code, "invalid_response", str(error)
            ) from error

    def search(self, q: str, **options: Unpack[SearchOptions]) -> SearchPage:
        return self._get(SearchPage, "/search", q=q, **options)

    def suggest(self, q: str) -> Suggestions:
        return self._get(Suggestions, "/suggest", q=q)

    def work(self, work_id: int, **options: Unpack[InLanguage]) -> Work:
        return self._get(Work, f"/works/{work_id}", **options)

    def works(self, work_ids: Iterable[int], **options: Unpack[InLanguage]) -> Works:
        return self._get(Works, "/works", ids=_join(work_ids), **options)

    def isbn(self, isbn: str) -> IsbnMatch:
        return self._get(IsbnMatch, f"/isbn/{quote(isbn, safe='')}")

    def isbns(self, isbns: Iterable[str]) -> IsbnMatches:
        return self._get(IsbnMatches, "/isbn", isbns=_join(isbns))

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
        return self._get(Recommendations, "/recommend", ids=_join(work_ids), **options)

    def random(self, **options: Unpack[RandomOptions]) -> WorkSummary:
        return self._get(WorkSummary, "/random", **options)

    def catalogue(
        self, language: str, **options: Unpack[CatalogueOptions]
    ) -> CataloguePage:
        return self._get(
            CataloguePage, f"/catalogue/{quote(language, safe='')}", **options
        )

    def tags(self, **options: Unpack[InLanguage]) -> Tags:
        return self._get(Tags, "/tags", **options)

    def languages(self) -> Languages:
        return self._get(Languages, "/languages")

    def paginate(
        self, method: Callable[..., Page], *args: Any, **options: Any
    ) -> Iterator[WorkSummary]:
        page = options.pop("page", 1)
        while True:
            data = method(*args, page=page, **options)
            yield from data.results
            if not data.more or page == MAX_PAGE:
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
