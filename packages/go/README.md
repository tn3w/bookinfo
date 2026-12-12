# bookinfo for Go

[![Go Reference](https://pkg.go.dev/badge/github.com/tn3w/bookinfo/packages/go.svg)](https://pkg.go.dev/github.com/tn3w/bookinfo/packages/go)

Look up books from Go: millions of books and authors with series, ISBNs, editions,
descriptions, ratings, covers and similar books. Free, no API key, no dependencies.

```sh
go get github.com/tn3w/bookinfo/packages/go
```

```go
package main

import (
	"context"
	"fmt"
	"log"

	bookinfo "github.com/tn3w/bookinfo/packages/go"
)

func main() {
	ctx := context.Background()
	client := bookinfo.New()

	book, err := client.ISBN(ctx, "978-0-7475-3269-9")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Println(book.Title, book.Stats.Rating, client.CoverURL(book, 640))

	options := &bookinfo.Options{Tag: "science-fiction", YearTo: 1970, Limit: 5}
	books, err := client.Search(ctx, "dune", options)
	if err != nil {
		log.Fatal(err)
	}
	for _, book := range books {
		fmt.Println(book.Year, book.Title)
	}
}
```

There are calls for works, similar books, recommendations, authors, series, ISBNs, tags
and languages; see the [reference](https://pkg.go.dev/github.com/tn3w/bookinfo/packages/go).
Values the API does not know are zero. Pass `nil` for no options.

## Errors

```go
var failure *bookinfo.Error
if errors.As(err, &failure) && failure.Code == "not_found" {
	// failure.Status is 404
}
```

The status is 0 when the server could not be reached. Rate limits, outages and network
failures are retried twice, unless the context ends first. Change `Retries`, `HTTP` and
`BaseURL` on the client before its first use.

## License

MIT
