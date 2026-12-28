# Changelog

## 0.11.0 (2026-12-28)

- `torioki/react`: `useQuery(api, source, options)` and `useAction(api, write)`, with everything that `query()` and `action()` have. The source is a value given at each render, and equal values are one source. A render changes nothing, so `StrictMode` and a render that React throws away start and stop no request. React 18 or later is an optional peer dependency.
- `<ToriokiProvider client={api}>` gives each render on a server a client of its own, so the client of a module never renders a page there; `useClient()` gives it, and `<Hydrate data={api.dehydrate()}>` gives it the answers of the server, there and in the browser.
- `torioki/reactive` has `createHookQuery` and `createHookAction`, for a framework that runs a component again as a whole.
- Docs: [React](https://pavlovt.github.io/projects/torioki/docs/react/). The example is `examples/react`.

## 0.10.0 (2026-12-28)

- A query has `refetchInterval` (a number, or a function of the data) and `select`.
- `set` also takes a function of the old value.
- `change(value, write)` shows a value at once and puts the old one back when the write fails.
- `stale` and `storedAt`.
- `action(api, write)` gives `run`, `pending` and `error`; `createAction` in `torioki/reactive`.
- `api.known()` and `api.dehydrate()` carry when an answer was stored.

## 0.9.0 (2026-12-28)

- `torioki/sveltekit`: `eventClient(event)` for `load`, `pageClient(api, url)` and `useClient()` for the page. The HTML of the server has the data, and the browser asks for nothing while it takes the page over.

## 0.8.0 (2026-12-28)

- `createClient<paths>()` makes a client that knows its API, from the `paths` that openapi-typescript writes from an OpenAPI document, such as the one Hino serves. A call takes a path of the document, and its `params`, `query` and body, and what it gives, have the types of the document: a call that no longer fits the server does not compile. The front end and the server need not be in one repository.
- `params` fills the `{name}` of a URL, with any client: `api.get('/todos/{id}', { params: { id: 7 } })`. A URL with a `{name}` in its path and no value for it now throws before it is sent.
- With such a client, `query()` reads the type of its answer from the path that its source gives.
- The `torioki paths` command writes the paths of an OpenAPI document as one object, a level for each segment, to keep in a configuration: `api.get(apiPaths.todos.$id.$, { params: { id: 7 } })`. With `--check` it writes nothing and fails when the file is behind the document. `torioki/openapi` exports `groupPaths` and `pathsSource`.
- `DataOf`, `BodyOf`, `QueryOf`, `ParamsOf` and `PathsOf` name the parts of a path of the document.
- Docs: [OpenAPI](https://pavlovt.github.io/projects/torioki/docs/openapi/) is about the client that knows its API, the paths, and how to keep both files up to date; [path parameters](https://pavlovt.github.io/projects/torioki/docs/calls/#path-parameters) are on the page of the calls.

## 0.7.0 (2026-12-28)

- A query takes the `request()` of Hino's typed client (hinojs 0.62.0) as its source, and is typed by it.

## 0.6.0 (2026-12-28)

- The client remembers the answers it has parsed: a query that is made later, in another component or page, shows a known answer at its first read.
- `api.dehydrate()` and `api.hydrate(data)` hand the answers of a server to the browser. A hydrated answer is shown at the first read, and the page asks for nothing while it hydrates.
- `load()` of a query fetches now and gives the data, also on a server. A read on a server never starts a request.
- `current` stays the same object when a refetch brings the same data.
- `torioki/reactive` exports `createQuery`, for a framework that has no entry.
- A client whose cache is shared between visitors remembers nothing, and `dehydrate()` and `hydrate()` throw on it: the client that renders a page on a server is made for the request, with `cache: { shared: false }`.
- Docs: [Server rendering](https://pavlovt.github.io/projects/torioki/docs/server-rendering/) and [Another framework](https://pavlovt.github.io/projects/torioki/docs/reactive/).

## 0.5.1 (2026-12-28)

The code is that of 0.5.0.

- Docs: [OpenAPI](https://pavlovt.github.io/projects/torioki/docs/openapi/), a typed client made from an OpenAPI document over `api.fetch`, with an example of openapi-fetch.

## 0.5.0 (2026-12-28)

- **Changed:** on a server, a request with `x-api-key`, `api-key` or `x-goog-api-key` is no longer cached without a `scope` or a `key`, as with `authorization`. Give it one.
- Docs: calling a language model, with examples of the SDKs, rate limits and the tools of an agent.

## 0.4.0 (2026-12-28)

- `onUnauthorized`: signs in again on a `401`, once for all the calls that wait, and sends each once more.

## 0.3.0 (2026-12-28)

- `ignoreResponseError`: a bad status is given, not thrown, as in ofetch.
- The type of the data follows `responseType`.
- Retries wait as long as `retry-after-ms` or `Retry-After` says, up to `maxRetryAfter`.
- Fields that are not of `RequestInit`, such as Node's `dispatcher`, reach `fetch`.
- A plain object with a `File` or a `Blob` in it is sent as `multipart/form-data`.
- `retry: { idempotencyKey: true }` adds an `Idempotency-Key` and lets a `POST` be sent again.

## 0.2.2 (2026-12-28)

- The documentation is in the package, with `llms.txt` and `llms-full.txt` for coding assistants.
- [Examples](https://github.com/pavlovt/torioki/tree/main/examples): scripts, Hino, Cloudflare Workers and a SvelteKit app.

## 0.2.1 (2026-12-28)

The code is that of 0.2.0.

- [Documentation](https://pavlovt.github.io/projects/torioki/docs/): guides, a reference and the limits. The README
  and the page on npm link to it.
- Releases are published to npm from GitHub, with provenance.

## 0.2.0 (2026-12-28)

The project is now called torioki. It was zapas.

- **Breaking:** the package is `torioki`, with `torioki/svelte`, and `ZapasError` is `ToriokiError`.
- **Breaking:** keys in a store start with `torioki` too, so answers that 0.1.0 kept in a shared store are not found.
- Nothing else changed.

## 0.1.0 (2026-12-28)

The first version.

- `createClient`: parsed answers, `ZapasError`, shortcuts, `raw`, hooks, a time limit and retries.
- A cache inside it: `staleTime`, `gcTime`, stale while revalidate, stale if error, `ETag` revalidation,
  shared requests, tags, scopes, and a drop of what a write made old.
- On a server, a request with credentials is not cached without a `scope`.
- `api.fetch`, a caching `fetch` for libraries that take one, such as Hino's typed client.
- `memoryStore`, and the stores of `hinojs/cache` as they are.
- `query()` for Svelte 5, from `zapas/svelte`.
