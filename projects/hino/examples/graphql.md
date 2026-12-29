# Example: graphql

GraphQL with a guard for each field, resolvers that are methods of a class, errors that do not leak, limits on how deep a query may go and on what it may cost, and a subscription. web/ is a front end whose queries have their types from the schema, by the file that write-types.ts makes.

## examples/graphql/app.ts

```ts
/**
 * GraphQL with a guard for each field, resolvers that are methods of a class, errors that do not leak, limits
 * on how deep a query may go and on what it may cost, and a subscription. `web/` is a front end whose queries
 * have their types from the schema, by the file that `write-types.ts` makes.
 *
 * Guide: docs/graphql.md
 *
 * Not like Nest: there is no `GraphQLModule`, `@Args()` or `@Context()`. The schema is GraphQL's own, a
 * method gets `(args, c, info)`, and a `@ResolveField()` method the object in front of them. A guard on a
 * field runs once for a request, not for each row. What a `@Subscription()` method yields is the value of the
 * field, and not `{ reviewAdded: review }`.
 */
import { buildSchema } from 'graphql'
import {
  type AppOptions,
  type CanActivate,
  checkValue,
  createApp,
  createContextKey,
  type ExecutionContext,
  Injectable,
  inject,
  NotFoundException,
  Public,
  ROLES_KEY,
  Roles,
  UnauthorizedException,
  UseGuards,
} from 'hinojs'
import { createEvent, EventBus, events, memoryTransport } from 'hinojs/events'
import {
  feed,
  type GraphqlCostOptions,
  graphql,
  Mutation,
  Query,
  ResolveField,
  Resolver,
  Subscription,
  Subscriptions,
} from 'hinojs/graphql'
import type { Context } from 'hono'
import { z } from 'zod'

interface User {
  name: string
  roles: string[]
}

export const CurrentUser = createContextKey<User>('user')

@Injectable()
export class Sessions {
  private users = new Map<string, User>([
    ['token-of-ada', { name: 'ada', roles: ['librarian'] }],
    ['token-of-bob', { name: 'bob', roles: [] }],
  ])

  private ended = new Set<string>()

  find = (token = '') => (this.ended.has(token) ? undefined : this.users.get(token))

  end = (name: string) => this.ended.add(`token-of-${name}`)

  open(name: string, password: string) {
    const token = `token-of-${name}`
    if (!this.users.has(token) || password !== `password-of-${name}`) {
      throw new UnauthorizedException('Wrong name or password')
    }
    this.ended.delete(token)
    return token
  }
}

@Injectable()
export class AuthGuard implements CanActivate {
  private sessions = inject(Sessions)

  canActivate({ c }: ExecutionContext) {
    const user = this.sessions.find(c.req.header('authorization')?.replace(/^Bearer /, ''))
    if (!user) throw new UnauthorizedException('Sign in first')
    CurrentUser.set(c, user)
    return true
  }
}

/** The same guard as for a route. `RolesGuard` of `hinojs/auth` is one that is ready. */
@Injectable()
export class RolesGuard implements CanActivate {
  canActivate(context: ExecutionContext) {
    const needed = context.getMetadata<string[]>(ROLES_KEY)
    return !needed || needed.some((role) => CurrentUser.get(context.c).roles.includes(role))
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
    borrower: String
  }

  type Review {
    bookId: ID!
    stars: Int!
    text: String
  }

  type Query {
    version: String
    me: String
    books(first: Int = 10): [Book!]
    book(id: ID!): Book
    stock(id: ID!): Int
  }

  type Mutation {
    login(name: String!, password: String!): String
    logout: Boolean
    addReview(bookId: ID!, stars: Int!, text: String): Review
    addBook(title: String!, author: String!): Book
    removeBook(id: ID!): Boolean
  }

  type Subscription {
    reviewAdded(bookId: ID!): Review
  }
`

export const schema = buildSchema(typeDefs)

interface Book {
  id: string
  title: string
  writer: string
  borrower: string | null
}

@Injectable()
export class Library {
  private rows: Book[] = [
    { id: '1', title: 'Emma', writer: 'Jane Austen', borrower: 'bob' },
    { id: '2', title: 'Persuasion', writer: 'Jane Austen', borrower: null },
  ]

  page = (first: number) => this.rows.slice(0, first)
  by = (writer: string) => this.rows.filter((row) => row.writer === writer)

  find(id: string) {
    const row = this.rows.find((row) => row.id === id)
    if (!row) throw new NotFoundException(`No book ${id}`)
    return row
  }

