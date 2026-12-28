# Server rendering

A page that a server renders has its data in the HTML. The browser must then show the same data at its first read, and ask for nothing while it takes the page over. torioki does this in one way for every framework:

1. Make a client for the request.
2. Await the calls that the page needs, before it is rendered.
3. Put `api.dehydrate()` in the page. If you write it into a `<script>` yourself, write `<` as `\u003c`: `JSON.stringify(data).replace(/</g, '\\u003c')`. What the framework carries, such as the data of a `load` in SvelteKit, is escaped already.
4. In the browser, give it to `api.hydrate()` before a query is read.

```ts
import { createClient, type Dehydrated } from 'torioki'

// On the server, once for each request.
export async function answersOf(request: { origin: string; fetch: typeof fetch }): Promise<Dehydrated> {
  const api = createClient({ baseURL: request.origin, fetch: request.fetch, cache: { shared: false } })
  await Promise.all([api('/api/todos'), api('/api/me')])
  return api.dehydrate()
}
```

```ts
// In the browser, with the client that the queries use.
api.hydrate(answers)
```

In SvelteKit, [`torioki/sveltekit`](sveltekit.md) does the first two and keeps the client of the page. In React, [`<ToriokiProvider>` and `<Hydrate>`](react.md#on-a-server) do the last two, and in Next.js [`torioki/next`](next.md) has the client of a request for them. An entry for Nuxt is planned; until then the framework's own way carries the data: a payload.

## What the client knows

A client remembers the parsed answers of its calls, 500 at most. A query shows such an answer at its first read, with no `initial` in between, also when another query or a plain `api()` call fetched it. `dehydrate()` gives what is remembered as plain data, and `hydrate()` takes it.

- **Only an answer that is cached is remembered.** A call with `cache: false`, a failure, a stream and a file are not, so they are never carried.
- **It follows the cache.** A write, `api.invalidate` and `api.set` reach what is remembered as they reach the store.
- **A call is known by how it is written:** its method, its URL with the query, its body, and any option that may say whose the answer is, such as a header or a `scope`. `'/todos?status=open'` and `{ url: '/todos', query: { status: 'open' } }` are the same call. Write the call on the server as the query has it.
- **A URL of the client's own origin is carried as a path**, so the origin of the server may differ from the one the browser sees.
- **The data is shared, not copied.** Do not change an answer that a call gave you.

## An answer of the server is fresh for a moment

An answer that `hydrate()` brought counts as fresh for five seconds, whatever the `staleTime`: the server has just fetched it. A query that reads it in that time shows it, is not `loading`, and makes no request. After that the usual rules hold: a drop fetches it again, and so does `refetch()`.

A query that is on the screen when `hydrate()` brings a newer answer for its source shows that answer.

## On the server

- **A read never starts a request there.** `current` is what the client of the request knows, or `initial`.
- **`load()` of a query fetches there too.** It gives the data and never rejects. Use it where the framework waits for a promise before it renders.

```ts
const todos = query<Todo[]>(api, () => '/api/todos')
const list = await todos.load()
```

## One visitor's data

The client that renders a page on a server must be the request's own, made with `cache: { shared: false }`. A client that a module exports is read by the next visitor.

torioki holds to this by itself: a client whose cache is [shared between visitors](server.md) remembers nothing. Outside a browser that is every client without `shared: false`. On such a client a query shows no answer before it has loaded it, `known()` gives nothing, and `dehydrate()` and `hydrate()` throw.

A client made with `api.create()` has a memory of its own.
