# Changelog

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
