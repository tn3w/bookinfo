import sys
from typing import Literal, Union

if sys.version_info >= (3, 11):
    from typing import NotRequired, TypedDict
else:
    from typing_extensions import NotRequired, TypedDict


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


class AuthorReference(TypedDict):
    id: int
    name: str


class WorkSummary(TypedDict):
    id: int
    language: str
    title: str
    subtitle: NotRequired[str]
    authors: list[AuthorReference]
    url: str
    year: NotRequired[int]
    cover: NotRequired[str]
    covers: NotRequired[dict[str, str]]


class Tag(TypedDict):
    slug: str
    label: str


class TagCount(Tag):
    category: str
    works: int


class WorkSeries(TypedDict):
    id: int
    name: str
    position: NotRequired[int]
    previous: NotRequired[int]
    next: NotRequired[int]


class Stats(TypedDict, total=False):
    readers: int
    ratings: int
    rating: float
    editions: int


class Edition(TypedDict, total=False):
    year: int
    publisher: str
    isbn: str
    format: int
    cover: int
    language: str
    price: str


class LanguageTitle(TypedDict):
    language: str
    title: str
    url: str


class Text(TypedDict):
    language: str
    text: str


class Contributor(TypedDict):
    role: str
    name: str


class Link(TypedDict):
    label: str
    url: str


class Award(TypedDict):
    name: str
    result: str
    year: NotRequired[int]


class Work(WorkSummary):
    languages: list[LanguageTitle]
    translated: NotRequired[bool]
    description: NotRequired[Text]
    descriptions: NotRequired[list[Text]]
    titles: NotRequired[list[Text]]
    original_title: NotRequired[str]
    original_language: NotRequired[str]
    first_published: NotRequired[Union[int, str]]
    tags: NotRequired[list[Tag]]
    series: NotRequired[WorkSeries]
    stats: NotRequired[Stats]
    translators: NotRequired[list[str]]
    contributors: NotRequired[list[Contributor]]
    identifiers: NotRequired[list[str]]
    editions: NotRequired[list[Edition]]
    settings: NotRequired[list[str]]
    characters: NotRequired[list[str]]
    awards: NotRequired[list[Award]]
    links: NotRequired[list[Link]]


class Page(TypedDict):
    page: int
    limit: int
    more: bool
    results: list[WorkSummary]


class SearchPage(Page):
    query: str


class CataloguePage(Page):
    language: str
    total: int


class AuthorWorksPage(Page):
    author: int
    sort: str
    total: int


class Suggestion(TypedDict):
    kind: Literal["author", "work"]
    id: int
    label: str
    detail: str
    language: NotRequired[str]


class Suggestions(TypedDict):
    query: str
    suggestions: list[Suggestion]


class Works(TypedDict):
    results: list[WorkSummary]
    missing: NotRequired[list[int]]


class Similar(TypedDict):
    work: int
    results: list[WorkSummary]


class Recommendations(TypedDict):
    seeds: list[int]
    results: list[WorkSummary]


class IsbnMatch(TypedDict):
    isbn: str
    isbn10: NotRequired[str]
    work: int
    language: str
    book: WorkSummary


class IsbnMatches(TypedDict):
    results: list[IsbnMatch]
    missing: NotRequired[list[str]]
    invalid: NotRequired[list[str]]


class IsbnCheck(TypedDict):
    input: str
    valid: bool
    isbn13: NotRequired[str]
    isbn10: NotRequired[str]


class SeriesHit(TypedDict):
    id: int
    name: str
    language: str
    volumes: int
    url: str


class SeriesHits(TypedDict):
    query: str
    results: list[SeriesHit]


class SeriesVolume(WorkSummary):
    work: int
    position: int


class Series(TypedDict):
    id: int
    name: str
    language: str
    url: str
    works: list[SeriesVolume]


class AuthorHit(TypedDict):
    id: int
    name: str
    works: int
    url: str
    born: NotRequired[int]
    photo: NotRequired[str]


class AuthorHits(TypedDict):
    query: str
    results: list[AuthorHit]


class Author(TypedDict):
    id: int
    name: str
    url: str
    works: list[int]
    born: NotRequired[int]
    died: NotRequired[int]
    birth_date: NotRequired[str]
    death_date: NotRequired[str]
    birthplace: NotRequired[str]
    deathplace: NotRequired[str]
    names: NotRequired[list[str]]
    bio: NotRequired[str]
    bios: NotRequired[list[Text]]
    identifiers: NotRequired[list[str]]
    photo: NotRequired[str]
    photos: NotRequired[dict[str, str]]
    nationality: NotRequired[list[str]]
    occupations: NotRequired[list[str]]
    education: NotRequired[list[str]]
    influences: NotRequired[list[str]]
    movements: NotRequired[list[str]]
    awards: NotRequired[list[Award]]
    links: NotRequired[list[Link]]


class Tags(TypedDict):
    language: str
    tags: list[TagCount]


class Language(TypedDict):
    code: str
    name: str
    works: int
    url: str


class Languages(TypedDict):
    languages: list[Language]
