# Getting started

torioki needs a runtime with `fetch`: a current browser, Node 22.12 or later, or Cloudflare Workers. It has no dependencies.

## Install

```powershell
npm install torioki
```

torioki is not on npm yet, so this command works from its first npm release. Until then, build the package from [its repository](https://github.com/pavlovt/torioki) with `pnpm install` and `pnpm pack`, and install the `.tgz` file that makes.

## Make a client

```ts file=api.ts
import { createClient } from 'torioki'

export const api = createClient({
  baseURL: 'https://api.example.com',
})
```

In a browser `baseURL` can be left out: a relative URL is then resolved against the page's origin. Anywhere else a relative URL needs it.

## Read something

```ts
const users = await api<User[]>('/users', { query: { page: 1 } })
```

`users` is the parsed body. There is no `.json()` to call and no status to check: a status outside 200 to 299 throws a [`ToriokiError`](errors.md).

The type in `<User[]>` is what you say the answer is. torioki does not check it.

## Write something

```ts
const made = await api.post<User>('/users', { name: 'Ada' })
await api.patch(`/users/${made.id}`, { name: 'Ada Lovelace' })
await api.delete(`/users/${made.id}`)
```

A plain object or an array is sent as JSON. After each of these, what was kept of `/users` is dropped, so the next read gets the new list.

## Turn the cache up

A new client has `staleTime: 0`: every call goes to the network, and identical calls that run at the same time share one request. Give a `staleTime` to have answers given again without a request:

```ts
const api = createClient({
  baseURL: 'https://api.example.com',
  cache: { staleTime: 60_000 },
})

await api('/users') // a request
await api('/users') // within a minute: from the cache
```

[How the cache works](cache.md) has the rest. On a server, read [Caching on a server](server.md) first.

## Show it

In Svelte, `query()` makes a call reactive:

```ts file=todos.svelte.ts
import { query } from 'torioki/svelte'

export const todos = query<Todo[]>(api, () => '/todos')
```

`todos.current`, `todos.loading` and `todos.error` are then read in a template. See [Svelte](svelte.md).
