import bookinfo
from bookinfo import BookInfo, BookInfoError


def browse() -> list[str]:
    pages = [bookinfo.search("dune"), bookinfo.search("dune", tag="fantasy", page=2)]
    titles = [book.title for page in pages for book in page]
    titles += [book.title for book in bookinfo.catalogue("en", tag=None)]
    return titles + [book.title for book in bookinfo.paginate(bookinfo.author_works, 1)]


def details() -> int:
    client = BookInfo(timeout=5, retries=0)
    work = client.work(82563, language="en")
    client.similar(work.id, limit=3)
    client.recommend([work.id], language="de")
    client.random(tag="fantasy", cover=True)
    client.author_works(1, sort="year", limit=5)
    matches = [match.book.title for match in client.isbns(["9780747532699"])]
    if work.series is not None and work.series.next is not None:
        return work.series.next
    return work.year or len(matches)


def failures() -> float:
    try:
        bookinfo.isbn("0747532699")
    except BookInfoError as error:
        return error.retry_after or error.status
    return 0
