# Errors, time limits and retries

A call gives data or throws. A status outside 200 to 299, a failure of the network, a time limit and a body that cannot be parsed all throw a `GetbyError`.

```ts
import { GetbyError } from 'getby.js'

try {
  await api.post('/users', { email: 'taken@example.com' })
} catch (error) {
  if (error instanceof GetbyError && error.status === 409) {
    console.log(error.data) // the parsed body of the response
  } else throw error
}
```

| Field | What it is |
|---|---|
| `kind` | `'http'`, `'network'`, `'timeout'` or `'parse'` |
| `status`, `statusText` | those of the response, when there was one |
| `data` | the parsed body of the error response. JSON and text are read as what they are, also where the call asked for a `blob`, an `arrayBuffer` or a `stream` |
| `request` | the `Request` |
| `response` | the `Response`, when there was one |
| `cause` | what `fetch` or the parser threw |

The message has the method, the URL and the status.

**An abort is not a `GetbyError`.** When you stop a call with a `signal`, it rejects with the reason you gave.

`api.fetch` does not throw for a status, as `fetch` does not. It rejects with what `fetch` threw, or with a `TimeoutError`.

## An error of your own

`mapError` is the one place that makes a failure into the error your app works with. Give it to the client, or to a call, whose own then replaces the client's:

```ts
import { GetbyError } from 'getby.js'

class Refused extends Error {
  status: number | undefined
  detail: unknown
  constructor(error: GetbyError) {
    super(error.message, { cause: error })
    this.status = error.status
    this.detail = error.data
  }
}

const mine = createClient({
  baseURL: '/api',
  mapError: (error) => (error instanceof GetbyError && error.kind === 'http' ? new Refused(error) : error),
})
```

- It gets the `GetbyError` and the `Request`, for all four kinds: a bad status, a failure of the network, a time limit and a body that cannot be parsed.
- What it returns is what the call rejects with, what the `onError` hooks get, and the `error` of a query and of an `action`. Return the error itself to leave it as it is.
- It runs once for a call, after the last attempt of `retry`. Whether a call is made again is decided before it, by the status or by what `fetch` threw.
- It does not run for an abort by the caller, for a status that `ignoreResponseError` lets through, or for what an `onResponse` hook throws.
- When [`staleIfError`](#an-old-answer-in-place-of-an-error) answers, the call gets the old answer and `onError` gets what `mapError` made of the failure.
- When it throws, the call rejects with what it threw, and `onError` does not hear of it.
- It is not async: a promise that it returns is what the call rejects with.

With `api.fetch` there is no `GetbyError` and no status that fails. There, `mapError` gets what `fetch` threw or the `TimeoutError`, and also the reason of an abort.

## Time limits

There is no time limit unless you set one:

```ts
const api = createClient({ timeout: 10_000 }) // milliseconds
```

`timeout` is for one attempt. With `retry: 2`, a call may take three times that, and the waits between.

The limit covers the body as well as the headers, and ends when the body has been read. For a `Response` of `api.fetch` it runs to its end, because you read that body: a body that is still coming then fails with a `TimeoutError`. A stream (`text/event-stream`, lines of JSON) has no limit after its headers.

`timeout` is a number above 0, and at most 2 147 483 647 (about 24 days). A call with another value throws a `TypeError`.

## Retries

There are no retries unless you set them:

```ts
const api = createClient({ retry: 2 }) // up to two more attempts
```

A call is made again after a network error, a time limit, or a status of 408, 425, 429, 500, 502, 503 or 504. Only `GET`, `HEAD`, `PUT`, `DELETE` and `OPTIONS` are, because a `POST` sent twice may do its work twice (see [idempotency keys](#posts-that-may-be-sent-twice)). A body that can be read only once, such as a stream, is not sent again.

The wait is one second, then two, then four, up to 30 seconds. Each time it is between half of that and the whole, by chance, so that clients that failed together do not all try again at the same moment. A `delay` of your own is taken as it is. All of it can be changed:

```ts
await api('/reports', {
  retry: {
    attempts: 3,
    delay: (attempt) => 200 * (attempt + 1),
    statuses: [503],
    methods: ['GET', 'POST'],
  },
})
```

When the server says how long to wait, that is the wait: `retry-after-ms` (OpenAI and Anthropic send it) or `Retry-After`, in seconds or as a date. It is cut to `maxRetryAfter`, 60 seconds unless you set it.

To see the retries, such as for a log, give `onRetry`. It runs before each wait, and only looks:

```ts
await api('/reports', {
  retry: {
    attempts: 3,
    onRetry: ({ attempt, request, response, error, delay }) => {
      console.warn(`retry ${attempt + 1} of ${request.url} in ${delay} ms`, response?.status ?? error)
    },
  },
})
```

`attempt` is the number of tries already repeated, from 0. There is a `response`, which may be read, or the `error` that `fetch` threw. Do not read the body of `request`: the next try sends it. A call with a `retry` of its own replaces that of the client, its `onRetry` too.

## Posts that may be sent twice

A server that knows the `Idempotency-Key` header does the work of a `POST` once, however often it arrives, such as Hino's `@Idempotent()`. For such a server, `idempotencyKey` adds a random key to a `POST` or `PATCH`, the same for all attempts, and lets them be sent again:

```ts
await api.post('/payments', { amount: 10 }, { retry: { attempts: 3, idempotencyKey: true } })
```

A key that the call gives itself, in its `headers`, is kept. Do not turn it on for a server that ignores the header: it would do the work twice.

## Signing in again

`onUnauthorized` runs on a `401`. It refreshes the token, or renews the session, and the call is then built again, so that `headers` gives the new credential, and sent once more.

```ts no-check
let token = await load()

const api = createClient({
  headers: () => ({ authorization: `Bearer ${token}` }),
  async onUnauthorized() {
    const renewed = await api.post<{ token: string }>('/auth/refresh', {}, { onUnauthorized: false })
    token = renewed.token
  },
})
```

- It runs **once** for all the calls that got a `401` at the same time. They wait for it, and each is sent again.
- A request made inside it needs `onUnauthorized: false`, or its own `401` would wait for itself.
- Return `false` to send nothing again, such as after sending the user to the sign-in page. When it throws, the calls get their `401` and `onError` gets what it threw.
- A second `401` is given as it is: it does not run twice for one call.
- A body that can be read only once, such as a stream, cannot be sent again, so it does not run.
- Nothing of the `401` is cached. The `onRequest` hooks run again for the second request.

Calls that share a hook function share its run. On a server, where each visitor has a token of their own, give each visitor's client its own: `api.create({ onUnauthorized })`.

## An old answer in place of an error

With `staleIfError`, a call whose request fails gives the answer that is kept, however old:

```ts
await api('/rates', { cache: { staleTime: 60_000, staleIfError: true } })
```

It is for a request that fails, not for a status of 500. An abort is never answered this way. The `onError` hooks hear of the failure, though the call gets an answer.
