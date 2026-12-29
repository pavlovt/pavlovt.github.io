# torioki for agents

For a coding assistant, and for who checks its work. torioki looks like axios, ofetch and TanStack Query, and differs from each. Its docs are in the package, in `node_modules/torioki/docs/`, and they match the version in use. The types in `node_modules/torioki/dist/` say on each export and option what it does.

## The rules in short

- A call gives the data. It throws on a bad status.
- The method and the URL are the key of the cache. There are no query keys.
- A write drops what it made old. Queries of that path load again by themselves.
- Retries are off until `retry` is set.
- On a server, a request with a credential is not kept until a `scope` says whose it is. The client of a module never renders a page there.

## What habit writes, and what to write

Each wrong sample below does not compile. The comment has the error.

### The data is the answer

```ts wrong
const users = await api<User[]>('/users')
users.data // error: Property 'data' does not exist on type 'User[]'
users.json() // error: Property 'json' does not exist on type 'User[]'
```

```ts
const users = await api<User[]>('/users')
const response = await api.raw<User[]>('/users') // with `status` and `headers`
```

A bad status throws a `ToriokiError` with `status` and `data`. There is no `ok` to check. To make failures into the app's own error, give the client `mapError`: do not wrap every call and every `query.error`.

### The body is the second argument

`api.post(url, { body })` compiles, and sends an object with a `body` field. Give the body itself:

```ts
await api.post('/users', { name: 'Ada' })
await api.post('/search', { name: 'Ada' }, { query: { page: 2 } })
```

### Query keys and a query function

```ts wrong
import { useQuery } from 'torioki/react'

export function Users() {
  // error: No overload matches this call
  useQuery(api, { queryKey: ['users'], queryFn: () => api('/users') })
  return null
}
```

```tsx
import { useQuery } from 'torioki/react'

export function Users() {
  const users = useQuery<User[]>(api, '/users')
  return <p>{users.current?.length}</p>
}
```

The client is a value that a module exports. In a browser there is no provider.

### `current`, not `data`

```ts wrong
import { useQuery } from 'torioki/react'

export function Users() {
  const users = useQuery<User[]>(api, '/users')
  return users.data // error: Property 'data' does not exist on type 'Query<User[]
}
```

A query has `current`, `loading`, `error`, `stale` and `storedAt`.

### The source is a function in Svelte, Vue and Angular, a value in React

```ts wrong
import { query } from 'torioki/svelte'

const users = query(api, '/users') // error: No overload matches this call
```

```ts
import { query } from 'torioki/svelte'

const selected = $state({ id: null as number | null })
const user = query<User>(api, () => (selected.id ? `/users/${selected.id}` : null))
```

In Vue it is a function too, which reads `ref.value`: `query(api, () => `/users/${selected.value}`)`. In React the source is the value: `useQuery(api, id ? `/users/${id}` : null)`. It must give the same value while the state is the same: a `Date.now()` in it stops the query with an error.

### Nothing is invalidated after a write

```ts wrong
await api.post('/todos', { title: 'Guide' })
api.invalidateQueries({ queryKey: ['todos'] }) // error: Property 'invalidateQueries' does not exist on type 'Client'
```

```ts
await api.post('/todos', { title: 'Guide' }) // every query of /todos loads again
await api.post('/todos/1/archive', undefined, { invalidates: ['/todos'] }) // a write that changes another path
```

A write drops its own path and the list above it. Name another with [`invalidates`](invalidation.md#what-a-write-drops).

### No interceptors

```ts wrong
api.interceptors.request.use(() => {}) // error: Property 'interceptors' does not exist on type 'Client'
```

```ts
const client = createClient({
  onRequest: ({ request }) => request.headers.set('accept-language', 'bg'),
})
```

A hook gets a `Request`, not a config object. To refresh a token after a `401`, use `onUnauthorized`: it runs once for all calls that wait.

### Retries are off

ofetch and TanStack Query retry by default. torioki does not:

```ts
const client = createClient({ retry: 2 })
```

Only `GET`, `HEAD`, `PUT`, `DELETE` and `OPTIONS` are sent again. A `POST` needs [an idempotency key](errors.md#posts-that-may-be-sent-twice).

### A `POST` is kept only when the call says so

```ts
await api.post('/search', { name: 'Ada' }, { cache: { staleTime: 30_000 } })
```

Without cache options on the call, a `POST` is a write: it is not kept, and it drops.

### On a server

One client serves many users. A request with a credential header is not kept until a `scope` says whose it is:

```ts
await api('/orders', { headers: { authorization: `Bearer ${userToken}` }, cache: { scope: userId } })
```

Use the id of the user, not the token. Never set `cache: { shared: false }` on a client that lives longer than a request.

A page is rendered by the client of the request, never by the client of a module: [`requestClient`](next.md) in Next.js, [`eventClient` and `pageClient`](sveltekit.md) in SvelteKit, [`<ToriokiProvider>`](react.md#on-a-server) in React, [`createTorioki`](vue.md#on-a-server) in Vue, which [`torioki/nuxt`](nuxt.md) does by itself, and [`provideTorioki`](angular.md#on-a-server) in Angular.

### A stream is read, and never kept

```ts
const stream = await api('/events', { responseType: 'stream' })
const reader = stream!.getReader()
```

An answer of `text/event-stream` or of lines of JSON is a stream without saying so.

## Lines to paste

Into `AGENTS.md`, `CLAUDE.md` or the rules of an editor:

```text
## torioki (HTTP client)

Docs: node_modules/torioki/docs/ (start with for-agents.md). Types: node_modules/torioki/dist/.
- `await api('/x')` gives the data: no `.data`, no `.json()`. A bad status throws.
- `api.post(url, body, options)`: the body is the second argument.
- No query keys, no `queryFn`, no `invalidateQueries`: a write drops its path by itself.
- A query has `current`, not `data`. The source is a function in Svelte, Vue and Angular, a value in React.
- On a server: a request with a credential needs `cache: { scope: userId }` to be kept, and a module's client never renders a page.
```
