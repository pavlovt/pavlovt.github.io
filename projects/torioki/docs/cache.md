# How the cache works

A client keeps the answers of `GET` and `HEAD` requests. You name nothing: an answer is known by its method and its URL, with the query sorted.

```ts
const api = createClient({
  baseURL: 'https://api.example.com',
  cache: { staleTime: 60_000 },
})
```

## Fresh and stale

An answer is **fresh** for `staleTime` milliseconds after it was stored, and is then given without a request. After that it is **stale**: the call goes to the network, and the old answer is used to ask only whether anything changed.

An answer is removed `gcTime` milliseconds after it was stored, five minutes by default. When `staleTime` is longer than `gcTime`, it is kept for the `staleTime`.

The same holds for the parsed answers that a client and a query remember, to show at once: one that is older is not shown, and the call asks first. The time counts from when the answer was stored, or last confirmed by the server with a `304`. `api.known` gives nothing for a call whose own `gcTime` is shorter than the age of the answer. An answer that came with [`hydrate()`](server-rendering.md) counts from the hand-over.

Only a query that is being read keeps what it shows for longer: nothing is taken from a page that is left open. Use [`refetchInterval` or `refetchOnFocus`](svelte.md#the-options) there.

## What you get with the default

`staleTime` is `0` by default, so nothing is given without asking the server. The cache still does two things:

- **Identical calls that run together share one request.** Ten components that ask for `/me` at once make one request.
- **An `ETag` or `Last-Modified` is sent back.** The server can answer `304 Not Modified`, and the kept body is used. An answer that the server confirms again and again stays: it is stored anew when more than half of its `gcTime` is over, so its `ETag` is not lost after five minutes.

## A stale answer at once

With `staleWhileRevalidate` a stale answer is given immediately, and a new one is fetched behind it for the next call:

```ts
await api('/menu', { cache: { staleTime: 60_000, staleWhileRevalidate: true } })
```

With `staleIfError` a stale answer is given when the request fails.

## The options

They go in `cache`, on the client or on a call. The call's option is used in place of the client's, except `vary` and `tags`: these lists are joined.

| Option | Default | What it does |
|---|---|---|
| `staleTime` | `0` | For how long, in milliseconds, an answer is given without a request. |
| `followMaxAge` | `false` | The server's `max-age` says for how long, in place of `staleTime`. See [below](#let-the-server-say-for-how-long). |
| `gcTime` | `300_000` | For how long an answer is kept after it was stored. |
| `staleWhileRevalidate` | `false` | Give a stale answer at once, and fetch behind it. |
| `staleIfError` | `false` | Give a stale answer when the request fails. |
| `tags` | none | Names for [`api.invalidate({ tags })`](invalidation.md#tags). |
| `vary` | none | Header names whose values are part of the key, such as `accept-language`. |
| `mode` | none | One of `fetch`'s strings (`'no-store'`, `'reload'`, `'no-cache'`, `'force-cache'`), for a call that needs it together with other options. |
| `scope` | none | Whose data this is. See [Caching on a server](server.md). |
| `key` | none | A function `(request) => string` in place of the built-in key. |
| `store` | memory | Where answers are kept. Client only. See [Stores](stores.md). |
| `shared` | `true` outside a browser | Whether the store is read for more than one user. Client only. |
| `namespace` | `'torioki'` | Begins every key. Client only. |
| `maxBodySize` | `2_000_000` | A longer text is not kept, nor read whole. In characters. Client only. |

If the answer depends on a header, name the header in `vary`. The key does not have it otherwise:

```ts
await api('/news', {
  headers: { 'accept-language': 'bg' },
  cache: { staleTime: 60_000, vary: ['accept-language'] },
})
```

The `vary` and the `tags` of the client, of `create()` and of the call are one list, without repeats. The same holds for the options of a query and the `cache` of its source. A call cannot take a header out of the key, or a name away from an answer:

```ts
const api = createClient({ cache: { vary: ['accept-language'], tags: ['all'] } })

// The key has both headers, and `invalidate({ tags: ['all'] })` drops this answer too.
await api('/news', { cache: { vary: ['accept'], tags: ['news'] } })
```

## Turning it off

```ts
await api('/users', { cache: false }) // for this call
api.cache.enabled = false // for everything, until you set it back
const plain = createClient({ cache: false }) // for a client
```

`cache` also takes the strings of `fetch`: `'reload'` asks the server and stores the answer, `'no-store'` skips the cache, `'no-cache'` always asks whether the kept answer is still right, and `'force-cache'` gives what is kept whatever its age.

## What is kept

All of these have to hold:

- the status is 200 to 299, and not 206;
- the body is text: JSON, `text/*` or XML. Images and other binary answers pass through, and so do event streams;
- the text is not longer than `maxBodySize`;
- the server did not say `Cache-Control: no-store`;
- where the store is shared, the answer has no `Set-Cookie` and no `Cache-Control: private`.

The last two are also read from a `304 Not Modified`. When it has one of them, the kept answer is given for that call and then removed, and a call that waited for the same request makes its own. The other headers of a `304` are written over those of what is kept, as the cache of a browser does: so it has the new `ETag` and the new `Cache-Control`.

## Let the server say for how long

By default `staleTime` says for how long an answer is fresh, and the server's `max-age` is not read. With `followMaxAge` the server says it:

```ts
import { createClient } from 'torioki'

const api = createClient({ cache: { followMaxAge: true, staleTime: 5000 } })
```

- An answer with `Cache-Control: max-age=60` is fresh for 60 seconds, less its `Age`. A client whose cache is [shared](server.md) reads `s-maxage` first.
- `no-cache` is no time at all: the server is asked again, with the `ETag`.
- An answer that says none of these has the `staleTime`.
- It can be set on one call too: `api('/rates', { cache: { followMaxAge: true } })`.

How long an answer is *kept* stays the larger of `staleTime` and `gcTime`. For a `max-age` longer than five minutes, set `gcTime` at least as long, or the answer is let go before it is stale.

## A POST that reads

A `POST` is a write unless the call says otherwise. For a search that is sent as a `POST`, say `cache: true` or give cache options, and the body becomes part of the key:

```ts
const found = await api.post<User[]>('/users/search', { name: 'Ada' }, { cache: { staleTime: 30_000 } })
```
