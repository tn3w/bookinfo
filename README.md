# bookinfo

[![CI](https://github.com/tn3w/bookinfo/actions/workflows/ci.yml/badge.svg)](https://github.com/tn3w/bookinfo/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/bookinfo)](https://pypi.org/project/bookinfo/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Python client for the free [shlf.bid](https://shlf.bid) book API: millions of books and
authors with series, ISBNs, editions, descriptions, tags, covers and similar books from
Open Library, Wikidata and national libraries. No API key, no sign-up.

## Install

```sh
pip install bookinfo
```

Requires Python 3.9+. The only dependency is [httpx](https://www.python-httpx.org)
(plus `typing_extensions` on Python older than 3.11).

## Usage

```python
import bookinfo

print(bookinfo.isbn("978-0-7475-3269-9").book.title)
print(bookinfo.search("dune", tag="fantasy").results[0].title)
```

Every endpoint is available as a module-level function that shares one connection pool.
Create your own `BookInfo` for custom timeouts, retries or a different base URL:

```python
from bookinfo import BookInfo

with BookInfo(timeout=30) as books:
    hits = books.search("foundation", year_to=1960, limit=5)
    print([book.title for book in hits.results])

    book = books.work(82563)
    print(book.title, book.series.name, book.tags)

    print(books.recommend([82563, 27482]).results)
```

Every method returns a frozen dataclass from `bookinfo.models` (`SearchPage`, `Work`,
`Author`, `Series`, ...) with attribute access and full type hints.

Options are typed keyword arguments that differ per endpoint (`SearchOptions`,
`CatalogueOptions`, ...): `language`, `author`, `tag`, `year_from`, `year_to`, `cover`,
`sort`, `page` and `limit`.

| Method | Endpoint |
| --- | --- |
| `search(q, **options)` | `/search` |
| `suggest(q)` | `/suggest` |
| `work(work_id)` / `works(work_ids)` | `/works/{id}` / `/works?ids=` |
| `isbn(isbn)` / `isbns(isbns)` | `/isbn/{isbn}` / `/isbn?isbns=` |
| `check_isbn(isbn)` | `/isbn/{isbn}/check` |
| `search_series(q)` / `series(series_id)` | `/series` / `/series/{id}` |
| `search_authors(q)` / `author(author_id)` | `/authors` / `/authors/{id}` |
| `author_works(author_id, sort="year")` | `/authors/{id}/works` |
| `similar(work_id)` / `recommend(work_ids)` | `/similar/{id}` / `/recommend` |
| `random(**options)` | `/random` |
| `catalogue(language, **options)` | `/catalogue/{language}` |
| `tags()` / `languages()` | `/tags` / `/languages` |
| `cover_url(work_id, language, width)` | `/b/{id}/{language}/{width}.avif` |
| `photo_url(author_id, width)` | `/a/{id}/{width}.avif` |

### Paging

`paginate` walks the pages of a list endpoint and yields the results one by one (the
API serves at most 50 pages):

```python
for book in bookinfo.paginate(bookinfo.author_works, 23919, sort="year"):
    print(book.year, book.title)
```

### Errors, retries and rate limits

Every failure raises `BookInfoError` with `status`, `code` and `message`. Codes:
`invalid_parameter`, `not_found`, `rate_limited`, `unavailable`, `http_error`, and
`network_error` or `invalid_response` when no usable answer arrived (`status` is 0
without a response).

Requests are idempotent GETs, so rate limited (429) and temporarily unavailable
(502, 503, 504) answers and dropped connections are retried with backoff, honouring
`Retry-After` (capped at 30 s). Tune it with `BookInfo(retries=2, timeout=10)`; the API
is rate limited per IP. Moved work ids are followed automatically.

A `BookInfo` keeps connections alive and is safe to share between threads; the
module-level functions use one shared instance. Proxy and CA environment variables
(`HTTPS_PROXY`, `SSL_CERT_FILE`) are honoured.

## Example

[examples/flask_app](examples/flask_app) is a small book browser built with Flask: search
with filters, book pages with series navigation, editions and similar books, authors,
series, ISBN lookup and a random book.

```sh
uv run --with flask flask --app examples/flask_app/app run
```

## Development

```sh
uv run pytest
```

Releases are published to PyPI from GitHub Actions through
[trusted publishing](https://docs.pypi.org/trusted-publishers/): create a GitHub release
and the `publish.yml` workflow does the rest.

## License

[MIT](LICENSE)
