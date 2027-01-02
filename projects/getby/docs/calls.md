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

The options of a client and of a call are the same. A call's option wins over the client's. Headers, the query and hooks are merged. A client made with `cache: false` is the exception: its cache stays off, whatever a call says.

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

What one of them has asked for, the other is given. Not where the new one is another account, with a `cookie`, a token or an API key of its own: then each keeps [its own answers](cache.md#a-call-as-somebody-else). A header of another name, such as `x-role` here, does not say that: name it in `vary` if the answer depends on it.

Every option that is not getby's own goes to `fetch`: `signal`, `credentials`, `mode`, `redirect` and the others.

## The URL

A path is joined to `baseURL`, so `/users` on `https://host/api` is `https://host/api/users`. `//other/x` is a path as any other: a URL of another host is written with its scheme.

`baseURL` may be given with a call too, where one path is on another host or under another prefix: `api('/rates', { baseURL: 'https://rates.example.com' })`. The key of the answer and the paths that a drop names are those of the whole URL, so `api.invalidate('https://rates.example.com/rates')` drops it, and `api.invalidate('/rates')` does not.

A full URL, one with a scheme, is used as it is, and it gets the headers of the client too. A client that has a credential in its headers is therefore for one API.

`query` is added to the URL. `undefined` and `null` are left out, an array repeats the name, a date is its ISO text and a plain object is JSON:

```ts
await api('/users', { query: { page: 2, role: ['admin', 'editor'], search: undefined } })
// /users?page=2&role=admin&role=editor
```

Where an API reads a query in another way, `writeQuery` of the client or of a call writes it. It gets the `query` without what is left out, and gives the text after the `?`:

```ts
const commas = createClient({
  baseURL: 'https://api.example.com',
  writeQuery: (query) =>
    Object.entries(query)
      .map(([name, value]) => `${name}=${[value].flat().map((one) => encodeURIComponent(String(one))).join(',')}`)
      .join('&'),
})
await commas('/users', { query: { role: ['admin', 'editor'] } })
// /users?role=admin,editor
```

The URL is what says which answer is kept, so a server that hands its answers to a browser has to write them in the same way: make both clients with the same function.

### Path parameters

`params` fills the `{name}` of a URL, as the paths of an OpenAPI document are written:

```ts
await api.get('/users/{id}/posts/{post}', { params: { id: 7, post: 'first one' } })
// /users/7/posts/first%20one
```

A value is encoded, so it is always one segment of the path. A call throws before it is sent when a `{name}` has no value, when a value is empty, `.` or `..`, which would make another path of it, and when `params` has a name that the URL has no place for. In axios `params` is the query: here that is `query`, and the last of these errors says so.

`params` is an option of one call and is not merged with the client's. With [a client that knows its API](openapi.md) its names and types are checked.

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

A plain object or an array is sent as JSON with `content-type: application/json`. What `fetch` takes, such as `FormData`, a `Blob`, a string or a stream, is sent as it is. An instance of a class is sent as JSON when it has a `toJSON()`. Any other one, such as a `Map`, is refused with a `TypeError`: `fetch` would send the text `[object Object]` for it.

A plain object with a `File` or a `Blob` in it is sent as `multipart/form-data`. The fields have the names of the object; a list is one field several times, a date is its ISO text and a nested object is JSON in its field. Hino's client makes the same form.

```ts
await api.post('/files', { title: 'Report', file: new Blob(['...']) })
```

## The answer

An answer is parsed by its content type:

| Content type | What you get |
|---|---|
| JSON (`application/json`, `*+json`) | the parsed value |
| `text/*` and XML | a string |
| `text/event-stream`, `application/x-ndjson`, `application/jsonl` | the stream, because it may have no end. See [Streams](streams.md) |
| anything else | a `Blob` |
| no body (204, 205, `HEAD`, an empty JSON body) | `undefined`. With `responseType: 'json'` an empty body of a `GET` is a [failure](errors.md) of the kind `parse`, as one that was cut off |

`responseType` says it by hand: `'json'`, `'text'`, `'blob'`, `'arrayBuffer'` or `'stream'`, and the type of what you get follows it.

The table reads what the server sent, not what the call expects. A site that answers a session that has ended with a redirect to its sign-in page gives that page, as text and with the status 200: `fetch` follows the redirect. `res.json()` failed on it; `api<User[]>('/users')` gives the HTML as a string, whatever type was named. Where every answer is JSON, say so on the client, and such an answer is a failure:

```ts
import { createClient, GetbyError } from 'getby.js'

const strict = createClient({ baseURL: '/api', responseType: 'json' })

const users = await strict<User[]>('/users').catch((error: unknown) => {
  // `kind` is 'parse', `status` is 200, and `data` is the text that came.
  if (error instanceof GetbyError && error.kind === 'parse') return undefined
  throw error
})
```

A call that expects something else names its own, such as `responseType: 'blob'` for a download.

`parseJson` replaces `JSON.parse`, for dates or big numbers:

```ts
const api = createClient({
  parseJson: (text) =>
    JSON.parse(text, (key, value) => (key.endsWith('At') ? new Date(value) : value)),
})
```

## A status that is not thrown

`ignoreResponseError: true` gives a bad status as any answer, as in ofetch. `raw` says which it was, in `ok` and `status`:

```ts
const found = await api.raw('/users/7', { ignoreResponseError: true })
if (!found.ok) console.log(found.status, found.data)
```

Nothing of it is cached, and `onError` does not hear of it. A query, of Svelte or of React, takes a bad status as a failure whatever the client says.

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

## Fields of your platform

A field that is not of `RequestInit` is given to `fetch` beside the request: Node's `dispatcher` for a proxy or a keep-alive agent, or what Next.js and Cloudflare add.

```ts no-check
import { ProxyAgent } from 'undici'

const api = createClient({ dispatcher: new ProxyAgent('http://proxy:8080') })
```

## Stopping a call

```ts
const controller = new AbortController()
const search = api('/search', { query: { q: 'ada' }, signal: controller.signal })
controller.abort()
```

The promise rejects with the reason of your abort, not with a `GetbyError`.
