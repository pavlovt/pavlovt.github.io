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

Do not add a credential here on a server. Put it in `headers`, where it belongs to the call, and read [Caching on a server](server.md).

## onResponse

Gets `{ request, response, cached, stale, options }`. It may return another `Response`. It runs for every answer that is given, also for one from the cache.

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

The cache keeps what the server sent, before the hook. So `api.set` takes the body as the server would send it, wrapped.

## onError

Gets `{ request, error, options }`, and only looks: the error is thrown whatever the hook does. It also hears of what an `onResponse` hook throws, and of failures that no call shows you: a refresh behind a stale answer, a failed request that `staleIfError` answered, or a store that does not answer.
