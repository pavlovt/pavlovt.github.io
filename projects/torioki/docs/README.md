# torioki

An HTTP client built on `fetch`, for the browser and the server, with a cache inside it. "Torioki" (取り置き) is Japanese for something taken off the shelf and held for you.

You ask for a URL and get the parsed data. The client knows from the method and the URL what an answer is, so the cache needs no keys, and a write drops the answers it made old.

New here? Read [Getting started](getting-started.md), then [How the cache works](cache.md). A coding assistant starts at [torioki for agents](for-agents.md). If your code runs on a server, read [Caching on a server](server.md) before you turn a cache on there.

## Start

- [Getting started](getting-started.md): install it, make a client, make the first calls.
- [Calls and options](calls.md): the shortcuts, queries, bodies, headers, and how an answer is parsed.
- [Streams](streams.md): event streams, lines of JSON, and a feed that drops what changed.
- [Errors, time limits and retries](errors.md): what a call throws, and when it tries again.
- [Hooks](hooks.md): code that runs before a request, after an answer and on a failure.
- [Examples](examples.md): apps and scripts to copy from, by what they show.

## The cache

- [How the cache works](cache.md): fresh and stale answers, shared requests, and what is kept.
- [Dropping and writing answers](invalidation.md): what a write drops, `invalidate`, tags, `peek` and `set`.
- [Caching on a server](server.md): how one user's answer is kept from another.
- [Stores](stores.md): memory, Redis, and a store of your own.

## With a framework

- [Svelte](svelte.md): `query()`, which gives `current`, `loading` and `error`.
- [React](react.md): `useQuery()` and `useAction()`, and a provider for a page that a server renders.
- [Next.js](next.md): `torioki/next`, the client of a request for Server Components, with server rendering.
- [SvelteKit](sveltekit.md): `torioki/sveltekit`, the client of a `load` and of a page, with server rendering.
- [Vue](vue.md): `query()` and `action()`, and a plugin for a page that a server renders.
- [Nuxt](nuxt.md): the module `torioki/nuxt`, with server rendering.
- [Angular](angular.md): `query()` and `action()` on signals, with server rendering.
- [In the browser](browser.md): a store that survives a reload, and drops that reach the other tabs.
- [Server rendering](server-rendering.md): `dehydrate()` and `hydrate()`, and what a query does on a server.
- [Hino](hino.md): the cache under Hino's typed client, and Hino's stores.
- [OpenAPI](openapi.md): a client that knows its API from an OpenAPI document, and its paths in one place.
- [re-runes](re-runes.md): `query`, `action` and `stream` for rune files in React, Vue and Angular, and `bind`, which gives them and a `resource` for one client. Also one rune file for all three.
- [Another framework](reactive.md): `createQuery` of `torioki/reactive`.

## With language models

- [Calling a model](ai.md): kept answers, rate limits, the SDKs of the providers and the tools of an agent.

## For coding assistants

- [torioki for agents](for-agents.md): the rules in short, what habit writes and what to write, and lines to paste.

## Reference

- [API](api.md): every export, method and option.
- [Coming from ofetch, axios or TanStack Query](coming-from.md): what is the same and what is not.
- [Limits](limits.md): what it does not do, and what to watch for.
- [Versions](versions.md): what 1.0 promises, and what a store holds after an upgrade.
