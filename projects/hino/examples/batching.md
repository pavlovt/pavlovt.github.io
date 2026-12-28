# Example: batching

Batching: a list of 50 books and the author of each, read with 2 calls of the database and not 51, by a Loader that lives for one request.

## examples/batching/app.ts

```ts
/**
 * Batching: a list of 50 books and the author of each, read with 2 calls of the database
 * and not 51, by a Loader that lives for one request.
 *
 * Guide: docs/batching.md
 *
 * Not like Nest: no `dataloader` package and no `context: { loaders }` to fill for each
 * request. A loader is a class with `@Injectable({ scope: Scope.REQUEST })`, and who needs it
 * injects it.
 */
import { type AppOptions, Controller, createApp, Get, Injectable, inject, Scope } from 'hinojs'
import { defineLoader, Loader } from 'hinojs/loader'

interface Author {
  id: number
  name: string
}
interface Book {
  title: string
  authorId: number
}

/** Stands for a database, and counts how often it is asked. */
@Injectable()
export class Library {
  calls = 0
  #authors: Author[] = Array.from({ length: 10 }, (_, i) => ({ id: i + 1, name: `Author ${i + 1}` }))
  #books: Book[] = Array.from({ length: 50 }, (_, i) => ({ title: `Book ${i + 1}`, authorId: (i % 10) + 1 }))

  async books(): Promise<Book[]> {
    this.calls++
    return this.#books
  }

  /** select … where id = … */
  async author(id: number): Promise<Author | undefined> {
    this.calls++
    return this.#authors.find((author) => author.id === id)
  }

  /** select … where id in (…) */
  async authorsById(ids: readonly number[]): Promise<Author[]> {
    this.calls++
    return this.#authors.filter((author) => ids.includes(author.id))
  }

  /** select … where author_id in (…) */
  async booksOf(authorIds: readonly number[]): Promise<Book[]> {
    this.calls++
    return this.#books.filter((book) => authorIds.includes(book.authorId))
  }
}

@Injectable({ scope: Scope.REQUEST })
class AuthorLoader extends Loader<number, Author> {
  private library = inject(Library)

  /** Called once with the keys that everybody asked for. */
  protected async load(ids: readonly number[]) {
    const authors = await this.library.authorsById(ids)
    return new Map(authors.map((author) => [author.id, author]))
  }
}

/** The same from a function, for a loader that needs no more than its `load`. */
const TitlesLoader = defineLoader(async (authorIds: readonly number[]) => {
  const books = await inject(Library).booksOf(authorIds)
  return new Map(
    authorIds.map((id) => [id, books.filter((book) => book.authorId === id).map(({ title }) => title)]),
  )
})

// It injects a loader, so it is one for each request too.
@Controller('books', { scope: Scope.REQUEST })
class BookController {
  private library = inject(Library)
  private authors = inject(AuthorLoader)
  private titles = inject(TitlesLoader)

  @Get()
  async list() {
    const books = await this.library.books()
    return Promise.all(books.map((book) => this.withAuthor(book)))
  }

  /** Each author with their books: the titles of all of them are one call. */
  @Get('by-author')
  async byAuthor() {
    const authors = await this.library.authorsById([1, 2, 3])
    return Promise.all(authors.map(async ({ id, name }) => ({ name, titles: await this.titles.get(id) })))
  }

  /** The same answer, for comparison: every book asks the database for itself. */
  @Get('one-by-one')
  async oneByOne() {
    const books = await this.library.books()
    return Promise.all(
      books.map(async ({ title, authorId }) => ({
        title,
        author: (await this.library.author(authorId))?.name,
      })),
    )
  }

  /** Written for one book. It does not know that there are others. */
  private async withAuthor({ title, authorId }: Book) {
    const author = await this.authors.get(authorId)
    return { title, author: author?.name }
  }
}

export const options = { controllers: [BookController] } satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/batching/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/batching/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Library, options } from './app.js'

test('50 books with their authors are 2 calls of the database, and 51 without the loader', async () => {
  const app = await createTestApp(options)
  const library = app.get(Library)

  const batched = (await (await app.request('/books')).json()) as Array<{ title: string; author: string }>
  expect(library.calls).toBe(2)

  library.calls = 0
  const oneByOne = await (await app.request('/books/one-by-one')).json()
  expect(library.calls).toBe(51)

  expect(batched).toHaveLength(50)
  expect(batched[11]).toEqual({ title: 'Book 12', author: 'Author 2' })
  expect(batched).toEqual(oneByOne)
})

test('a loader from a function collects too', async () => {
  const app = await createTestApp(options)
  const authors = (await (await app.request('/books/by-author')).json()) as unknown[]
  expect(authors).toHaveLength(3)
  expect(authors[1]).toEqual({
    name: 'Author 2',
    titles: ['Book 2', 'Book 12', 'Book 22', 'Book 32', 'Book 42'],
  })
  expect(app.get(Library).calls).toBe(2)
})

test('the next request reads again: nothing is kept from one user for another', async () => {
  const app = await createTestApp(options)

  await app.request('/books')
  await app.request('/books')
  expect(app.get(Library).calls).toBe(4)
})
```
