# bookinfo

[![PyPI](https://img.shields.io/pypi/v/bookinfo)](https://pypi.org/project/bookinfo/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Look up books from Python: millions of books and authors with series, ISBNs, editions,
descriptions, tags, covers and similar books. Free, no API key, no sign-up.

```sh
pip install bookinfo
```

## Quick start

```python
import bookinfo

match = bookinfo.isbn("978-0-7475-3269-9")
match.book.title  # "Harry Potter and the Philosopher's Stone"
match.book.authors[0].name  # "J. K. Rowling"

for book in bookinfo.search("dune", limit=3):
    print(book.year, book.title)
```

## Books

```python
work = bookinfo.work(82563)  # full details of one book
work.series  # WorkSeries(name="Harry Potter", position=1, next=82537, ...)
work.stats.rating  # 4.2
work.description.text  # blurb in the book's language
work.editions[0].isbn  # every known edition with ISBN, publisher, year

bookinfo.work(82563, language="de").title  # "Harry Potter und der Stein der Weisen"
bookinfo.works([82563, 82537])  # several books at once

bookinfo.similar(82563, limit=5)  # books like this one
bookinfo.recommend([82563, 27482])  # books like all of these
bookinfo.random(tag="fantasy", cover=True)  # a random book matching the filters
```

## Search and browse

```python
page = bookinfo.search("dune", tag="science-fiction", year_to=1970, page=2)
page.more  # True if there is a next page

bookinfo.suggest("tolk")  # autocomplete: matching authors and books
bookinfo.catalogue("de", tag="fantasy")  # most read books in a language
bookinfo.tags()  # all tags with book counts
bookinfo.languages()  # all languages with book counts

for book in bookinfo.paginate(bookinfo.search, "dune"):  # every page, up to 50
    print(book.title)
```

Search filters: `language`, `author` (author id), `tag` (slug from `tags()`),
`year_from`, `year_to`, `cover` (only books with a cover), `page` and `limit`. Options
set to `None` are ignored, so optional filters can be passed straight through.

## Authors and series

```python
hit = bookinfo.search_authors("tolkien").results[0]
author = bookinfo.author(hit.id)  # bio, life dates, photos, awards, links
bookinfo.author_works(hit.id, sort="year")  # sort: popular, year, newest, title

hit = bookinfo.search_series("discworld").results[0]
for volume in bookinfo.series(hit.id).works:
    print(volume.position, volume.title)  # 1 The Colour of Magic, ...
```

## ISBNs

```python
bookinfo.isbn("0747532699").work  # 82563, ISBN-10 or ISBN-13, dashes allowed
bookinfo.isbns(["9780747532699", "123"]).invalid  # ["123"], many at once

check = bookinfo.check_isbn("0-306-40615-2")  # validate and convert any ISBN
check.valid, check.isbn13  # True, "9780306406157"
```

## Images

```python
bookinfo.cover_url(82563, "en", width=640)  # widths 160, 320, 640 (AVIF)
bookinfo.photo_url(23919, width=96)  # widths 96, 192 (AVIF)
```

## Results

Every function returns a frozen dataclass from `bookinfo.models` with full type hints.
Fields the API doesn't know are `None`. Lists of results can be iterated directly or
read from `.results`:

```python
page = bookinfo.search("dune")
titles = [book.title for book in page]  # same as page.results
```

## Errors

Every failure raises `BookInfoError`:

```python
from bookinfo import BookInfoError

try:
    bookinfo.isbn("0000000000")
except BookInfoError as error:
    error.status  # 404 (0 when the server could not be reached)
    error.code  # "not_found"
    error.message  # readable explanation
```

Codes: `not_found`, `invalid_parameter`, `rate_limited`, `unavailable`, `http_error`,
`invalid_response` and `network_error`.

Rate limits, temporary outages and network failures are retried automatically with
backoff. To change timeout or retries, create your own client with the same functions:

```python
from bookinfo import BookInfo

books = BookInfo(timeout=30, retries=5)
books.search("foundation")
```

## Example app

[examples/flask_app](examples/flask_app) is a small book browser built with Flask:

```sh
uv run --with flask flask --app examples/flask_app/app run
```

## License

[MIT](LICENSE)
