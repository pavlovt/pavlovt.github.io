# Hino

[Hino](https://pavlovt.github.io/projects/hino/) is an application layer for Hono. torioki works with it on both ends.

## The typed client

Hino's typed client takes a `fetch`. Give it `api.fetch`, and typed calls get the cache, the shared requests, the time limit and the retries:

```ts
import { createClient as createTypedClient } from 'hinojs/client'

const client = createTypedClient<Api>(manifest, { fetch: api.fetch })
```

Errors stay those of Hino's client. Streams and sockets pass through.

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
