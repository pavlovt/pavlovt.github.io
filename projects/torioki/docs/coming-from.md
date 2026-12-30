# Coming from ofetch, axios or TanStack Query

## From ofetch

Most of it is the same: calls give the parsed body, a bad status throws, and `baseURL`, `query`, `timeout`, `raw` and `create` are there.

What is different:

- **There are no retries unless you set `retry`.** ofetch retries most requests once by default.
- `ignoreResponseError` and `responseType` are there.
- To refresh a token, use `onUnauthorized` instead of an `onResponseError` that calls again: it runs once for all waiting calls.
- `post`, `put` and `patch` are functions, and take the body as the second argument.
- Hooks get a `Request`, not a URL and options.
- There is a cache. With the default `staleTime: 0` it shares requests that run together, and gives nothing without asking.

## From axios

| axios | torioki |
|---|---|
| `(await axios.get('/users')).data` | `await api('/users')` |
| `axios.post('/users', body, config)` | `api.post('/users', body, options)` |
| `params: { page: 1 }` | `query: { page: 1 }` |
| `axios.create({ baseURL })` | `createClient({ baseURL })` |
| the response with its status and headers | `api.raw('/users')` |
| `error.response.status`, `error.response.data` | `error.status`, `error.data` |
| interceptors | `onRequest`, `onResponse`, `onError` |

There is no `interceptors` alias. An axios interceptor gets a config object, and a hook here gets a `Request`, so an alias would look the same and behave differently.

There is no upload or download progress.

## From TanStack Query

```ts no-check
// TanStack Query
const todos = createQuery(() => ({
  queryKey: ['todos', filter.status],
  queryFn: async () => {
    const response = await fetch(`/api/todos?status=${filter.status}`)
    if (!response.ok) throw new Error('Failed to load')
    return response.json()
  },
}))

// torioki
const todos = query(api, () => ({ url: '/todos', query: { status: filter.status } }))
```

- **There are no query keys.** The method and the URL are the key.
- **There is no `useMutation`.** Call `api.post`, and the queries at that path load again. When a write changes another path, name it in [`invalidates`](invalidation.md#what-a-write-drops).
- **There is no provider in the browser.** The client is a value that you import. React that renders on a server has [`<ToriokiProvider>`](react.md#on-a-server).
- **`gcTime` counts from when an answer was stored**, not from when it was last used, because a store such as Redis only knows a lifetime from the write.
- `placeholderData: keepPreviousData` is `keepPrevious: true`.
- `refetchOnWindowFocus` is on by default there. `refetchOnFocus` is off by default here.

`refetchInterval` and `select` are the same. A mutation with an optimistic update is `action()` around `change(value, write)` of a query. To keep answers across a reload there is [`indexedDBStore()`](browser.md#a-store-that-survives-a-reload). TanStack Query has infinite queries and devtools. torioki has neither. If you need them, stay with it. For server rendering there are [`torioki/sveltekit`](sveltekit.md), [`<Hydrate>` of React](react.md#on-a-server), [`torioki/next`](next.md), and [`dehydrate()` and `hydrate()`](server-rendering.md) for anything else.
