# Server rendering

A page that a server renders has its data in the HTML. The browser must then show the same data at its first read, and ask for nothing while it takes the page over. torioki does this in one way for every framework:

1. Make a client for the request.
2. Await the calls that the page needs, before it is rendered.
3. Put `api.dehydrate()` in the page. If you write it into a `<script>` yourself, write `<` as `\u003c`: `JSON.stringify(data).replace(/</g, '\\u003c')`. What the framework carries, such as the data of a `load` in SvelteKit, is escaped already.
4. In the browser, give it to `api.hydrate()` before a query is read.

```ts
import { createClient, type Dehydrated } from 'torioki'

// On the server, once for each request.
export async function answersOf(request: { origin: string; fetch: typeof fetch }): Promise<Dehydrated> {
  const api = createClient({ baseURL: request.origin, fetch: request.fetch, cache: { shared: false } })
  await Promise.all([api('/api/todos'), api('/api/me')])
  return api.dehydrate()
}
```

```ts
// In the browser, with the client that the queries use.
api.hydrate(answers)
```

In SvelteKit, [`torioki/sveltekit`](sveltekit.md) does the first two and keeps the client of the page. In React, [`<ToriokiProvider>` and `<Hydrate>`](react.md#on-a-server) do the last two, and in Next.js [`torioki/next`](next.md) has the client of a request for them. In Vue, [`createTorioki`](vue.md#on-a-server) gives each app a client of its own, and the queries of a `setup` are waited for; the answers are handed over by hand. In Nuxt, [`torioki/nuxt`](nuxt.md) does all of it, and in Angular [`provideTorioki`](angular.md#on-a-server).

**A cookie that the API sets while a page is rendered does not reach the browser.** So do not renew a session there: renew it before the page is rendered, as in a middleware, or give the client of the request `onUnauthorized: false`. With refresh tokens that change at each use, the browser would keep a used one.

## What the client knows

A client remembers the parsed answers of its calls, 500 at most. A query shows such an answer at its first read, with no `initial` in between, also when another query or a plain `api()` call fetched it. `dehydrate()` gives what is remembered as plain data, and `hydrate()` takes it.

- **Only an answer that is cached is remembered.** A call with `cache: false`, a failure, a stream and a file are not, so they are never carried.
- **It follows the cache.** A write, `api.invalidate` and `api.set` reach what is remembered as they reach the store, and an answer is remembered [for as long as the store keeps it](cache.md#fresh-and-stale): its `gcTime`, five minutes by default. One that `hydrate()` brought counts from the hand-over.
- **A call is known by how it is written:** its method, its URL with the query, its body, and any option that may say whose the answer is, such as a header or a `scope`. `'/todos?status=open'` and `{ url: '/todos', query: { status: 'open' } }` are the same call. Write the call on the server as the query has it.
- **A URL of the client's own origin is carried as a path**, so the origin of the server may differ from the one the browser sees.
- **The data is shared, not copied.** Do not change an answer that a call gave you.

## What is handed over, and what is not

`dehydrate()` gives plain data that anyone who gets the page can read: for each answer its `name`, its `url`, its `data` and `at`, the time the server stored it.

- **The name is the call as it is written:** the method, the URL with its query, and the body. So a token in a URL or in a body is in the page, as the answer itself is.
- **No header, `scope` or `key` of a call is in it.** An answer of a call that has headers, a `cache.scope` or a `cache.key` of its own is left out: its name would hold them as they are, a token among them. The browser asks for such an answer itself. One header does not count, `accept`: it names a format, and the typed client of [Hino](hino.md) adds it to every call.
- **The options of the client are never in it.** So say whose the calls are where the client of the request is made, with its `headers`, and not in each call. The headers of a client go with every call it makes, so give such a client the calls of one site only:

```ts
import { createClient } from 'torioki'

export function clientOf(request: Request) {
  // Not `api('/api/me', { headers: { authorization } })`: that answer would not be handed over.
  return createClient({
    baseURL: 'https://example.com',
    headers: { authorization: request.headers.get('authorization') ?? '' },
    cache: { shared: false },
  })
}
```

- **Render the page from what was handed over.** The entries of the frameworks do, so the HTML shows what the browser can show. In SvelteKit, React and Next.js the client that renders is filled with `hydrate()`. In Vue, Nuxt and Angular the client of the request renders, and a query shows there only what `dehydrate()` gives. If you render by hand with the client of the request itself, a query of a call with headers of its own shows its answer in the HTML, and the browser, which did not get it, shows nothing until it has asked.

## What is not in the HTML

A query that a server waited for can end with something that is not handed over:

- a failure, such as a `404`;
- an answer that is not cached: a call with `cache: false`, or an answer with `Cache-Control: no-store`;
- an answer of a call with headers other than `accept`, a `cache.scope` or a `cache.key` of its own.

In Vue, Nuxt and Angular such a query renders on the server as the browser has it before it has asked: `current` is `initial`, `error` is nothing, and `loading` is true. The browser takes the page over as it is, and then asks. Nothing of these is put into the page to make them match: what was kept out of the cache, and a call that says whose it is, stay out of the HTML and out of the hand-over alike.

So on a server, do not read the status of a page from the `error` of a query. Make that call yourself, with the client of the request (`useClient()` in Vue and Nuxt, `injectClient()` in Angular), and set the status from what it gives.

## An answer of the server is fresh for a moment

An answer that `hydrate()` brought counts as fresh for five seconds, whatever the `staleTime`, when the server fetched it in the last minute. A query that reads it in that time shows it, is not `loading`, and makes no request. After that the usual rules hold: a drop fetches it again, and so does `refetch()`.

`hydrate()` does not take every answer, and does not count every one as fresh:

- **An answer that is older than a minute is shown, and asked for again.** That is a page built ahead, or one that a cache kept. The first read shows what the HTML has, with `stale` true, and the query loads.
- **An answer that is older than the one the client has is not taken.** A page that arrives late does not put an old list over a new one.
- **An answer from before the last drop of this client is not taken**, and neither is one without `at` after a drop. It may be from before a write, or, in a page that was fetched ahead, from before another visitor signed in. The query asks.

A query that is on the screen when `hydrate()` brings a newer answer for its source shows that answer.

The times are the server's `at` and the browser's clock. A server whose clock is ahead is reckoned with, by as much as an answer has shown: one that says it was stored after now. A browser whose clock is ahead takes a page that was just rendered for an old one, and asks once more. A browser whose clock is behind by more than its pages have shown can still take an answer from before a drop for one from after it, so after a change of visitor load the page anew where you can, and do not count on `hydrate()` alone to tell the two apart.

## On the server

- **A read never starts a request there.** `current` is what the client of the request knows, or `initial`.
- **In Vue, Nuxt and Angular `loading` is true there** for a query that has a source and no answer to show, also one that the server does not wait for: the browser has to ask for it, and says so at its first read.
- **`load()` of a query fetches there too.** It gives the data and never rejects. Use it where the framework waits for a promise before it renders.
- **A query or an action of a module keeps nothing there.** See [One visitor's data](#one-visitors-data).

```ts
const todos = query<Todo[]>(api, () => '/api/todos')
const list = await todos.load()
```

## One visitor's data

The client that renders a page on a server must be the request's own, made with `cache: { shared: false }`. A client that a module exports is read by the next visitor.

torioki holds to this by itself: a client whose cache is [shared between visitors](server.md) remembers nothing. Outside a browser that is every client without `shared: false`. On such a client a query shows no answer before it has loaded it, `known()` gives nothing, and `dehydrate()` and `hydrate()` throw.

A client made with `api.create()` has a memory of its own.

### A query of a module

A query that a module makes with the client of the module lives as long as the server does, and so does an action. On a server nothing follows them, so nothing says whose a read is: the next one may be another visitor's. While nobody follows it, a query of a client that is shared between visitors therefore keeps nothing:

- **`load()` gives the answer to the one who asked**, or `initial` for a failure. Visitors who call it at the same time each get an answer of their own. The cache of the client still answers where its own rule lets all visitors have an answer.
- **`current`, `error`, `stale` and `storedAt` stay as they were** after `load()`, `refetch()`, `set()` and `change()`. `set()` and `change()` still write the cache.
- **An action keeps no `error`, and is not `pending`.** `run()` still gives `undefined` for a failure, so on a server make a write whose failure matters with the client itself, and catch it.

```ts
const todos = query<Todo[]>(api, () => '/api/todos')
// On a server, with the client of a module: use what `load()` gives, not `todos.current`.
const list = (await todos.load()) ?? []
```

A query that is followed, as in a browser or in a test that reads it in an effect, is one sitting, and keeps what it shows as before. So does a query of a client made with `cache: { shared: false }`, which is one visitor's by what you said: a script or a test in Node that reads `current` after `load()` makes its client that way.

### A server that looks like a browser

Whether a client is in a browser is decided by whether there is a `window` and a `document`. A server that defines both, as some do with jsdom or domino, is taken for a browser: a client that a module exports there would remember one visitor's answers for the next.

- **Angular and Nuxt are not misled.** `torioki/angular` goes by the platform that Angular names, and `torioki/nuxt` by what Nuxt says of the build.
- **In Vue, say it:** `createTorioki({ client: api, onServer: true })`, or `onServer: import.meta.env.SSR` in Vite. A render to a string that was taken for a browser is refused with an error that says so.
- **On such a server Vue and Angular fetch only with a client that they made for the request.** A query with another client renders `initial`.
- **The core, and the entries for SvelteKit, React and Next.js, go by the two globals.** There is nothing else that tells such a server from a test that runs in jsdom. So on such a server make the client of the module with `cache: { shared: true }`: it then remembers nothing, and `hydrate()` and `<Hydrate>` throw, where they would have shared it.
