# Hino

[Hino](https://pavlovt.github.io/projects/hino/) is an application layer for Hono. torioki works with it on both ends.

## The typed client

Hino's typed client takes a `fetch`. Give it `api.fetch`, and typed calls get the cache, the shared requests, the time limit and the retries:

```ts
import { createClient as createTypedClient } from 'hinojs/client'

const client = createTypedClient<Api>(manifest, { fetch: api.fetch })
```

Errors stay those of Hino's client. Streams and sockets pass through.

A write of the typed client drops what it made old, as a write of `api` does, and with `writeId: true` of the client it carries [the id of the write](streams.md#a-write-of-your-own) too. A controller reads it with `c.req.header('x-torioki-write')` and puts it into the event that it adds to its feed. The page then gives it to `followChanges`, or to `api.invalidate(target, { writeId })` where it reads the feed with the typed client.

Hino's typed client takes its types from the server's code, so it is for a front end in the same repository. A front end elsewhere gets them from the document that Hino serves: see [OpenAPI](openapi.md).

## Typed calls in a query

`request()` of Hino's client, from hinojs 0.62.0, gives a call without sending it. A query takes it as its source: the query is typed by the controller, and the call gets everything torioki does.

```ts no-check
const client = createTypedClient<Api>(manifest)
const user = query(api, () => client.users.get.request({ params: { id: selected.id } }))

user.current // what UserController.get returns, or undefined
```

- `api` sends it, so its `headers`, hooks, retries and `onUnauthorized` apply. Give the base URL to one of the two clients.
- A write needs no source: `await client.users.create({ body })` on a client whose `fetch` is `api.fetch` drops what it made old, and the query loads again.
- For a route with `responses`, the type is that of its `2xx` bodies; any other status is the query's `error`.
- A query that a server waited for is [handed to the browser](server-rendering.md#what-is-handed-over-and-what-is-not), which does not ask again, as long as `accept` is the only header of the call. Hino's typed client adds others to a call with a body, to a call of an app that is versioned by a header, and where the typed client is given `headers` or cookies of its own: such an answer stays on the server.

## Hino's stores

Every store of `hinojs/cache` is a torioki store as it is. There is no adapter to install:

```ts
import { redisStore } from 'hinojs/cache'

const rates = createClient({
  baseURL: 'https://rates.example.com',
  headers: { authorization: `Bearer ${serviceKey}` },
  cache: { store: redisStore(redis, { prefix: 'torioki:' }), scope: 'service', staleTime: 60_000 },
})
```

`scope: 'service'` says that the key is the same for every user. See [Caching on a server](server.md#one-key-for-everyone).

## In tests

A Hono app answers a request without a server. Give its `request` as the `fetch`:

```ts no-check
const api = createClient({ baseURL: 'http://localhost', fetch: (request, init) => app.request(request, init) })
```
