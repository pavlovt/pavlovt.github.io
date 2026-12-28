# OpenAPI

A client that is made from an OpenAPI document works over torioki when it takes a `fetch`. Give it `api.fetch`. There is nothing more to install, and torioki does not read the document.

## A typed client

[openapi-typescript](https://openapi-ts.dev/) writes the types of a document to a file, and [openapi-fetch](https://openapi-ts.dev/openapi-fetch/) makes the calls with them:

```powershell
npx openapi-typescript openapi.json -o schema.d.ts
```

```ts
import createTypedClient from 'openapi-fetch'
import { createClient } from 'torioki'
import type { paths } from './schema.d.ts'

const api = createClient({ baseURL: 'https://api.example.com', cache: { staleTime: 60_000 } })
const typed = createTypedClient<paths>({ baseUrl: 'https://api.example.com', fetch: api.fetch })

const { data, error } = await typed.GET('/api/todos/{id}', { params: { path: { id: 7 } } })
await typed.PATCH('/api/todos/{id}', { params: { path: { id: 7 } }, body: { done: true } })
```

The typed calls get the cache, the shared requests, the time limit and the retries. The types, the path, the query and the body stay those of openapi-fetch.

## What a write drops

openapi-fetch puts `7` in the place of `{id}` before torioki sees the request. So the `PATCH` above drops `/api/todos/7` and the lists at `/api/todos`, as [a write of torioki](invalidation.md#what-a-write-drops) does.

When a write changes something else, drop it by hand:

```ts
await api.invalidate('/api/stock')
```

## Errors

`api.fetch` gives a `Response` whatever its status, so a bad status is what the typed client makes of it: openapi-fetch gives it as `error`, and does not throw. An answer with a bad status is not kept.

A failure of the network or a [time limit](errors.md#time-limits) is thrown, as `fetch` throws it.

## The options of one call

The options of torioki are those of the client that gave the `fetch`. A typed call can change two things.

It can give one of [the `cache` strings of `fetch`](cache.md#turning-it-off):

```ts
await typed.GET('/api/todos', { cache: 'reload' }) // asks the server, and keeps the answer
```

And it can give another `fetch`, of a client with other options. `api.create()` makes one that keeps its answers in the same place:

```ts
const patient = api.create({ timeout: 60_000 })
await typed.GET('/api/todos', { fetch: patient.fetch })
```

## In a query

[`query()`](svelte.md) takes a URL, not a typed call. Give it the URL, and name the type from the document:

```ts
import type { paths } from './schema.d.ts'

type Todos = paths['/api/todos']['get']['responses'][200]['content']['application/json']

const todos = query<Todos>(api, () => ({ url: '/api/todos', query: { status: 'open' } }))
```

The URL of a query is not checked against the document.

The query and the typed client find the same answers, because an answer is known by its URL. A write through either one makes the query load again.

## Other clients

Any client that takes a `fetch` gets the same from `api.fetch`. Only openapi-fetch is tried here: its [example](examples.md) runs with every change.

With [Hino](hino.md) on both ends in one repository, Hino's typed client needs no document and no generated file.
