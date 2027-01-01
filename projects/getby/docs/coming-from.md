# Coming from ofetch, axios or TanStack Query

## From torioki

getby is torioki under a new name. Version 0.32.0 is the first one called getby, and torioki gets no more versions. What to change in an app:

| torioki | getby |
|---|---|
| `npm install torioki` | `npm install getby.js` |
| `from 'torioki'`, `from 'torioki/react'` and the other entries | `from 'getby.js'`, `from 'getby.js/react'` |
| `ToriokiError` | `GetbyError` |
| `ToriokiProvider`, `ToriokiProviderProps` of React | `GetbyProvider`, `GetbyProviderProps` |
| `createTorioki`, `Torioki`, `ToriokiOptions` of Vue | `createGetby`, `Getby`, `GetbyOptions` |
| `provideTorioki`, `ToriokiOptions`, `ToriokiServerOptions` of Angular | `provideGetby`, `GetbyOptions`, `GetbyServerOptions` |
| `toriokiPlugin`, `ToriokiApp` of `torioki/nuxt/runtime` | `getbyPlugin`, `GetbyApp` |
| `torioki: { … }` in `nuxt.config`, and the file `app/torioki.ts` | `getby: { … }`, and `app/getby.ts` |
| `torioki paths` | `getby paths` |
| the header `x-torioki-write` of `writeId: true` | `x-getby-write`: change the server that reads it too |

What is stored has the new name as well: the `namespace` of the keys and the tags, the database of `indexedDBStore()`, the channel of `syncTabs()` and the cookies of `getby.js/next`. So a cache starts empty after the change. Code that compares the `tags` of an event writes `getby:` in front of them. What torioki kept in a browser or in Redis is not removed.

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

| axios | getby |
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

// getby
const todos = query(api, () => ({ url: '/todos', query: { status: filter.status } }))
```

- **There are no query keys.** The method and the URL are the key. Where a write names keys from the top, as `['todos']` for `['todos', 7]`, a [list in `tags`](invalidation.md#tags) does the same.
- **There is no `useMutation`.** Call `api.post`, and the queries at that path load again. When a write changes another path, name it in [`invalidates`](invalidation.md#what-a-write-drops).
- **There is no provider in the browser.** The client is a value that you import. React that renders on a server has [`<GetbyProvider>`](react.md#on-a-server).
- **`gcTime` counts from when an answer was stored**, not from when it was last used, because a store such as Redis only knows a lifetime from the write.
- `placeholderData: keepPreviousData` is `keepPrevious: true`.
- `refetchOnWindowFocus` is on by default there. `refetchOnFocus` is off by default here. So is `refetchOnReconnect`, which is the same as there.

`refetchInterval` and `select` are the same. A mutation with an optimistic update is `action()` around `change(value, write)` of a query. To keep answers across a reload there is [`indexedDBStore()`](browser.md#a-store-that-survives-a-reload). TanStack Query has infinite queries and devtools. getby has [`pages`](re-runes.md#a-list-that-grows-pages) for a list that grows, in the rune files of re-runes only, and no devtools. If you need them, stay with it. For server rendering there are [`getby.js/sveltekit`](sveltekit.md), [`<Hydrate>` of React](react.md#on-a-server), [`getby.js/next`](next.md), and [`dehydrate()` and `hydrate()`](server-rendering.md) for anything else.
