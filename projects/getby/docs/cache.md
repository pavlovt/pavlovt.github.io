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

### An answer that outlives its reader

A query asks for what somebody reads. When the last reader leaves, or the source becomes another one, its request is aborted, and the age of what it showed counts from when it was stored. So a page that is left early and opened again asks twice, and one that was open for ten minutes starts empty when the visitor comes back a second later. With `finish: true` among the options of a query:

- **The request ends, and its answer is kept.** The next reader has it. `refetch()`, `stop()` and `clear()` abort it all the same, and so does your own `signal`.
- **The keep time counts from the last reader.** What was shown is there for its `gcTime` after the query was left. That is what this client remembers, in the memory of this page: the time in a `store` is not changed, and a reload does not find it for longer.

An answer that a drop came after is not kept, so `api.invalidate()` at sign-out is enough with it too. A call with `cache: false` has nowhere to be kept, and is aborted. For a bound [`resource`](re-runes.md#forgetting-what-was-dropped) `finish` is an option of `bind`, and is about the request alone: a resource remembers its own answers.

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
| `tags` | none | Names for [`api.invalidate({ tags })`](invalidation.md#tags), as texts or lists. |
| `vary` | none | Header names whose values are part of the key, such as `accept-language`. |
| `mode` | none | One of `fetch`'s strings (`'no-store'`, `'reload'`, `'no-cache'`, `'force-cache'`, `'only-if-cached'`), for a call that needs it together with other options. |
| `scope` | none | Whose data this is. See [Caching on a server](server.md). |
| `key` | none | A function `(request) => string` in place of the built-in key. A call for which it gives nothing is not cached. |
| `store` | memory | Where answers are kept. Client only. See [Stores](stores.md). |
| `shared` | `true` outside a browser | Whether the store is read for more than one user. Client only. |
| `namespace` | `'getby'` | Begins every key. Client only. |
| `maxBodySize` | `2_000_000` | A longer text is not kept, nor read whole. In characters. Client only. |

If the answer depends on a header, name the header in `vary`, and each value of it has an answer of its own:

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

## A call as somebody else

A call that sends another credential than its client does (a `cookie`, an `authorization`, an API key, in one of [these headers](server.md#the-rule)), leaves out one of the client's, or has other `credentials`, such as `'omit'`, is a call of another account. Its answer is kept under a key of its own, for the same credentials: the client's own calls never get it. Nor is it handed over by a server, if the credential is in a header or comes from a hook. An answer of a call with other `credentials` alone is handed over, under the name of just that call: a query in the page with the same option finds it.

```ts
declare const other: string

await api('/me') // as the client: on a server, the visitor
await api('/me', { headers: { cookie: other } }) // another answer, kept apart
```

- The key has a hash of the credentials, not the credentials. Where the platform has no SHA-256, as on a page that is not served securely, such a call is not cached, unless it differs by `credentials` alone, where there is nothing to hide.
- So a token given to a call needs no place in `vary`: with no `scope` or `key`, its answer is kept apart without that. On a shared client `vary` does not help either, as such a call is [not cached](server.md#the-rule).
- A `scope` or a `key` of the call says whose the answer is, so the key has no hash then. One of the client does so only if it is a function that takes the request, such as `(request) => userOf(request.headers)`: a text, or `() => session.userId`, is of the client's own account, and the hash is there beside it. An empty `scope`, or a function that gives none, says nothing.
- A `key` that takes the request and leaves the account out, such as `(request) => new URL(request.url).pathname`, gives the answer of one account to another. Say the account in it, or give a `scope` with it.
- A drop is by path, and finds the answers of all of them.
- A `fetch` given to one call, or to `create()`, does not make it another account: SvelteKit's `event.fetch` is given that way, and it is the same visitor. If yours adds a credential of somebody else, say so with a `scope`: `{ fetch: asService, cache: { scope: 'service' } }`.

The same holds for a client made with `create()` whose `headers`, `credentials` or `onRequest` make it another account than the client it was made from:

```ts
declare const serviceKey: string

const service = api.create({ headers: { authorization: `Bearer ${serviceKey}` } })
await service('/me') // its own answer: `api` never gives it, and `service` never gives that of `api`
```

- Its answers have the same hash in their key. So another client for the same account finds them, also after a restart in a [store](stores.md) that lives longer than the process.
- **Give the token of the person who is signed in to `createClient`, not to `create()`.** Or give the client of `create()` a `scope` of its own: `api.create({ headers, cache: { scope: () => userId } })`, and `scope: 'service'` for a service. A `scope` of the client it was made from is not enough.
- Without that, **a token that is renewed is another credential.** Each query on screen is empty from its next load until the new answer comes, also with `keepPrevious`, as it may be another person's. What was kept with the old token stays in the store until its time is over, and in one with a limit, such as `indexedDBStore`, it pushes others out.
- A client made from it in turn shares its answers, unless that one is another account again.
- A client that differs in other things, such as `timeout` or an `accept` header, shares the answers of the first.
- A write through one of them, and `invalidate()`, drops the answers of all.

All cases, with a client on a server, are in [Who gets which answer](server.md#who-gets-which-answer).

## Turning it off

```ts
await api('/users', { cache: false }) // for this call
api.cache.enabled = false // for everything, until you set it back
const plain = createClient({ cache: false }) // for a client
```

`cache` also takes the strings of `fetch`: `'reload'` asks the server and stores the answer, `'no-store'` skips the cache, `'no-cache'` always asks whether the kept answer is still right, and `'force-cache'` gives what is kept whatever its age. `'only-if-cached'` does the same and never asks: with nothing kept the answer is a `504`, as HTTP has it, so `api()` throws and `api.fetch()` gives that `Response`.

A client made with `cache: false` stays off, whatever a call says.

**The browser has a cache of its own**, under this one, which goes by the `Cache-Control` of the answer. These strings go to both. So `cache: 'no-cache'` of a client is not the way to keep the browser's cache out: it has each call ask, whatever its `staleTime`. To have getby alone say how long an answer is fresh, give the mode to `fetch` itself:

```ts
const mine = createClient({
  cache: { staleTime: 60_000 },
  fetch: (input, init) => fetch(input, { ...init, cache: 'no-cache' }),
})
```

## What is kept

All of these have to hold:

- the status is 200 to 299, and not 206;
- the body is text: JSON, `text/*` or XML, in UTF-8. Images and other binary answers pass through, and so do event streams and text that names another `charset`;
- the text is not longer than `maxBodySize`;
- the server did not say `Cache-Control: no-store`, nor `Vary: *`;
- where the store is shared, the answer has no `Set-Cookie` and no `Cache-Control: private`.

Nothing is kept for longer than 24 days, whatever the `staleTime` and the `gcTime`.

What the headers say, the last two of that list, is also read from a `304 Not Modified`. When it has one of them, the kept answer is given for that call and then removed, and a call that waited for the same request makes its own. The other headers of a `304` are written over those of what is kept, as the cache of a browser does: so it has the new `ETag` and the new `Cache-Control`.

## The `Vary` of an answer

A server says with `Vary` which headers of the request its answer depends on. getby keeps, with the answer, what the request had of each of them, and gives the answer only to a request with the same values:

```ts
import { createClient } from 'getby.js'

const api = createClient({ cache: { staleTime: 60_000 } })
// The server answers with `Vary: Accept-Language`.
await api('/news', { headers: { 'accept-language': 'bg' } })
await api('/news', { headers: { 'accept-language': 'en' } }) // a request: the answer that is kept is in Bulgarian
```

- **One answer is kept for a call, the last one.** In the sample the English answer takes the place of the Bulgarian one. To keep both, name the header in `vary`: each value then has a key of its own.
- **A header that no call sends is the same each time.** A browser adds `Accept-Language`, `Origin` and the cookie to a request by itself, and the code of a page does not see them. So `Vary: Cookie` changes nothing in a browser: [`scope`](browser.md#a-store-that-survives-a-reload) says whose an answer is there.
- **A credential is compared too**, such as `Authorization`. What is kept of it is a hash, never its text. So a token that was renewed is another value, and the answers from before it are asked for again. Where there is no SHA-256, on a page that is not served securely, such an answer is not kept.
- **`Accept-Encoding` is not compared:** what is kept is the decoded text.
- **With a `key` function nothing is compared.** The function stands in place of the headers.
- **`Vary: *` is not kept at all.**
- **What `api.set` wrote is compared as the answer it took the place of:** it is given to a request with the values of the one that wrote it. Where no answer was kept, nothing says which headers count, and it is given for every value.

What the client remembers for [`api.known`](server-rendering.md#what-the-client-knows) and for the first read of a query is not compared: where a header of the client changes, such as the language, the old answer is shown until the new one has come.

## Let the server say for how long

By default `staleTime` says for how long an answer is fresh, and the server's `max-age` is not read. With `followMaxAge` the server says it:

```ts
import { createClient } from 'getby.js'

const api = createClient({ cache: { followMaxAge: true, staleTime: 5000 } })
```

- An answer with `Cache-Control: max-age=60` is fresh for 60 seconds, less its `Age`. A client whose cache is [shared](server.md) reads `s-maxage` first.
- `no-cache` is no time at all: the server is asked again, with the `ETag`.
- An answer that says none of these has the `staleTime`.
- It can be set on one call too: `api('/rates', { cache: { followMaxAge: true } })`.

How long an answer is *kept* stays the larger of `staleTime` and `gcTime`. For a `max-age` longer than five minutes, set `gcTime` at least as long, or the answer is let go before it is stale.

## A POST that reads

A `POST` is a write unless the call says otherwise. For a search that is sent as a `POST`, say `cache: true` or give cache options, and the body becomes part of the key. Only a `POST` can be made a read: a `PUT`, a `PATCH` or a `DELETE` is sent every time and drops what it changed, whatever its call says of the cache.

```ts
const found = await api.post<User[]>('/users/search', { name: 'Ada' }, { cache: { staleTime: 30_000 } })
```

The key has a SHA-256 of the body. On a page that is not served securely (`http:` and not `localhost`) the browser has none, and the key has the body itself, as text:

- Only in the memory of the page. With a `store` that you gave, also a `memoryStore()`, on a server, and with `shared: true`, such a call is not cached there.
- Only up to 2,000 characters, with the content type. A longer one is not cached.
- getby does not write the key to a store, another tab, the HTML or the console. It is in what `api.keyOf` gives, in the `key` of `api.where`, `api.peek` and a `set` event, and in `cacheInfo(response).place.key`, though: do not log or send that key when a body may hold a password.

A `key` of your own stands in place of the body, so a call that has one needs no SHA-256, with any store.
