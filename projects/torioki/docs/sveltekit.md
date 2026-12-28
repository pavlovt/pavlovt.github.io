# SvelteKit

## In load

Make the client in `load`, with the `fetch` of the event and the origin of the site:

```ts file=+page.ts
import { createClient } from 'torioki'

export async function load(event: { url: URL; fetch: typeof fetch }) {
  const api = createClient({ baseURL: event.url.origin, fetch: event.fetch })
  return { users: await api<User[]>('/api/users') }
}
```

`event.fetch` answers from the page's own data when the browser takes it over, so the request is not made twice.

`baseURL` is needed: outside a browser torioki does not resolve a relative URL, also with `event.fetch`.

## A cache for one request

`event.fetch` adds the visitor's cookies, so what it brings is [not cached](server.md#a-fetch-that-adds-cookies) on the server without a `scope`. For a cache that lives as long as the request, say that it is one visitor's, and give no `store`:

```ts
export async function load(event: { url: URL; fetch: typeof fetch }) {
  const api = createClient({
    baseURL: event.url.origin,
    fetch: event.fetch,
    cache: { shared: false, staleTime: 5000 },
  })
  const [me, team] = await Promise.all([api<User>('/api/me'), api<User[]>('/api/team')])
  return { me, team }
}
```

A client like this one remembers what it has fetched. `api.dehydrate()` gives that as plain data for the page, and `api.hydrate()` takes it in the browser, so that a query shows it at its first read. See [Server rendering](server-rendering.md).

## A cache for many requests

For a cache that the requests share, make the store once and give the visitor's id as the `scope`. Never use `shared: false` here.

```ts
import { createClient, memoryStore } from 'torioki'

const store = memoryStore()

export async function load(event: { url: URL; fetch: typeof fetch; locals: { userId: string } }) {
  const api = createClient({
    baseURL: event.url.origin,
    fetch: event.fetch,
    cache: { store, scope: event.locals.userId, staleTime: 30_000 },
  })
  return { me: await api<User>('/api/me') }
}
```

A visitor who is not signed in has no id. An empty scope counts as none, so their requests are not cached.

## In the browser

A client in a module serves the pages in the browser, with [`query()`](svelte.md) for what changes while the page is open. No `baseURL` is needed there:

```ts file=api.ts
import { createClient } from 'torioki'

export const api = createClient({ cache: { staleTime: 10_000 } })
```
