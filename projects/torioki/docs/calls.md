# Calls and options

A client is a function. Call it with a URL and options, or use a shortcut for the method.

```ts
const users = await api<User[]>('/users')
const user = await api.get<User>('/users/7')
const made = await api.post<User>('/users', { name: 'Ada' })
await api.put('/users/7', { name: 'Ada' })
await api.patch('/users/7', { name: 'Ada' })
await api.delete('/users/7')
await api.head('/users')
```

`get`, `head` and `delete` take `(url, options)`. `post`, `put` and `patch` take `(url, body, options)`.

## Defaults and one call

The options of a client and of a call are the same. A call's option wins over the client's. Headers, the query and hooks are merged.

```ts
const api = createClient({
  baseURL: 'https://api.example.com',
  headers: { 'accept-language': 'en' },
  timeout: 10_000,
})

await api('/reports', { timeout: 60_000 }) // this one may take a minute
```

`create()` makes a client with other defaults that shares the cache of the first:

```ts
const admin = api.create({ headers: { 'x-role': 'admin' } })
```

Every option that is not torioki's own goes to `fetch`: `signal`, `credentials`, `mode`, `redirect` and the others.

## The URL

A path is joined to `baseURL`, so `/users` on `https://host/api` is `https://host/api/users`. A full URL is used as it is.

`query` is added to the URL. `undefined` and `null` are left out, and an array repeats the name:

```ts
await api('/users', { query: { page: 2, role: ['admin', 'editor'], search: undefined } })
// /users?page=2&role=admin&role=editor
```

## Headers

`headers` is an object, a `Headers`, or a function that gives one. A function may be async, and the client's runs for every call, so a token is never an old one:

```ts
const api = createClient({
  headers: async () => ({ authorization: `Bearer ${await token()}` }),
})
```

In an object, `null` takes out a header that the client would add:

```ts
await api('/public', { headers: { authorization: null } })
```

## The body

A plain object or an array is sent as JSON with `content-type: application/json`. What `fetch` takes, such as `FormData`, a `Blob`, a string or a stream, is sent as it is.

```ts
const form = new FormData()
form.set('title', 'Report')
await api.post('/files', form)
```

## The answer

An answer is parsed by its content type:

| Content type | What you get |
|---|---|
| JSON (`application/json`, `*+json`) | the parsed value |
| `text/*` and XML | a string |
| `text/event-stream`, `application/x-ndjson`, `application/jsonl` | the stream, because it may have no end |
| anything else | a `Blob` |
| no body (204, 205, `HEAD`, an empty JSON body) | `undefined` |

`responseType` says it by hand: `'json'`, `'text'`, `'blob'`, `'arrayBuffer'` or `'stream'`. `parseJson` replaces `JSON.parse`, for dates or big numbers:

```ts
const api = createClient({
  parseJson: (text) =>
    JSON.parse(text, (key, value) => (key.endsWith('At') ? new Date(value) : value)),
})
```

## The status and the headers too

`raw` gives the data with what surrounds it:

```ts
const full = await api.raw<User[]>('/users')
full.data // User[]
full.status // 200
full.headers.get('x-total-count')
full.cached // true when no new body came over the network
full.stale // true when it is older than the staleTime
```

## A plain Response

`api.fetch` behaves as `fetch` does, with the cache, the time limit and the retries under it. A status of 400 or above is a `Response` and not an error. Give it to any library that takes a `fetch`:

```ts
const response = await api.fetch('/users')
```

A `Response` made from the cache has an empty `url`, because the platform does not let it be set. `cacheInfo(response)` says where it came from.

## A fetch of your own

`fetch` replaces the function that makes the request. It gets a `Request` and an `init`. Pass both on: with a `timeout`, the signal that ends the request is in `init`, and a function that leaves it out has no time limit.

```ts
const api = createClient({
  timeout: 10_000,
  fetch: (request, init) => fetch(request, init),
})
```

## Stopping a call

```ts
const controller = new AbortController()
const search = api('/search', { query: { q: 'ada' }, signal: controller.signal })
controller.abort()
```

The promise rejects with the reason of your abort, not with a `ToriokiError`.
