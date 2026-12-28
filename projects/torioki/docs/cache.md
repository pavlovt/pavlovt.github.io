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

## What you get with the default

`staleTime` is `0` by default, so nothing is given without asking the server. The cache still does two things:

- **Identical calls that run together share one request.** Ten components that ask for `/me` at once make one request.
- **An `ETag` or `Last-Modified` is sent back.** The server can answer `304 Not Modified`, and the kept body is used.

## A stale answer at once

With `staleWhileRevalidate` a stale answer is given immediately, and a new one is fetched behind it for the next call:

```ts
await api('/menu', { cache: { staleTime: 60_000, staleWhileRevalidate: true } })
```

With `staleIfError` a stale answer is given when the request fails.

## The options

They go in `cache`, on the client or on a call.

| Option | Default | What it does |
|---|---|---|
| `staleTime` | `0` | For how long, in milliseconds, an answer is given without a request. |
| `gcTime` | `300_000` | For how long an answer is kept after it was stored. |
| `staleWhileRevalidate` | `false` | Give a stale answer at once, and fetch behind it. |
| `staleIfError` | `false` | Give a stale answer when the request fails. |
| `tags` | none | Names for [`api.invalidate({ tags })`](invalidation.md#tags). |
| `vary` | none | Header names whose values are part of the key, such as `accept-language`. |
| `scope` | none | Whose data this is. See [Caching on a server](server.md). |
| `key` | none | A function `(request) => string` in place of the built-in key. |
| `store` | memory | Where answers are kept. Client only. See [Stores](stores.md). |
| `shared` | `true` outside a browser | Whether the store is read for more than one user. Client only. |
| `namespace` | `'torioki'` | Begins every key. Client only. |
| `maxBodySize` | `2_000_000` | A longer text is not kept. In characters. Client only. |

If the answer depends on a header, name the header in `vary`. The key does not have it otherwise:

```ts
await api('/news', {
  headers: { 'accept-language': 'bg' },
  cache: { staleTime: 60_000, vary: ['accept-language'] },
})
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

The rest of the server's `Cache-Control`, such as `max-age`, is not read: `staleTime` decides.

## A POST that reads

A `POST` is a write unless the call says otherwise. For a search that is sent as a `POST`, say `cache: true` or give cache options, and the body becomes part of the key:

```ts
const found = await api.post<User[]>('/users/search', { name: 'Ada' }, { cache: { staleTime: 30_000 } })
```
