# bookinfo

Look up books from Ruby: millions of books and authors with series, ISBNs, editions,
descriptions, ratings, covers and similar books. Free, no API key, no dependencies.

```sh
gem install bookinfo
```

```ruby
require "bookinfo"

book = Bookinfo.isbn("978-0-7475-3269-9")
book.title # => "Harry Potter and the Philosopher's Stone"
book.stats&.rating # => 4.2
Bookinfo.cover_url(book, width: 640) # nil for a book without a cover

Bookinfo.search("dune", tag: "science-fiction", year_to: 1970, limit: 5).each do |book|
  puts "#{book.year} #{book.title}"
end
```

## Calls

```ruby
Bookinfo.work(82563, language: "de") # everything known about a book
Bookinfo.works([82563, 82537]) # up to 50 books at once
Bookinfo.similar(82563)
Bookinfo.recommend([82563, 27482]) # books like all of these, up to 10
Bookinfo.random(tag: "fantasy", cover: true)

Bookinfo.catalogue("en", tag: "fantasy", sort: :rating) # most read books
Bookinfo.suggest("tolk") # autocomplete: authors and books
Bookinfo.tags
Bookinfo.languages

Bookinfo.isbns(["9780747532699"]) # hash of ISBN-13 to book, known ones only
Bookinfo.check_isbn("0-306-40615-2").isbn13 # => "9780306406157"

author = Bookinfo.search_authors("tolkien").first
Bookinfo.author(author.id) # bio, life dates, awards, links
Bookinfo.author_works(author.id, sort: :year)

series = Bookinfo.search_series("discworld", language: "en").first
Bookinfo.series(series.id).works.each { |volume| puts volume.title }
```

`search`, `catalogue` and `random` take the filters `author` (id), `tag` (slug from
`tags`), `year_from`, `year_to` and `cover`. `search`, `catalogue` and `author_works` return
up to 250 books per `page` with `limit`. Most calls take a `language`. Results are `Data`
objects. Unknown values are `nil`, unknown lists are empty.

## Errors

```ruby
begin
  Bookinfo.isbn("0000000000")
rescue Bookinfo::Error => error
  error.status # => 404, or 0 when the server could not be reached
  error.code # => "not_found"
end
```

Rate limits, outages and network failures are retried first. Create your own client to
change that:

```ruby
books = Bookinfo::Client.new(timeout: 30, retries: 5)
```

## License

MIT
