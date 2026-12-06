import bookinfo
from bookinfo import BookInfo, BookInfoError


def browse() -> list[str]:
    pages = [bookinfo.search("dune"), bookinfo.search("dune", tag="fantasy", page=2)]
    titles = [book.title for page in pages for book in page.results]
    titles += [book.title for book in bookinfo.catalogue("en").results]
    return titles + [book.title for book in bookinfo.author_works(23919).results]


def details() -> int:
    with BookInfo(timeout=5) as client:
        work = client.work(82563, language="en")
        client.similar(work.id, limit=3)
        client.recommend([work.id], language="de")
        client.isbns(["9780747532699"])
        client.random(tag="fantasy", cover=True)
        client.author_works(1, sort="year", limit=5)
    if work.series is not None and work.series.next is not None:
        return work.series.next
    return work.year or 0


def failures() -> int:
    try:
        bookinfo.isbn("0747532699")
    except BookInfoError as error:
        return error.status
    return 0
