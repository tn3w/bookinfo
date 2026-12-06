import re
from functools import cache

import httpx
from flask import Flask, Response, abort, redirect, render_template, request, url_for

import bookinfo
from bookinfo import BookInfoError

PAGE_SIZE = 24
ISBN_PATTERN = re.compile(r"[\d -]{9,16}[\dXx]")
FILTER_KEYS = ("language", "tag", "year_from", "year_to", "sort", "page")

app = Flask(__name__)
images = httpx.Client(timeout=10)


def proxy_image(url):
    response = images.get(url)
    if response.is_error:
        abort(response.status_code)
    headers = {"Cache-Control": "public, max-age=31536000, immutable"}
    return Response(response.content, mimetype="image/avif", headers=headers)


@app.template_global()
def cover_url(work_id, language, width=320):
    return url_for("cover", work_id=work_id, language=language, width=width)


@app.template_global()
def photo_url(author_id, width=192):
    return url_for("photo", author_id=author_id, width=width)


@app.get("/cover/<int:work_id>/<language>/<int:width>")
def cover(work_id, language, width):
    if width not in (160, 320, 640) or not language.isalpha():
        abort(404)
    return proxy_image(bookinfo.cover_url(work_id, language, width))


@app.get("/photo/<int:author_id>/<int:width>")
def photo(author_id, width):
    if width not in (96, 192):
        abort(404)
    return proxy_image(bookinfo.photo_url(author_id, width))


@cache
def popular_tags():
    return bookinfo.tags().tags[:40]


@cache
def catalogue_languages():
    return bookinfo.languages().languages


def filters():
    return {key: request.args[key] for key in FILTER_KEYS if request.args.get(key)}


@app.template_global()
def page_url(number):
    arguments = {**request.view_args, **request.args.to_dict(), "page": number}
    return url_for(request.endpoint, **arguments)


@app.context_processor
def shared():
    return {
        "popular_tags": popular_tags,
        "catalogue_languages": catalogue_languages,
    }


@app.errorhandler(BookInfoError)
def show_error(error):
    return render_template("error.html", error=error), error.status


@app.get("/")
def home():
    options = {"limit": PAGE_SIZE, **filters()}
    language = options.pop("language", "en")
    page = bookinfo.catalogue(language, **options)
    return render_template("home.html", page=page, title="Most read books")


@app.get("/search")
def search():
    query = request.args.get("q", "").strip()
    if ISBN_PATTERN.fullmatch(query):
        return redirect(url_for("isbn", isbn=query))
    page = bookinfo.search(query, limit=PAGE_SIZE, **filters())
    return render_template("home.html", page=page, title=f"Results for “{page.query}”")


@app.get("/book/<int:work_id>")
def book(work_id):
    work = bookinfo.work(work_id, **filters())
    similar = bookinfo.similar(work.id, language=work.language, limit=6)
    return render_template("book.html", book=work, similar=similar.results)


@app.get("/isbn/<isbn>")
def isbn(isbn):
    match = bookinfo.isbn(isbn)
    return redirect(url_for("book", work_id=match.work, language=match.language))


@app.get("/random")
def random():
    work = bookinfo.random(**filters())
    return redirect(url_for("book", work_id=work.id, language=work.language))


@app.get("/author/<int:author_id>")
def author(author_id):
    works = bookinfo.author_works(author_id, limit=PAGE_SIZE, **filters())
    return render_template("author.html", author=bookinfo.author(author_id), page=works)


@app.get("/series/<int:series_id>")
def series(series_id):
    return render_template("series.html", series=bookinfo.series(series_id, **filters()))


if __name__ == "__main__":
    app.run(debug=True)
