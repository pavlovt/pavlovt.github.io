# Example: graphql

GraphQL behind a guard, with resolvers that are a service, errors that do not leak, and limits on how deep a query may go and on what it may cost.

## examples/graphql/app.ts

```ts
/**
 * GraphQL behind a guard, with resolvers that are a service, errors that do not leak, and limits on
 * how deep a query may go and on what it may cost.
 *
 * Guide: docs/graphql.md
 *
 * Not like Nest: there is no `@Resolver()`, `@Query()` or `GraphQLModule`. The schema is GraphQL's own,
 * and a resolver is a method that gets the Hono context as its second argument.
 */
import { buildSchema } from 'graphql'
import {
  type AppOptions,
  type CanActivate,
  createApp,
  createContextKey,
  type ExecutionContext,
  ForbiddenException,
  Injectable,
  inject,
  NotFoundException,
  UnauthorizedException,
} from 'hinojs'
import { graphql } from 'hinojs/graphql'
import type { Context } from 'hono'

interface User {
  name: string
  roles: string[]
}

export const CurrentUser = createContextKey<User>('user')

@Injectable()
export class AuthGuard implements CanActivate {
  private users = new Map<string, User>([
    ['token-of-ada', { name: 'ada', roles: ['admin'] }],
    ['token-of-bob', { name: 'bob', roles: [] }],
  ])

  canActivate(context: ExecutionContext) {
    const token = context.c.req.header('authorization')?.replace(/^Bearer /, '')
    const user = token ? this.users.get(token) : undefined
    if (!user) throw new UnauthorizedException('Sign in first')
    CurrentUser.set(context.c, user)
    return true
  }
}

const typeDefs = `
  type Author {
    name: String!
    books: [Book!]!
  }

  type Book {
    id: ID!
    title: String!
    author: Author!
  }

  type Query {
    me: String!
    books(first: Int = 10): [Book!]!
    book(id: ID!): Book
    stock(id: ID!): Int
  }

  type Mutation {
    addBook(title: String!, author: String!): Book
    removeBook(id: ID!): Boolean
  }
`

@Injectable()
export class Library {
  private rows = [
    { id: '1', title: 'Emma', author: 'Jane Austen' },
    { id: '2', title: 'Persuasion', author: 'Jane Austen' },
  ]

  all = () => this.rows.map((row) => this.book(row))

  find(id: string) {
    const row = this.rows.find((row) => row.id === id)
    if (!row) throw new NotFoundException(`No book ${id}`)
    return this.book(row)
  }

  add(title: string, author: string) {
    const row = { id: String(this.rows.length + 1), title, author }
    this.rows.push(row)
    return this.book(row)
  }

  remove(id: string) {
    this.find(id)
    this.rows = this.rows.filter((row) => row.id !== id)
  }

  // `books` is a function, so it runs only for a query that asks for it.
  private book(row: { id: string; title: string; author: string }): object {
    return {
      id: row.id,
      title: row.title,
      author: {
        name: row.author,
        books: () =>
          this.rows.filter((other) => other.author === row.author).map((other) => this.book(other)),
      },
    }
  }
}

/**
 * The fields of `Query` and `Mutation`: each is answered by the method of its name, which gets the
 * arguments of the field and the Hono context.
 */
@Injectable()
export class Resolvers {
  private library = inject(Library)

  me = (_: unknown, c: Context) => CurrentUser.get(c).name
  books = ({ first }: { first: number }) => this.library.all().slice(0, first)
  book = ({ id }: { id: string }) => this.library.find(id)

  stock = (): number => {
    throw new Error('connect ECONNREFUSED postgres://shop:secret@10.0.0.5/shop')
  }

  addBook = ({ title, author }: { title: string; author: string }) => this.library.add(title, author)

  removeBook = ({ id }: { id: string }, c: Context) => {
    if (!CurrentUser.get(c).roles.includes('admin'))
      throw new ForbiddenException('Only an admin removes books')
    this.library.remove(id)
    return true
  }
}

export const optionsFor = (development: boolean) =>
  ({
    guards: [AuthGuard],
    plugins: [
      // It takes JSON by `POST` only, hides what is not for the client, and logs it.
      graphql({
        schema: buildSchema(typeDefs),
        resolvers: [Resolvers],
        maxDepth: 6,
        // A field costs 1, and a list what is asked of each item, as many times as it has items.
        cost: {
          max: 500,
          fields: { 'Query.books': { size: 'first', most: 50 }, 'Author.books': { size: 20 } },
        },
        // GraphiQL at `/graphiql`: type {"authorization": "Bearer token-of-ada"} under "Headers".
        introspection: development,
        ui: development && 'graphiql',
      }),
    ],
    requireGuards: true,
  }) satisfies AppOptions

export const options = optionsFor(process.env.NODE_ENV === 'development')

export const buildApp = () => createApp(options)
```

## examples/graphql/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/graphql/app.test.ts

