# Example: openapi

OpenAPI: the API description is generated from the routes' schemas, with a Swagger UI page.

## examples/openapi/app.ts

```ts
/**
 * OpenAPI: the API description is generated from the routes' schemas, with a Swagger UI
 * page.
 *
 * Guide: docs/openapi.md
 *
 * Not like Nest: no `SwaggerModule.setup()`, no `DocumentBuilder`, and no `@ApiProperty()`
 * on DTO classes. The schemas a route already has are the description. The `@Api...`
 * decorators only add what a schema cannot say. They come from `hinojs/openapi`.
 */
import {
  type AppOptions,
  type CanActivate,
  Controller,
  createApp,
  Get,
  type Input,
  NotFoundException,
  Post,
  Public,
  UseGuards,
} from 'hinojs'
import { ApiExcludeEndpoint, ApiOperation, ApiResponse, ApiTags, openapi } from 'hinojs/openapi'
import { z } from 'zod'

// `.meta({ id })` gives a schema a name, so the document has it once under components.
const Book = z.object({ id: z.number(), title: z.string(), year: z.number().int() }).meta({ id: 'Book' })

const listBooks = { query: z.object({ year: z.coerce.number().int().optional() }), response: z.array(Book) }
const getBook = { params: z.object({ id: z.coerce.number().int() }), response: Book }
const addBook = { body: Book.omit({ id: true }), response: Book }

class TokenGuard implements CanActivate {
  canActivate() {
    return true // see examples/guards
  }
}

@Controller('books')
@ApiTags('Books')
export class BookController {
  private books = [{ id: 1, title: 'Dune', year: 1965 }]

  // Public routes are documented without a security requirement.
  @Public()
  @Get('', listBooks)
  @ApiOperation({ summary: 'List books', description: 'Newest first.' })
  list({ query }: Input<typeof listBooks>) {
    return this.books.filter((book) => !query.year || book.year === query.year)
  }

  // A 404 is not in the schemas, so it is declared.
  @Public()
  @Get(':id', getBook)
  @ApiResponse({ status: 404, description: 'No book has this id' })
  get({ params }: Input<typeof getBook>) {
    const book = this.books.find((entry) => entry.id === params.id)
    if (!book) throw new NotFoundException(`No book with id ${params.id}`)
    return book
  }

  // A guarded route gets the `security` requirement below, and 401 and 403 responses.
  @Post('', addBook)
  @UseGuards(TokenGuard)
  add({ body }: Input<typeof addBook>) {
    const book = { id: this.books.length + 1, ...body }
    this.books.push(book)
    return book
  }

  @Public()
  @Get('internal/stats')
  @ApiExcludeEndpoint()
  stats() {
    return { books: this.books.length }
  }
}

export const options = {
  controllers: [BookController],
  plugins: [
    openapi({
      info: { title: 'Library API', version: '1.0.0' },
      securitySchemes: { bearer: { type: 'http', scheme: 'bearer' } },
      security: [{ bearer: [] }],
      ui: 'docs', // Swagger UI at /docs; needs @hono/swagger-ui. The document is at /openapi.json.
    }),
  ],
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/openapi/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/openapi/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options } from './app.js'

test('the document describes the routes from their schemas', async () => {
  const app = await createTestApp(options)
  const document = (await (await app.request('/openapi.json')).json()) as any

  expect(document.openapi).toBe('3.1.0')
  expect(Object.keys(document.paths)).toEqual(['/books', '/books/{id}']) // the excluded route is absent
  expect(document.components.schemas.Book.properties.title).toEqual({ type: 'string' })

  const list = document.paths['/books'].get
  expect(list).toMatchObject({ tags: ['Books'], summary: 'List books' })
  expect(list.parameters[0]).toMatchObject({ name: 'year', in: 'query', required: false })
  expect(list.security).toBeUndefined()

  const add = document.paths['/books'].post
  expect(add.security).toEqual([{ bearer: [] }])
  expect(Object.keys(add.responses)).toEqual(['201', '400', '401', '403', '415'])
  expect(add.requestBody.content['application/json'].schema.required).toEqual(['title', 'year'])

  expect(document.paths['/books/{id}'].get.responses['404'].description).toBe('No book has this id')
})

test('the Swagger UI page is served', async () => {
  const app = await createTestApp(options)
  const page = await app.request('/docs')
  expect(page.status).toBe(200)
  expect(page.headers.get('content-type')).toContain('text/html')
})
```