  add(title: string, writer: string) {
    const row = { id: String(this.rows.length + 1), title, writer, borrower: null }
    this.rows.push(row)
    return row
  }

  remove(id: string) {
    this.find(id)
    this.rows = this.rows.filter((row) => row.id !== id)
  }
}

/** Fields of `Query` and `Mutation`, and those of `Book` that are not in the row. */
@Resolver('Book')
export class BookResolvers {
  private library = inject(Library)

  @Query('me')
  whoAmI(_args: unknown, c: Context) {
    return CurrentUser.get(c).name
  }

  @Query()
  books({ first }: { first: number }) {
    return this.library.page(first)
  }

  @Query()
  book({ id }: { id: string }) {
    return this.library.find(id)
  }

  @Query()
  stock(): number {
    throw new Error('connect ECONNREFUSED postgres://shop:secret@10.0.0.5/shop')
  }

  @Mutation()
  addBook({ title, author }: { title: string; author: string }) {
    return this.library.add(title, author)
  }

  @Mutation()
  @Roles('librarian')
  removeBook({ id }: { id: string }) {
    this.library.remove(id)
    return true
  }

  // For a query with many books this runs for each: see examples/batching for one call.
  @ResolveField()
  author(book: Book) {
    return { name: book.writer }
  }

  // `fieldGuards` are for the fields of Query and Mutation, so this one names the guard that reads the role.
  @ResolveField()
  @UseGuards(RolesGuard)
  @Roles('librarian')
  borrower(book: Book) {
    return book.borrower
  }
}

@Resolver('Author')
export class AuthorResolvers {
  private library = inject(Library)

  @ResolveField()
  books(author: { name: string }) {
    return this.library.by(author.name)
  }
}

interface Review {
  bookId: string
  stars: number
  text?: string | null
}

const ReviewAdded = createEvent<Review>('review.added')

/** What the schema of GraphQL cannot say. */
const NewReview = z.object({
  bookId: z.string(),
  stars: z.number().min(1).max(5),
  text: z.string().max(500).nullish(),
})

@Resolver()
export class ReviewResolvers {
  private bus = inject(EventBus)
  private library = inject(Library)

  @Mutation()
  async addReview(args: Review) {
    // The client gets each issue in `extensions.errors`.
    const review = checkValue(NewReview, args, { status: 422 })
    this.library.find(review.bookId)
    // With `events({ transport })` every instance hears it, and so do the subscriptions that it has open.
    await this.bus.broadcast(ReviewAdded, review)
    return review
  }

  // The guards of the field run once, at the start. `feed()` stops listening when the stream ends.
  @Subscription()
  async *reviewAdded({ bookId }: { bookId: string }, c: Context) {
    for await (const review of feed<Review>(c, (push) => this.bus.on(ReviewAdded, push))) {
      if (review.bookId === bookId) yield review
    }
  }
}

@Resolver()
export class SessionResolvers {
  private sessions = inject(Sessions)
  private subscriptions = inject(Subscriptions)

  /** No guard runs for an event, so what the user still has open is cut here. */
  @Mutation()
  async logout(_args: unknown, c: Context) {
    const { name } = CurrentUser.get(c)
    this.sessions.end(name)
    await this.subscriptions.disconnect(name)
    return true
  }
}

/** What everybody may ask for. */
@Resolver()
@Public()
export class OpenResolvers {
  private sessions = inject(Sessions)

  @Query()
  version() {
    return '1.4.0'
  }

  @Mutation()
  login({ name, password }: { name: string; password: string }) {
    return this.sessions.open(name, password)
  }
}

/** In a constant of their own, so that a test can measure the queries of the front end with `graphqlCost()`. */
export const limits = {
  maxDepth: 6,
  // A field costs 1, and a list what is asked of each item, as many times as it has items.
  cost: {
    max: 500,
    fields: { 'Query.books': { size: 'first', most: 50 }, 'Author.books': { size: 20 } },
  },
} satisfies GraphqlCostOptions