```ts
import type { AppOptions } from 'hinojs'
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { AuthGuard, options, optionsFor } from './app.js'

async function ask(
  query: string,
  token = 'token-of-ada',
  variables?: Record<string, unknown>,
  appOptions: AppOptions = options,
) {
  const app = await createTestApp(appOptions)
  const response = await app.request('/graphql', {
    method: 'POST',
    headers: { authorization: `Bearer ${token}`, 'content-type': 'application/json' },
    body: JSON.stringify({ query, variables }),
  })
  const body = (await response.json()) as { data?: unknown; errors: Array<{ message: string }> }
  return { status: response.status, body }
}

test('a query is answered by the service, with the user of the guard', async () => {
  const { status, body } = await ask('{ me books { title author { name } } }', 'token-of-bob')
  expect(status).toBe(200)
  expect(body).toEqual({
    data: {
      me: 'bob',
      books: [
        { title: 'Emma', author: { name: 'Jane Austen' } },
        { title: 'Persuasion', author: { name: 'Jane Austen' } },
      ],
    },
  })
})

test('the guard answers before GraphQL does, with a problem document', async () => {
  const app = await createTestApp(options)
  const response = await app.request('/graphql', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ query: '{ me }' }),
  })
  expect(response.status).toBe(401)
  expect(response.headers.get('content-type')).toContain('application/problem+json')
  expect(app.mounts().map((mount) => [mount.path, mount.guards])).toEqual([['/graphql', [AuthGuard]]])
})

test('a mutation with variables', async () => {
  const { body } = await ask(
    'mutation ($title: String!) { addBook(title: $title, author: "George Eliot") { id title } }',
    'token-of-ada',
    { title: 'Middlemarch' },
  )
  expect(body).toEqual({ data: { addBook: { id: '3', title: 'Middlemarch' } } })
})

test("one of Hino's exceptions keeps its message and gets a code", async () => {
  const missing = await ask('{ book(id: "9") { title } }')
  expect(missing.status).toBe(200)
  expect(missing.body.data).toEqual({ book: null })
  expect(missing.body.errors[0]).toMatchObject({
    message: 'No book 9',
    path: ['book'],
    extensions: { code: 'NOT_FOUND', status: 404 },
  })

  const refused = await ask('mutation { removeBook(id: "1") }', 'token-of-bob')
  expect(refused.body.errors[0]).toMatchObject({ extensions: { code: 'FORBIDDEN' } })
  expect((await ask('mutation { removeBook(id: "1") }')).body).toEqual({ data: { removeBook: true } })
})

test('any other error is logged and hidden', async () => {
  const error = vi.fn()
  const logger = { debug() {}, info() {}, warn() {}, error }
  const { body } = await ask('{ stock(id: "1") }', 'token-of-ada', undefined, { ...options, logger })
  expect(JSON.stringify(body)).not.toContain('secret')
  expect(body).toMatchObject({
    data: { stock: null },
    errors: [{ message: 'Internal error', path: ['stock'], extensions: { code: 'INTERNAL' } }],
  })
  expect(error).toHaveBeenCalledTimes(1)
  expect(error).toHaveBeenCalledWith(
    'Unhandled error',
    expect.objectContaining({
      field: 'Query.stock',
      error: expect.objectContaining({ message: expect.stringContaining('ECONNREFUSED') }),
    }),
  )
})

test('a query that is too deep, or that asks for the schema, is refused before it runs', async () => {
  const deep = await ask('{ books { author { books { author { books { author { name } } } } } } }')
  expect(deep.status).toBe(422)
  expect(deep.body.errors[0]?.message).toBe('The query is 7 fields deep, and 6 is the most')

  const byFragments = await ask(`
    { books { ...a } }
    fragment a on Book { author { books { ...b } } }
    fragment b on Book { author { books { author { name } } } }
  `)
  expect(byFragments.status).toBe(422)

  expect((await ask('{ __schema { types { name } } }')).status).toBe(422)
})

test('a query that costs too much is refused with its cost, and a list has a largest size', async () => {
  const query = 'query ($first: Int) { books(first: $first) { author { books { title } } } }'
  expect((await ask(query)).status).toBe(200)

  const expensive = await ask(query, 'token-of-ada', { first: 50 })
  expect(expensive.status).toBe(422)
  expect(expensive.body.errors[0]).toMatchObject({
    message: 'The query costs 1101, and 500 is the most',
    extensions: { code: 'COST', cost: 1101, max: 500 },
  })

  const large = await ask(query, 'token-of-ada', { first: 1000 })
  expect(large.body.errors[0]).toMatchObject({ extensions: { code: 'ARGUMENT_TOO_LARGE', most: 50 } })
})

test('the GraphiQL page is there in development only', async () => {
  const development = await createTestApp(optionsFor(true))
  const page = await development.request('/graphiql')
  expect(page.status).toBe(200)
  expect(await page.text()).toContain('graphiql.min.js')
  expect((await (await createTestApp(options)).request('/graphiql')).status).toBe(404)
})

test('only JSON is taken, so a form of another site cannot post a mutation', async () => {
  const app = await createTestApp(options)
  const response = await app.request('/graphql', {
    method: 'POST',
    headers: { authorization: 'Bearer token-of-ada', 'content-type': 'application/x-www-form-urlencoded' },
    body: 'query=mutation{removeBook(id:"1")}',
  })
  expect(response.status).toBe(415)
})
```
