# API

## torioki

| Export | What it is |
|---|---|
| `createClient(options?)` | Makes a [client](#the-client). |
| `createClient<paths>(options?)` | Makes a client that [knows its API](openapi.md), from the `paths` of an OpenAPI document. |
| `ToriokiError` | What a call throws. See [Errors](errors.md). |
| `readEvents(from)` | The events of an event stream, as they come. See [Streams](streams.md). |
| `readLines(from, parse?)` | The lines of a stream of JSON, each parsed. |
| `memoryStore({ max })` | The store in memory. See [Stores](stores.md). |
| `cacheInfo(response)` | `cached`, `stale` and `storedAt` of a `Response` that `api.fetch` gave. |

The types `Client`, `ClientOptions`, `CacheOptions`, `RawResponse`, `Kept`, `Known`, `Dehydrated`, `Store`, `Invalidation`, `ClientEvent`, `ServerEvent` and those of the hooks are exported too, and those of a client that knows its API: `TypedClient`, `DataOf`, `BodyOf`, `QueryOf`, `ParamsOf`, `PathsOf`, `Method` and `Params`.

## The client

| | |
|---|---|
| `api(url, options?)` | The parsed body. |
| `api.get`, `api.head`, `api.delete` | `(url, options?)` |
| `api.post`, `api.put`, `api.patch` | `(url, body?, options?)` |
| `api.raw(url, options?)` | `{ data, status, statusText, headers, url, ok, cached, stale, response }` |
| `api.fetch(input, init?)` | A `Response`, as `fetch` gives. |
| `api.invalidate(target?)` | Drops a path, `{ exact }`, `{ tags }`, a list of them, or everything. |
| `api.peek(url, options?)` | `{ data, stale, storedAt }` or `undefined`. Never a request. The `onRequest` hooks run. |
| `api.set(url, value, options?)` | Writes an answer, as a call is to give it: no `onResponse` hook runs on it. `false` when the call is not one that is cached. |
| `api.subscribe(listener)` | Hears of `set` and `invalidate`. Gives the function that stops it. |
| `api.dehydrate()` | The answers the client knows, as plain data. See [Server rendering](server-rendering.md). |
| `api.hydrate(data)` | Takes what `dehydrate()` gave on the server. |
| `api.cache.enabled` | Turns the cache off and on while the app runs. |
| `api.create(options?)` | A client with other defaults, and the same store and events. |

`url` is a string, a `URL` or a `Request`.

`api.keyOf`, `api.where`, `api.drops`, `api.read`, `api.known`, `api.forget` and `api.onHydrate` are for code that builds a reactive layer on the client. You do not need them otherwise.

`api.known(url, options?)` gives what the client knows of a call at once, without a read of the store, and nothing once the answer is older than the call keeps one (its `gcTime`): `{ data, key, tags, scope, hydrated, fresh, storedAt }` or `undefined`. `api.forget(url, options?)` makes it forget that. `api.onHydrate(listener)` runs the listener after each `hydrate()` that brought something.

## Options

Of a client and of a call.

| Option | Default | What it does |
|---|---|---|
| `baseURL` | none | Relative URLs are joined to it. In a browser, the page's origin otherwise. |
| `headers` | none | An object, a `Headers`, pairs, or a function that gives one. |
| `query` | none | Added to the URL. |
| `params` | none | The values of `{id}` and the like in the URL. See [path parameters](calls.md#path-parameters). |
| `body` | none | A plain object or an array is sent as JSON. |
| `fetch` | the global one | The function that makes the request. |
| `timeout` | none | Milliseconds for one attempt: above 0, and at most 2 147 483 647. |
| `retry` | `0` | A number, or `{ attempts, delay, statuses, methods, maxRetryAfter, idempotencyKey, onRetry }`. See [retries](errors.md#retries). |
| `onUnauthorized` | none | Runs on a `401`, once for all who wait; the call is then sent once more. |
| `ignoreResponseError` | `false` | A bad status is given as any answer, not thrown. |
| `mapError` | none | Makes the `ToriokiError` of a failed call into [an error of your own](errors.md#an-error-of-your-own), for calls and queries. |
| `dispatcher` | none | Node's; with any other field that is not of `RequestInit`, given to `fetch`. |
| `responseType` | by content type | `'json'`, `'text'`, `'blob'`, `'arrayBuffer'` or `'stream'`. |
| `parseJson` | `JSON.parse` | How JSON text is read. |
| `cache` | on | `false`, `true`, [cache options](cache.md#the-options), or one of `fetch`'s own strings. |
| `invalidates` | `'auto'`; `false` for a `POST` that asks for the cache | What a write drops: `'auto'`, `false`, or a list. |
| `onRequest`, `onResponse`, `onError` | none | [Hooks](hooks.md): a function or a list. |

Every other option goes to `fetch`.

## torioki/svelte

| Export | What it is |
|---|---|
| `query(api, source, options?)` | A reactive query. See [Svelte](svelte.md). |
| `action(api, write)` | The state of a write: `run`, `pending` and `error`. See [Svelte](svelte.md#the-state-of-a-write). |

## torioki/re-runes/react, /vue and /angular

| Export | What it is |
|---|---|
| `query(api, source, options?)` | The query of `torioki/svelte` for the rune files of that framework. See [re-runes](re-runes.md). |
| `action(api, write)` | The state of a write: `run`, `pending` and `error`. |

## torioki/react

| Export | What it is |
|---|---|
| `useQuery(api, source, options?)` | A query in a component. The source is a value. See [React](react.md). |
| `useAction(api, write)` | The state of a write: `run`, `pending` and `error`. See [React](react.md#the-state-of-a-write). |
| `<ToriokiProvider client baseURL?>` | Gives the components below it their client: `client` in a browser, one of the render's own on a server. See [React](react.md#on-a-server). |
| `useClient()`, `useClient(api)` | The client of the nearest provider, or the one that a provider gives for `api`. |
| `<Hydrate data client?>` | Gives that client what `api.dehydrate()` gave on the server, before the components below it are rendered. |

The types `UseQuery`, `ToriokiProviderProps` and `HydrateProps` are exported too, with the types of a query.

## torioki/next

| Export | What it is |
|---|---|
| `requestClient(options)` | Gives a function that gives the client of the present request, for Server Components: one for each request, with the visitor's cookies for `origin`. The options are those of `createClient`, and `origin`. See [Next.js](next.md). |

The type `RequestClientOptions` is exported too.

## torioki/sveltekit

| Export | What it is |
|---|---|
| `eventClient(event, options?)` | The client of one request, for `load`. See [SvelteKit](sveltekit.md). |
| `pageClient(api, url)` | The client of a page, in the root layout: `api` in the browser, one of the render's own on the server. |
| `useClient()` | That client, in a component below the layout. |

## torioki/vue

Experimental: see [Versions](versions.md#experimental-entries).

| Export | What it is |
|---|---|
| `query(api, source, options?)` | A reactive query. The source is a function that reads refs. See [Vue](vue.md). |
| `action(api, write)` | The state of a write: `run`, `pending` and `error`. See [Vue](vue.md#the-state-of-a-write). |
| `createTorioki({ client, server?, onServer? })` | The plugin: on a server, a client of its own for the app. `onServer` says where it runs, for a server that defines `window` and `document`. See [Vue](vue.md#on-a-server). |
| `useClient()`, `useClient(api)` | The client of the plugin, or the one that the plugin gives for `api`, in a `setup`. |

The types `Torioki` and `ToriokiOptions` are exported too, with the types of a query.

## torioki/nuxt

Experimental: see [Versions](versions.md#experimental-entries).

| Export | What it is |
|---|---|
| default | The module, for `modules` of `nuxt.config`. Its option `client` names the file of the app's client, `~/torioki`. See [Nuxt](nuxt.md). |

`torioki/nuxt/runtime` has `toriokiPlugin(given)`, the plugin that the module adds, and the type `ToriokiApp` of the app's file. The type `ModuleOptions` is exported too.

## torioki/angular

Experimental: see [Versions](versions.md#experimental-entries).

| Export | What it is |
|---|---|
| `query(api, source, options?)` | A query on signals, which lives as long as what made it. Made in an injection context, or with the option `injector`. |
| `action(api, write, options?)` | The state of a write: `run`, `pending` and `error`. |
| `provideTorioki({ client, server? })` | The providers that give the app its client, and on a server one for each request. |
| `injectClient(api?)` | The client of the providers, in an injection context. |

The types are `ToriokiOptions`, `ToriokiServerOptions`, `InjectorOption`, `CreateQuery`, `CreateAction` and those of a query. See [Angular](angular.md).

## torioki/browser

| Export | What it is |
|---|---|
| `indexedDBStore({ name, max })` | A [store](stores.md) in IndexedDB, which survives a reload. It has `clear()`. |
| `syncTabs(api, { channel })` | Brings the drops of one tab to the others. Gives the function that stops it. |
| `followChanges(api, url, { drops, change, request })` | Drops what an event stream says has changed, and opens it again when it is lost. See [Streams](streams.md#follow-changes). |

See [In the browser](browser.md). The types are `IndexedDBStoreOptions`, `BrowserStore`, `SyncTabsOptions` and `FollowOptions`.

## torioki/openapi

| Export | What it is |
|---|---|
| `groupPaths(document, { prefix })` | The paths of an OpenAPI document as one object, a level for each segment. See [OpenAPI](openapi.md#the-paths-in-one-place). |
| `pathsSource(document, { name, prefix })` | The TypeScript file of that object, as the `torioki paths` command writes it. |
| `pathsIn(source)` | The paths that a file written by `pathsSource` has. |

## torioki/reactive

| Export | What it is |
|---|---|
| `createQuery(createSubscriber, page?)` | Makes `query` for a framework. See [Another framework](reactive.md). `page`, of the type `PageOf`, is for an entry that renders on a server with the client that fetched: it says that a query shows only what is handed over. |
| `createAction(createSubscriber)` | Makes `action` for a framework. |
| `createHookQuery(api, source, options?)` | A query for a framework that runs a component again as a whole: `subscribe`, `snapshot` and `go`. See [Another framework](reactive.md#a-framework-with-hooks). |
| `createHookAction(api, write)` | The state of a write, followed the same way. |

The types `CreateSubscriber`, `CreateQuery`, `Query`, `QueryOptions`, `SelectOptions`, `NewValue`, `QuerySource`, `TypedSource`, `QueryCall`, `Action`, `CreateAction`, `HookQuery`, `HookAction` and `Snapshot` are exported too.