export const optionsFor = (development: boolean) =>
  ({
    plugins: [
      events(),
      // It takes JSON by `POST` only, hides what is not for the client, and logs it.
      graphql({
        schema,
        resolvers: [BookResolvers, AuthorResolvers, ReviewResolvers, SessionResolvers, OpenResolvers],
        // No guard in front of the endpoint, since `login` is behind it: each field has its own.
        public: true,
        fieldGuards: [AuthGuard, RolesGuard],
        // For one instance. With more, `redisTransport()` carries `disconnect()` and the events to all.
        subscriptions: { caller: (c) => CurrentUser.get(c).name, transport: memoryTransport() },
        ...limits,
        // GraphiQL at `/graphiql`: type {"authorization": "Bearer token-of-ada"} under "Headers".
        introspection: development,
        ui: development && 'graphiql',
      }),
    ],
    // Every field of Query, Mutation and Subscription has a guard or `@Public()`, or the app does not start.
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
import { readFileSync } from 'node:fs'
import type { AppOptions } from 'hinojs'
import { createGraphqlClient, GraphqlError } from 'hinojs/client'
import { graphqlCost, graphqlFields } from 'hinojs/graphql'
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { AuthGuard, limits, options, optionsFor, RolesGuard, schema as serverSchema } from './app.js'
import { bookPage, signIn } from './web/books.js'
import { schema } from './web/graphql-schema.js'
import { files } from './write-types.js'

async function ask(
  query: string,
  token = 'token-of-ada',
  variables?: Record<string, unknown>,
  appOptions: AppOptions = options,
) {
  const app = await createTestApp(appOptions)
  const response = await app.request('/graphql', {
    method: 'POST',
    headers: { ...(token && { authorization: `Bearer ${token}` }), 'content-type': 'application/json' },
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

test('without a caller the public fields are answered, and each of the others is refused', async () => {
  const { status, body } = await ask('{ version books { title } }', '')
  expect(status).toBe(200)
  expect(body).toEqual({
    data: { version: '1.4.0', books: null },
    errors: [
      {
        message: 'Sign in first',
        path: ['books'],
        locations: [{ line: 1, column: 11 }],
        extensions: { code: 'UNAUTHENTICATED', status: 401 },
      },
    ],
  })

  const login = await ask('mutation { login(name: "ada", password: "password-of-ada") }', '')
  expect(login.body).toEqual({ data: { login: 'token-of-ada' } })
})

test('only a librarian sees who has a book', async () => {
  const query = '{ books { title borrower } }'
  expect((await ask(query)).body).toEqual({
    data: {
      books: [
        { title: 'Emma', borrower: 'bob' },
        { title: 'Persuasion', borrower: null },
      ],
    },
  })
  const { data, errors } = (await ask(query, 'token-of-bob')).body
  expect(data).toEqual({
    books: [
      { title: 'Emma', borrower: null },
      { title: 'Persuasion', borrower: null },
    ],
  })
  expect(errors).toMatchObject([
    { path: ['books', 0, 'borrower'], extensions: { code: 'FORBIDDEN' } },
    { path: ['books', 1, 'borrower'], extensions: { code: 'FORBIDDEN' } },
  ])
})

test('who may ask for what', async () => {
  const fields = graphqlFields(await createTestApp(options))
  const open = fields.filter((field) => field.public).map(({ type, name }) => `${type}.${name}`)
  expect(open).toEqual(['Query.version', 'Mutation.login'])
  expect(fields.find(({ name }) => name === 'removeBook')?.guards).toEqual([AuthGuard, RolesGuard])
  // A field that may be refused is nullable, or its refusal would take the object around it along.
  expect(fields.filter(({ guards, nullable }) => guards.length > 0 && !nullable)).toEqual([])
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

test('what a query costs, without a request', () => {
  const query = 'query ($first: Int) { books(first: $first) { author { books { title } } } }'
  expect(graphqlCost(serverSchema, query, { ...limits, variables: { first: 5 } })).toEqual({
    cost: 111,
    depth: 4,
    rootFields: 1,
    refusals: [],
  })
  const { refusals } = graphqlCost(serverSchema, query, { ...limits, variables: { first: 50 } })
  expect(refusals).toMatchObject([{ limit: 'cost', message: 'The query costs 1101, and 500 is the most' }])
})

test('an argument with a value that the schema of GraphQL allows and the service does not', async () => {
  const { body } = await ask('mutation { addReview(bookId: "1", stars: 9) { stars } }')
  expect(body).toMatchObject({
    data: { addReview: null },
    errors: [{ extensions: { code: 'UNPROCESSABLE', errors: [{ path: 'stars' }] } }],
  })
})

test('the GraphiQL page is there in development only', async () => {
  const development = await createTestApp(optionsFor(true))
  const page = await development.request('/graphiql')
  expect(page.status).toBe(200)
  expect(await page.text()).toContain('graphiql.min.js')
  expect((await (await createTestApp(options)).request('/graphiql')).status).toBe(404)
})

test('a review arrives on the open subscriptions of its book, until the user signs out', async () => {
  const app = await createTestApp(options)
  const send = (query: string, token = 'token-of-ada') =>
    app.request('/graphql', {
      method: 'POST',
      headers: {
        accept: 'text/event-stream, application/json',
        'content-type': 'application/json',
        ...(token && { authorization: `Bearer ${token}` }),
      },
      body: JSON.stringify({ query }),
    })
  const listen = 'subscription { reviewAdded(bookId: "1") { stars text } }'
  // A refusal is a result and no stream.
  expect(await (await send(listen, '')).json()).toMatchObject({
    data: null,
    errors: [{ path: ['reviewAdded'], extensions: { code: 'UNAUTHENTICATED' } }],
  })

  const response = await send(listen)
  expect(response.headers.get('content-type')).toBe('text/event-stream')
  const reader = response.body!.pipeThrough(new TextDecoderStream()).getReader()
  expect((await reader.read()).value).toBe(':\n\n')
  // Two events, and between them one of another book.
  const added = [
    ['1', 5, 'Good'],
    ['2', 1, 'Of another book'],
    ['1', 4, 'Good again'],
  ] as const
  // Once the stream asks for its first event, the method runs and listens.
  const first = reader.read()
  await new Promise((resolve) => setTimeout(resolve, 20))
  for (const [bookId, stars, text] of added) {
    await send(
      `mutation { addReview(bookId: "${bookId}", stars: ${stars}, text: "${text}") { stars } }`,
      'token-of-bob',
    )
  }
  const event = (stars: number, text: string) =>
    `event: next\ndata: ${JSON.stringify({ data: { reviewAdded: { stars, text } } })}\n\n`
  expect((await first).value).toBe(event(5, 'Good'))
  expect((await reader.read()).value).toBe(event(4, 'Good again'))

  // Without `complete`: the client comes again, and the guards refuse it.
  await send('mutation { logout }')
  expect((await reader.read()).done).toBe(true)
  expect(await (await send(listen)).json()).toMatchObject({ data: null })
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

test('the files of the front end are those that the schema gives', () => {
  for (const [name, text] of Object.entries(files())) {
    const kept = readFileSync(new URL(`./web/${name}`, import.meta.url), 'utf8').replaceAll('\r\n', '\n')
    expect(kept, `${name} is old: run pnpm exec tsx examples/graphql/write-types.ts`).toBe(text)
  }
})

test('the front end asks with objects, and its answers have types', async () => {
  const app = await createTestApp(options)
  let token = ''
  const gql = createGraphqlClient(schema, {
    headers: () => ({ authorization: `Bearer ${token}` }),
    fetch: (url, init) => app.request(url, init),
  })
  expect(await signIn(gql, 'bob', 'wrong')).toBeNull()
  token = (await signIn(gql, 'bob', 'password-of-bob')) ?? ''

  // Bob is no librarian, so who has the book is refused, and the page has the rest.
  expect(await bookPage(gql, '1')).toEqual({
    book: { title: 'Emma', author: { name: 'Jane Austen' }, borrower: null },
    others: [
      { title: 'Emma', author: { name: 'Jane Austen' } },
      { title: 'Persuasion', author: { name: 'Jane Austen' } },
    ],
    refused: ['book.borrower'],
  })

  const error = await gql.mutation({ removeBook: { $: { id: '1' } } }).catch((error: unknown) => error)
  expect(error).toBeInstanceOf(GraphqlError)
  expect(error).toMatchObject({ code: 'FORBIDDEN', data: { removeBook: null } })
})
```

## examples/graphql/web/books.ts

```ts
/** The front end. Nothing here is from the server but `graphql-schema.ts`, which `write-types.ts` makes. */
import { type GraphqlClient, GraphqlError, type Selection } from 'hinojs/client'
import type { Book, Schema } from './graphql-schema.js'

type Gql = GraphqlClient<Schema>

/** What every list of books shows. `as const` keeps `true`, and `satisfies` checks the names. */
const card = { title: true, author: { name: true } } as const satisfies Selection<Book>

/** One field may be refused and the others count, so `partial` gives the errors beside the data. */
export async function bookPage(gql: Gql, id: string) {
  const { data, errors } = await gql.query(
    { book: { $: { id }, ...card, borrower: true }, 'others:books': { $: { first: 5 }, ...card } },
    { name: 'BookPage', partial: true },
  )
  return { book: data?.book, others: data?.others ?? [], refused: errors.map(({ path }) => path?.join('.')) }
}

/** The token, or `null` for a wrong name or password. */
export async function signIn(gql: Gql, name: string, password: string) {
  try {
    return (await gql.mutation({ login: { $: { name, password } } })).login
  } catch (error) {
    if (error instanceof GraphqlError && error.code === 'UNAUTHENTICATED') return null
    throw error
  }
}

/** Calls `show` for each new review until `signal` is aborted. A stream that was cut is opened again. */
export async function watchReviews(
  gql: Gql,
  bookId: string,
  show: (stars: number) => void,
  signal: AbortSignal,
) {
  const reviews = gql.subscription({ reviewAdded: { $: { bookId }, stars: true } }, { signal })
  try {
    for await (const { reviewAdded } of reviews) if (reviewAdded) show(reviewAdded.stars)
  } catch (error) {
    if (!signal.aborted) throw error // left on purpose
  }
}
```

## examples/graphql/web/graphql-schema.ts

```ts
// Made by createGraphqlTypes() of hinojs/graphql from the schema. Do not edit: run the script again.
import type { GraphqlSchema } from 'hinojs/client'

export interface Author {
  __typename: 'Author'
  name: string
  books: Book[]
}

export interface Book {
  __typename: 'Book'
  id: string
  title: string
  author: Author
  borrower: string | null
  /** The scalars and enums of the schema. Not in an answer. */
  $leaf?: { id: 'ID!' }
}

export interface Review {
  __typename: 'Review'
  bookId: string
  stars: number
  text: string | null
  /** The scalars and enums of the schema. Not in an answer. */
  $leaf?: { bookId: 'ID!' }
}

export interface Query {
  __typename: 'Query'
  version: string | null
  me: string | null
  books: Book[] | null
  book: Book | null
  stock: number | null
  /** The arguments of the fields. Not in an answer. */
  $?: { books: { first?: number | null }; book: { id: string }; stock: { id: string } }
}

export interface Mutation {
  __typename: 'Mutation'
  login: string | null
  logout: boolean | null
  addReview: Review | null
  addBook: Book | null
  removeBook: boolean | null
  /** The arguments of the fields. Not in an answer. */
  $?: { login: { name: string; password: string }; addReview: { bookId: string; stars: number; text?: string | null }; addBook: { title: string; author: string }; removeBook: { id: string } }
}

export interface Subscription {
  __typename: 'Subscription'
  reviewAdded: Review | null
  /** The arguments of the fields. Not in an answer. */
  $?: { reviewAdded: { bookId: string } }
}

export interface Schema {
  query: Query
  mutation: Mutation
  subscription: Subscription
}

/** What the client needs at run time: where each field leads, and the type of each argument. */
export const schema: GraphqlSchema<Schema> = {
  query: 'Query',
  mutation: 'Mutation',
  subscription: 'Subscription',
  types: {
    Author: { books: ['Book'] },
    Book: { author: ['Author'] },
    Query: { books: ['Book', { first: 'Int' }], book: ['Book', { id: 'ID!' }], stock: [null, { id: 'ID!' }] },
    Mutation: { login: [null, { name: 'String!', password: 'String!' }], addReview: ['Review', { bookId: 'ID!', stars: 'Int!', text: 'String' }], addBook: ['Book', { title: 'String!', author: 'String!' }], removeBook: [null, { id: 'ID!' }] },
    Subscription: { reviewAdded: ['Review', { bookId: 'ID!' }] },
  },
}
```

## examples/graphql/write-types.ts

```ts
/**
 * Writes what the front end needs of the schema: `pnpm exec tsx examples/graphql/write-types.ts`. The test
 * fails when the files are not those that the schema gives.
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { printSchema } from 'graphql'
import { createGraphqlTypes } from 'hinojs/graphql'
import { schema } from './app.js'

export const files = () => ({
  'graphql-schema.ts': createGraphqlTypes(schema),
  // For a tool that reads GraphQL's own text, such as GraphQL Code Generator. Hino does not need it.
  'schema.graphql': `${printSchema(schema)}\n`,
})

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  for (const [name, text] of Object.entries(files())) {
    const file = fileURLToPath(new URL(`./web/${name}`, import.meta.url))
    // Only when it differs: a watcher would start the server again for the same text, without end.
    if (!existsSync(file) || readFileSync(file, 'utf8') !== text) writeFileSync(file, text)
  }
}
```
