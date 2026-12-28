# Limits

torioki is new, and has had little use outside its own tests. Read this list before you rely on it.

## What to watch for

- Outside a browser, a relative URL needs a `baseURL`.
- With an `onResponse` hook that unwraps the body, `api.set` and `set` of a query take the body as the server sends it, before the hook.
- An `onRequest` hook that changes the URL or a header named in `vary` makes `peek` and `set` look in another place, because they do not run it.
- A source of a query that differs on every run by time or chance, such as `query: { t: Date.now() }`, asks without end.
- On Cloudflare Workers a client shared between requests keeps its cache, and calls that run together share one request. That request belongs to the visitor who started it: if Workers ends that visitor's request first, the others may fail. Make the client in the request where that matters.
- An answer is shared between the call that got it, the queries that show it and what the client remembers. Do not change it.
- In React, a component that makes a new `AbortSignal`, `Blob` or instance of a class for the source of `useQuery` at each render turns the query off, with an error. Make it once.
- An answer of a server is found in the browser only when the call is written there as it was on the server: the same URL, query, body and headers.
- Where there is no SHA-256, on a page that is not served securely, a `POST` is not cached.
- A text answer of a cached call is read whole before its size is known, so `maxBodySize` does not limit the memory that it takes. For a large download use `cache: false`.
- Functions in a source of a query, such as `parseJson` or a hook, do not tell two queries apart: two sources that differ only in them are one.

## What is not there

- `query()` for Vue and Angular. With re-runes, use [`resource`](re-runes.md). React has [`useQuery()`](react.md).
- Suspense and `use()` in React, and answers that are streamed from the server.
- Stores for the browser that survive a reload.
- Events between tabs or servers.
- Infinite queries and devtools.
- An entry for Nuxt. SvelteKit has [`torioki/sveltekit`](sveltekit.md), React has [`<Hydrate>`](react.md#on-a-server) and Next.js has [`torioki/next`](next.md), for the App Router; elsewhere [`dehydrate()` and `hydrate()`](server-rendering.md) are carried by hand.
- Checking an answer against a schema.
- Reading `Cache-Control: max-age`. How long an answer is fresh is `staleTime`.
- Caching of binary answers.
