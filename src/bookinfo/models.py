from collections.abc import Callable, Iterator
from dataclasses import dataclass, fields, is_dataclass
from functools import cache
from typing import Any, Generic, Literal, Optional, TypeVar, Union, get_args, get_origin

T = TypeVar("T")
model = dataclass(frozen=True)


class Results(Generic[T]):
    results: list[T]

    def __iter__(self) -> Iterator[T]:
        return iter(self.results)

    def __len__(self) -> int:
        return len(self.results)


@model
class AuthorReference:
    id: int
    name: str


@model
class WorkSummary:
    id: int
    language: str
    title: str
    authors: list[AuthorReference]
    url: str
    subtitle: Optional[str]
    year: Optional[int]
    cover: Optional[str]
    covers: Optional[dict[str, str]]


@model
class Tag:
    slug: str
    label: str


@model
class TagCount(Tag):
    category: str
    works: int


@model
class WorkSeries:
    id: int
    name: str
    position: Optional[int]
    previous: Optional[int]
    next: Optional[int]


@model
class Stats:
    readers: Optional[int]
    ratings: Optional[int]
    rating: Optional[float]
    editions: Optional[int]


@model
class Edition:
    isbn: Optional[str]
    year: Optional[int]
    publisher: Optional[str]
    format: Optional[int]
    cover: Optional[int]
    language: Optional[str]
    price: Optional[str]


@model
class LanguageTitle:
    language: str
    title: str
    url: str


@model
class Text:
    language: str
    text: str


@model
class Contributor:
    role: str
    name: str


@model
class Link:
    label: str
    url: str


@model
class Award:
    name: str
    result: str
    year: Optional[int]


@model
class Work(WorkSummary):
    languages: list[LanguageTitle]
    translated: Optional[bool]
    description: Optional[Text]
    descriptions: Optional[list[Text]]
    titles: Optional[list[Text]]
    original_title: Optional[str]
    original_language: Optional[str]
    first_published: Optional[Union[int, str]]
    tags: Optional[list[Tag]]
    series: Optional[WorkSeries]
    stats: Optional[Stats]
    translators: Optional[list[str]]
    contributors: Optional[list[Contributor]]
    identifiers: Optional[list[str]]
    editions: Optional[list[Edition]]
    settings: Optional[list[str]]
    characters: Optional[list[str]]
    awards: Optional[list[Award]]
    links: Optional[list[Link]]


@model
class Page(Results[WorkSummary]):
    page: int
    limit: int
    more: bool
    results: list[WorkSummary]


@model
class SearchPage(Page):
    query: Optional[str]


@model
class CataloguePage(Page):
    language: str
    total: int


@model
class AuthorWorksPage(Page):
    author: int
    sort: str
    total: int


@model
class Suggestion:
    kind: Literal["author", "work"]
    id: int
    label: str
    detail: str
    language: Optional[str]


@model
class Suggestions:
    query: Optional[str]
    suggestions: list[Suggestion]


@model
class Works(Results[WorkSummary]):
    results: list[WorkSummary]
    missing: Optional[list[int]]


@model
class Similar(Results[WorkSummary]):
    work: int
    results: list[WorkSummary]


@model
class Recommendations(Results[WorkSummary]):
    seeds: list[int]
    results: list[WorkSummary]


@model
class IsbnMatch:
    isbn: str
    isbn10: Optional[str]
    work: int
    language: str
    book: WorkSummary


@model
class IsbnMatches(Results[IsbnMatch]):
    results: list[IsbnMatch]
    missing: Optional[list[str]]
    invalid: Optional[list[str]]


@model
class IsbnCheck:
    input: Optional[str]
    valid: bool
    isbn13: Optional[str]
    isbn10: Optional[str]


@model
class SeriesHit:
    id: int
    name: str
    language: str
    volumes: int
    url: str


@model
class SeriesHits(Results[SeriesHit]):
    query: Optional[str]
    results: list[SeriesHit]


@model
class SeriesVolume(WorkSummary):
    work: int
    position: int


@model
class Series:
    id: int
    name: str
    language: str
    url: str
    works: list[SeriesVolume]


@model
class AuthorHit:
    id: int
    name: str
    works: int
    url: str
    born: Optional[int]
    photo: Optional[str]


@model
class AuthorHits(Results[AuthorHit]):
    query: Optional[str]
    results: list[AuthorHit]


@model
class Author:
    id: int
    name: str
    url: str
    works: list[int]
    born: Optional[int]
    died: Optional[int]
    birth_date: Optional[str]
    death_date: Optional[str]
    birthplace: Optional[str]
    deathplace: Optional[str]
    names: Optional[list[str]]
    bio: Optional[str]
    bios: Optional[list[Text]]
    identifiers: Optional[list[str]]
    photo: Optional[str]
    photos: Optional[dict[str, str]]
    nationality: Optional[list[str]]
    occupations: Optional[list[str]]
    education: Optional[list[str]]
    influences: Optional[list[str]]
    movements: Optional[list[str]]
    awards: Optional[list[Award]]
    links: Optional[list[Link]]


@model
class Tags:
    language: str
    tags: list[TagCount]


@model
class Language:
    code: str
    name: str
    works: int
    url: str


@model
class Languages:
    languages: list[Language]


@cache
def converter(hint: Any) -> Callable[[Any], Any]:
    arguments = [argument for argument in get_args(hint) if argument is not type(None)]

    if isinstance(hint, type) and is_dataclass(hint):
        steps = [(field.name, converter(field.type)) for field in fields(hint)]

        def build(value: Any) -> Any:
            if value is None:
                return None
            return hint(*[step(value.get(name)) for name, step in steps])

        return build

    if get_origin(hint) is Union and len(arguments) == 1:
        return converter(arguments[0])

    if get_origin(hint) is list:
        item = converter(arguments[0])
        return lambda value: None if value is None else [item(entry) for entry in value]

    return lambda value: value
