# API

## getby.js

| Export | What it is |
|---|---|
| `createClient(options?)` | Makes a [client](#the-client). |
| `createClient<paths>(options?)` | Makes a client that [knows its API](openapi.md), from the `paths` of an OpenAPI document. |
| `GetbyError` | What a call throws. See [Errors](errors.md). |
| `readEvents(from)` | The events of an event stream, as they come. See [Streams](streams.md). |
| `readLines(from, parse?)` | The lines of a stream of JSON, each parsed. |
| `memoryStore({ max })` | The store in memory. See [Stores](stores.md). |
| `cacheInfo(response)` | `cached`, `stale` and `storedAt` of a `Response` that `api.fetch` gave. |

The types `Client`, `ClientOptions`, `CacheOptions`, `RawResponse`, `ReadyCall`, `ReadyOptions`, `Kept`, `Known`, `Dehydrated`, `Store`, `Invalidation`, `ClientEvent` and `ServerEvent` are exported too. The others are:

- of the hooks: `RequestHook`, `ResponseHook`, `ErrorHook` and `UnauthorizedHook`;
- of the options: `FetchInput`, `FetchOptions`, `HeadersSource`, `Query`, `Params`, `Fetch`, `Retry`, `RetryOptions`, `CacheSetting`, `ParseOptions` and `ResponseType`;
- of what is kept: `Entry`, `CacheInfo`, `Place` (of `api.keyOf`), `Whereabouts` (of `api.where`), `StoreFill` (of a store's `claim`) and `Listener` (of `api.subscribe`);
- of an error: `ErrorKind`;
- of a client that knows its API: `TypedClient`, `DataOf`, `BodyOf`, `QueryOf`, `ParamsOf`, `PathsOf` and `Method`.

## The client

| | |
|---|---|
| `api(url, options?)` | The parsed body. |
| `api.get`, `api.head`, `api.delete` | `(url, options?)` |
| `api.post`, `api.put`, `api.patch` | `(url, body?, options?)` |
| `api.raw(url, options?)` | `{ data, status, statusText, headers, url, ok, cached, stale, response }` |
| `api.send(call, options?)` | The parsed body of a call that another typed client made, such as `request()` of [Hino's](hino.md#typed-calls-in-a-query), typed by it. The options are over those of the call, with the headers and the query joined. |
| `api.fetch(input, init?)` | A `Response`, as `fetch` gives. |
| `api.invalidate(target?, { writeId }?)` | Drops a path and everything below it, `{ under }`, `{ exact }`, `{ tags }`, a list of them, or everything. `{ under: '/todos' }` is the same as `'/todos'`. With the `writeId` of an event, less what [that write of the client](streams.md#a-write-of-your-own) dropped itself. |
| `api.cancelWaiting()` | Ends each call that is not sent yet because it waits for the network or for its turn. It rejects with an `AbortError`. |
| `api.peek(url, options?)` | `{ data, stale, storedAt }` or `undefined`. Never a request. The `onRequest` hooks run. |
| `api.set(url, value, options?)` | Writes an answer, as a call is to give it: no `onResponse` hook runs on it. `false` when the call is not one that is cached. |
| `api.subscribe(listener)` | Hears of `set` and `invalidate`. Gives the function that stops it. |
| `api.dehydrate()` | The answers the client knows, as plain data. See [Server rendering](server-rendering.md). |
| `api.hydrate(data)` | Takes what `dehydrate()` gave on the server. |
| `api.cache.enabled` | Turns the cache off and on while the app runs. |
| `api.create(options?)` | A client with other defaults, and the same store and events. |

`url` is a string, a `URL` or a `Request`. `api.peek`, `api.set`, `api.known` and `api.forget` also take a call as `api.send` does, in place of the URL.

`api.keyOf`, `api.where`, `api.drops`, `api.read`, `api.known`, `api.forget` and `api.onHydrate` are for code that builds a reactive layer on the client. You do not need them otherwise.

`api.known(url, options?)` gives what the client knows of a call at once, without a read of the store, and nothing once the answer is older than the call keeps one (its `gcTime`): `{ data, key, tags, scope, hydrated, fresh, freshUntil, storedAt }` or `undefined`. `api.forget(url, options?)` makes it forget that. `api.onHydrate(listener)` runs the listener after each `hydrate()` that brought something.

## Options

Of a client and of a call.

| Option | Default | What it does |
|---|---|---|
| `baseURL` | none | Relative URLs are joined to it. In a browser, the page's origin otherwise. |
| `headers` | none | An object, a `Headers`, pairs, or a function that gives one. |
| `query` | none | Added to the URL. |
| `writeQuery` | `a=1&a=2` | Writes the `query` of a call as text, for an API that reads it in another way. See [the URL](calls.md#the-url). |
| `params` | none | The values of `{id}` and the like in the URL. See [path parameters](calls.md#path-parameters). |
| `body` | none | A plain object or an array is sent as JSON. |
| `fetch` | the global one | The function that makes the request. |
| `timeout` | none | Milliseconds for one attempt: above 0, and at most 2 147 483 647. |
| `retry` | `0` | A number, or `{ attempts, delay, statuses, methods, maxRetryAfter, idempotencyKey, onRetry }`. See [retries](errors.md#retries). |
| `onUnauthorized` | none | Runs on a `401`, once for all who wait; the call is then sent once more. |
| `ignoreResponseError` | `false` | A bad status is given as any answer, not thrown. |
| `mapError` | none | Makes the `GetbyError` of a failed call into [an error of your own](errors.md#an-error-of-your-own), for calls and queries. |
| `dispatcher` | none | Node's; with any other field that is not of `RequestInit`, given to `fetch`. |
| `responseType` | by content type | `'json'`, `'text'`, `'blob'`, `'arrayBuffer'` or `'stream'`. |
| `parseJson` | `JSON.parse` | How JSON text is read. |
| `cache` | on | `false`, `true`, [cache options](cache.md#the-options), or one of `fetch`'s own strings. |
| `invalidates` | `'auto'`; `false` for a `POST` that asks for the cache | What a write drops: `'auto'`, `false`, or a list. |
| `offline` | `'fail'` | `'wait'`: a call made while the browser is offline is sent when it is online. See [offline](errors.md#calls-that-wait-while-offline). |
| `order` | | For a call only: the name of a line whose calls are sent one after another. See [order](errors.md#calls-one-after-another). |
| `writeId` | `false` | `true` gives each write to the client's own origin an id in the header `x-getby-write`, and a string names another header. See [a write of your own](streams.md#a-write-of-your-own). |
| `onRequest`, `onResponse`, `onError` | none | [Hooks](hooks.md): a function or a list. |

Every other option goes to `fetch`.

## getby.js/svelte

| Export | What it is |
|---|---|
| `query(api, source, options?)` | A reactive query. See [Svelte](svelte.md). |
| `action(api, write)` | The state of a write: `run`, `pending`, `error` and `reset`. See [Svelte](svelte.md#the-state-of-a-write). |
| `stream(api, open, options?)` | An answer that comes in parts: `current`, `pending`, `error`, `run`, `stop` and `reset`. `options` are `initial` and `reduce`. `run()` gives a `StreamResult`: `{ end: 'done' \| 'stopped', value }` or `{ end: 'failed', value, error }`. See [Svelte](svelte.md#an-answer-that-comes-in-parts). |

## getby.js/re-runes/react, /vue and /angular

| Export | What it is |
|---|---|
| `query(api, source, options?)` | The query of `getby.js/svelte` for the rune files of that framework. See [re-runes](re-runes.md). |
| `action(api, write)` | The state of a write: `run`, `pending`, `error` and `reset`. |
| `stream(api, open, options?)` | An answer that comes in parts. See [re-runes](re-runes.md#an-answer-that-comes-in-parts). |
| `bind(api)` | `query`, `action` and `stream` of one client, called without it: `export const { query, action, stream, resource } = bind(api)`. Its second argument has [the options of its `resource` and `pages`](re-runes.md#forgetting-what-was-dropped). See [re-runes](re-runes.md#query-action-and-stream). |
| `resource(source, options?)` of `bind(api)` | The `resource` of re-runes with no fetcher: the source gives the call, and a write through the client is shown. See [re-runes](re-runes.md#resource-bound-to-the-client). |

The types `Bind`, `Bound`, `BoundQuery`, `BoundAction`, `BoundStream` and `ResourceCall` are exported too, with the types of a query and of a stream.

## getby.js/re-runes

The same exports, for a rune file that is written once for React, Vue and Angular. They are types, and functions that throw: the plugin of `@re-runes/*` 0.19 or later reads the name as the entry of its framework. See [One rune file for three frameworks](re-runes.md#one-rune-file-for-three-frameworks).

## getby.js/react

| Export | What it is |
|---|---|
| `useQuery(api, source, options?)` | A query in a component. The source is a value. See [React](react.md). |
| `useAction(api, write)` | The state of a write: `run`, `pending`, `error` and `reset`. See [React](react.md#the-state-of-a-write). |
| `useStream(api, open, options?)` | An answer that comes in parts: `current`, `pending`, `error`, `run`, `stop` and `reset`. See [React](react.md#an-answer-that-comes-in-parts). |
| `<GetbyProvider client baseURL?>` | Gives the components below it their client: `client` in a browser, one of the render's own on a server. See [React](react.md#on-a-server). |
| `useClient()`, `useClient(api)` | The client of the nearest provider, or the one that a provider gives for `api`. |
| `<Hydrate data client?>` | Gives that client what `api.dehydrate()` gave on the server, before the components below it are rendered. |

The types `UseQuery`, `UseStream`, `GetbyProviderProps` and `HydrateProps` are exported too, with the types of a query and of a stream.

## getby.js/next

| Export | What it is |
|---|---|
| `requestClient(options)` | Gives a function that gives the client of the present request, for Server Components: one for each request, with the visitor's cookies for `origin`. The options are those of `createClient`, and `origin`. See [Next.js](next.md). |

The type `RequestClientOptions` is exported too. Its `actionDrops: true` tells the browser what a [Server Action](next.md#server-actions) dropped.

## getby.js/next/client

| Export | What it is |
|---|---|
| `useActionDrops(api, pending)` | Drops in the browser what a server action has dropped, when `pending` of `useActionState` ends. See [Next.js](next.md#server-actions). |
| `takeActionDrops(api)` | The same for an action that is called by hand, when it has ended. |

## getby.js/sveltekit

| Export | What it is |
|---|---|
| `eventClient(event, options?)` | The client of one request, for `load`. See [SvelteKit](sveltekit.md). |
| `pageClient(api, url)` | The client of a page, in the root layout: `api` in the browser, one of the render's own on the server. |
| `useClient()` | That client, in a component below the layout. |

The type `LoadEvent` is exported too: what `eventClient` needs of the event.

## getby.js/vue

| Export | What it is |
|---|---|
| `query(api, source, options?)` | A reactive query. The source is a function that reads refs. See [Vue](vue.md). |
| `action(api, write)` | The state of a write: `run`, `pending`, `error` and `reset`. See [Vue](vue.md#the-state-of-a-write). |
| `stream(api, open, options?)` | An answer that comes in parts: `current`, `pending`, `error`, `run`, `stop` and `reset`. See [Vue](vue.md#an-answer-that-comes-in-parts). |
| `createGetby({ client, server?, onServer? })` | The plugin: on a server, a client of its own for the app. `onServer` says where it runs, for a server that defines `window` and `document`. See [Vue](vue.md#on-a-server). |
| `useClient()`, `useClient(api)` | The client of the plugin, or the one that the plugin gives for `api`, in a `setup`. |

The types `Getby` and `GetbyOptions` are exported too, with the types of a query and of a stream.

## getby.js/nuxt

| Export | What it is |
|---|---|
| default | The module, for `modules` of `nuxt.config`. See [Nuxt](nuxt.md). |

Its options, under `getby` in `nuxt.config`:

| Option | Default | What it does |
|---|---|---|
| `client` | `~/getby` | The file of the app whose default export is the client. |
| `status` | `false` | The page has the [status of a query that was refused](nuxt.md#what-happens-on-a-server). |
| `cookies` | `true` | A cookie that the API sets for the visitor while a page is rendered is on the answer of the page. |

The type `ModuleOptions` is exported too.

`getby.js/nuxt/runtime` has `getbyPlugin(given, { status, cookies })`, the plugin that the module adds. `given` is what the app's file exports, of the type `GetbyApp`, and the options are of the type `PluginOptions`.

## getby.js/angular

| Export | What it is |
|---|---|
| `query(api, source, options?)` | A query on signals, which lives as long as what made it. Made in an injection context, or with the option `injector`. |
| `action(api, write, options?)` | The state of a write: `run`, `pending`, `error` and `reset`. |
| `stream(api, open, options?)` | An answer that comes in parts. `options` are `initial`, `reduce` and `injector`. See [Angular](angular.md#an-answer-that-comes-in-parts). |
| `provideGetby({ client, server?, status?, cookies? })` | The providers that give the app its client, and on a server one for each request. `status: true` gives the page the status of a query that was refused, and `cookies: false` keeps a cookie that the API sets while a page is rendered off the answer of the page. See [Angular](angular.md#on-a-server). |
| `injectClient(api?)` | The client of the providers, in an injection context. |

The types are `GetbyOptions`, `GetbyServerOptions`, `InjectorOption`, `CreateQuery`, `CreateAction`, `CreateStream` and those of a query and of a stream. See [Angular](angular.md).

## getby.js/browser

| Export | What it is |
|---|---|
| `indexedDBStore({ name, max })` | A [store](stores.md) in IndexedDB, which survives a reload. It has `clear()`. |
| `syncTabs(api, { channel })` | Brings the drops of one tab to the others. Gives the function that stops it. |
| `followChanges(api, url, { drops, change, writeId, request, linger, dropAtEnd })` | Drops what an event stream says has changed, and opens it again when it is lost. Calls for one stream [share it](streams.md#several-pages-on-one-feed). `writeId` reads the id of a write from an event, so that [a write of the page](streams.md#a-write-of-your-own) loads once. See [Streams](streams.md#follow-changes). |

See [In the browser](browser.md). The types are `IndexedDBStoreOptions`, `BrowserStore`, `SyncTabsOptions` and `FollowOptions`.

## getby.js/openapi

| Export | What it is |
|---|---|
| `groupPaths(document, { prefix })` | The paths of an OpenAPI document as one object, a level for each segment. See [OpenAPI](openapi.md#the-paths-in-one-place). |
| `pathsSource(document, { name, prefix })` | The TypeScript file of that object, as the `getby paths` command writes it. |
| `pathsIn(source)` | The paths that a file written by `pathsSource` has. |

The types are `OpenApiDocument`, `PathGroup`, `GroupOptions` and `SourceOptions`.

## getby.js/reactive

| Export | What it is |
|---|---|
| `createQuery(createSubscriber, page?)` | Makes `query` for a framework. See [Another framework](reactive.md). `page`, of the type `PageOf`, is for an entry that renders on a server with the client that fetched: it says that a query shows only what is handed over. |
| `createAction(createSubscriber)` | Makes `action` for a framework. |
| `createStream(createSubscriber)` | Makes `stream` for a framework: an answer that comes in parts. See [Calling a model](ai.md#a-stream-in-a-component). |
| `createBind(query, action, stream, resource)` | Makes [`bind`](re-runes.md#query-action-and-stream) for an entry, of its `query`, `action` and `stream`, and of a function that makes the `resource` of a client. |
| `createHookQuery(api, source, options?)` | A query for a framework that runs a component again as a whole: `subscribe`, `snapshot` and `go`. See [Another framework](reactive.md#a-framework-with-hooks). |
| `createHookAction(api, write)` | The state of a write, followed the same way. |
| `createHookStream(api, open, options?)` | A stream, followed the same way: `subscribe`, `snapshot()`, `run`, `stop` and `reset`. |

The types `CreateSubscriber`, `CreateQuery`, `Query`, `QueryOptions`, `SelectOptions`, `NewValue`, `QuerySource`, `TypedSource`, `QueryCall`, `Action`, `CreateAction`, `HookQuery`, `HookAction`, `Snapshot`, `Stream`, `StreamOptions`, `StreamResult`, `OpenStream`, `CreateStream`, `HookStream`, `CreateHookStream`, `StreamSnapshot`, `Bind`, `Bound`, `BoundQuery`, `BoundAction`, `BoundStream` and `ResourceCall` are exported too.
