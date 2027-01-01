# Hooks

A hook is a function that runs at one point of every call. Give one or a list, on the client or on a call. The client's run before the call's.

```ts
const api = createClient({
  onRequest: ({ request }) => {
    request.headers.set('x-request-id', crypto.randomUUID())
  },
  onResponse: ({ request, response, cached }) => {
    console.log(request.method, request.url, response.status, cached ? 'cache' : 'network')
  },
  onError: ({ request, error }) => {
    console.error(request.url, error)
  },
})
```

## onRequest

Gets `{ request, options }`. It may change the headers of the request, or return another `Request`. It may be async.

It also runs when nothing is sent: for `api.peek`, `api.set`, `api.keyOf` and `api.where`. Where a call is kept depends on its URL and its headers, so they need the request as the hook leaves it. A load of a query runs it up to three times. Do not count requests in it.

Do not add a credential here on a server. Put it in `headers`, where it belongs to the call, and read [Caching on a server](server.md).

## onResponse

Gets `{ request, response, cached, stale, options }`. It may return another `Response`. It runs for every answer of the server that is given, also for one from the cache. It does not run for an answer that was written with `api.set` or `query.set`.

An API that wraps every body can be unwrapped here:

```ts
const api = createClient({
  onResponse: async ({ response }) => {
    // A `204` and an answer to a `HEAD` have no body to unwrap.
    if (!response.ok || !response.body) return
    const { data } = await response.json()
    // With the status and the headers of the answer.
    return Response.json(data, response)
  },
})
```

The cache keeps what the server sent, before the hook, and the hook runs each time that answer is given. `api.set` and `query.set` take the value as a call gives it, unwrapped: what is written by hand is marked, and no `onResponse` hook runs on it.

## onError

Gets `{ request, error, options }`, and only looks: the error is thrown whatever the hook does. With [`mapError`](errors.md#an-error-of-your-own), the error is what that made. It also hears of what an `onResponse` hook throws, and of failures that no call shows you: a refresh behind a stale answer, a failed request that `staleIfError` answered, or a store that does not answer.
