# SvelteKit

`getby.js/sveltekit` has a client for `load`, and the client of a page. With the two, the HTML of the server has the data, and the browser asks for nothing while it takes the page over. The [example](https://github.com/pavlovt/getby/tree/main/examples/sveltekit) is a whole app.

## In load

`eventClient(event)` is the client of one request. It calls through the `fetch` of the event, which adds the visitor's cookies, and resolves a path against the origin of the page. `api.dehydrate()` hands what it fetched to the page:

```ts file=+page.server.ts
import { eventClient } from 'getby.js/sveltekit'

export async function load(event: { url: URL; fetch: typeof fetch }) {
  const api = eventClient(event)
  await api('/api/users', { query: { role: 'admin' } })
  return { answers: api.dehydrate() }
}
```

What it keeps is this request's alone: it needs no `scope`, and a `store` in its options is left out. It takes the options of `createClient`, such as `headers`. With `openapi-typescript`, `eventClient<paths>(event)` is typed by the paths.

A `fetch` in the options is used in place of the event's: for an API that the server calls by itself, in the same process or with a token, where the visitor's cookies are not to go. A path is then resolved against the `baseURL` you give.

## One client for a request

Each `eventClient(event)` is a client of its own, so two `load` functions that each make one share nothing. Make it once for the request, in `handle`, and keep it in `event.locals`, which SvelteKit makes anew for every request:

```ts file=hooks.server.ts
import type { Client } from 'getby.js'
import { eventClient } from 'getby.js/sveltekit'

interface Event {
  url: URL
  fetch: typeof fetch
  locals: { api?: Client }
}

export async function handle(input: { event: Event; resolve: (event: Event) => Promise<Response> }) {
  input.event.locals.api = eventClient(input.event)
  return input.resolve(input.event)
}
```

Never keep it in a module, or in anything that outlives the request: the next visitor would read it.

Calls of one client that ask the same at the same time share one request, and its answers go to the page with `api.dehydrate()`. An app whose `load` functions already pass their data on with `parent()`, and whose browser never calls the API, gains neither: nothing runs at the same time to be shared, and the page has nothing to ask for again. There the client is one way to write the calls and their errors, and no request is saved.

A visitor writes the parameters of a route. Check one before it goes into a path: `..` in it would call another
route, with the visitor's cookies.

Of a call that fails only [a status that stays](server-rendering.md#a-failure-is-handed-over-as-its-status) is handed over, such as a `404`. After any other failure the browser asks again. Catch what the page can do without, such as a `401` of a visitor who is not signed in.

## The page

In the root layout, `pageClient` gives the client that the components use: your own in the browser, and on the server one of this render's own, with the same options.

```svelte
<script lang="ts">
  import { untrack } from 'svelte'
  import { pageClient } from 'getby.js/sveltekit'
  import { page } from '$app/state'
  import { api } from '#lib/api.ts'

  let { children } = $props()
  pageClient(api, untrack(() => page.url))
</script>

{@render children()}
```

A component takes it with `useClient()`, gives it the answers of its `load`, and reads it with [`query()`](svelte.md):

```svelte
<script lang="ts">
  import { untrack } from 'svelte'
  import { query } from 'getby.js/svelte'
  import { useClient } from 'getby.js/sveltekit'

  let { data } = $props()
  const api = useClient()
  // On the server and while the page is taken over,
  api.hydrate(untrack(() => data.answers))
  // and after each new load.
  $effect.pre(() => {
    const answers = data.answers
    untrack(() => api.hydrate(answers))
  })

  const users = query<User[]>(api, () => ({ url: '/api/users', query: { role: 'admin' } }))
</script>
```

Write the call in the query as `load` has it: a call is known by its URL, its query and its body.

The client of the browser is a module, as any other. It serves one visitor, so it can keep answers:

```ts file=api.ts
import { createClient } from 'getby.js'

export const api = createClient({ cache: { staleTime: 10_000 } })
```

Use `useClient()` in components, not this module: on the server the module's client serves every visitor, and knows nothing to show.

## In a universal load

A `+page.ts` runs on the server and in the browser. SvelteKit replays what its `event.fetch` got when the browser takes the page over, when the request has the same URL and headers there:

```ts file=+page.ts
import { eventClient } from 'getby.js/sveltekit'

export async function load(event: { url: URL; fetch: typeof fetch }) {
  const api = eventClient(event)
  return { users: await api<User[]>('/api/users') }
}
```

## A cache for many requests

For a cache that the requests share, make the store once and give the visitor's id as the `scope`, with a client of your own. Never use `shared: false` here.

```ts
import { createClient, memoryStore } from 'getby.js'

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

A visitor who is not signed in has no id. An empty scope counts as none, so their requests are not cached. Such a client is shared, so it has no hand-over: return the data itself.

## Under a typed client

Hino's typed client and openapi-fetch take `api.fetch`. See [Hino](hino.md) and [OpenAPI](openapi.md).
