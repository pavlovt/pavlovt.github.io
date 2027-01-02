# Limits

getby is new, and has had little use outside its own tests. Read this list before you rely on it.

## What to watch for

- Outside a browser, a relative URL needs a `baseURL`.
- An answer written with `api.set` or with `set` of a query is given as it was written: no `onResponse` hook runs on it. With a hook that unwraps the body, write the value as a call gives it, unwrapped.
- An `onRequest` hook also runs when nothing is sent: for `api.peek`, `api.set`, `api.keyOf` and `api.where`, which need the request to know where the call is kept. A load of a query runs it up to three times. Do not count requests in it.
- A source of a query that differs on every run by time or chance, such as `query: { t: Date.now() }`, asks up to 100 times and then stops, with an error that says so. A source that changes 100 times in a row at the user's hand, with no answer read in between, shows that error too: the query asks again when the source has stayed the same for a second.
- On Cloudflare Workers a client shared between requests keeps its cache, and calls that run together share one request. That request belongs to the visitor who started it: if Workers ends that visitor's request first, the others may fail. Make the client in the request where that matters.
- In Svelte, a function of `refetchInterval` runs after an answer or a failure of its own query, and not yet when other state that it reads changes. Where the interval depends on another query, call `refetch()` when that one changes. In React it also runs at each render.
- A test that runs in Node is outside a browser, so a client that an app makes for the browser counts there as [a server's](server.md#in-a-test): a call with a `fetch` of its own, or with a credential, is not cached.
- An answer is shared between the call that got it, the queries that show it and what the client remembers. Do not change it.
- A query shows a kept answer before it has asked, and keeps its data when a request fails. Beside a button that acts on what is shown, use `cache: false` and wait for `loading`, `error` and `stale`: see [Data that someone acts on](svelte.md#data-that-someone-acts-on).
- A query that is read keeps what it shows, however old: the `gcTime` ends what is kept and remembered, not what is on a page that is open.
- The body is read as its content type says, not as the call expects. The HTML of a sign-in page that a redirect led to, with the status 200, is given as a string. A client whose answers are all JSON says [`responseType: 'json'`](calls.md#the-answer), and it is a failure.
- In React, a component that makes a new `AbortSignal`, `Blob` or instance of a class for the source of `useQuery` at each render turns the query off, with an error. Make it once.
- An answer of a server is found in the browser only when the call is written there as it was on the server: the same method, URL, query and body. An answer of a call with headers other than `accept`, a `cache.scope` or a `cache.key` of its own is [not handed over](server-rendering.md#what-is-handed-over-and-what-is-not). Of a failure only [a status that stays](server-rendering.md#a-failure-is-handed-over-as-its-status) is, such as a `404`: after a `401`, a `500` or a failure of the network on the server, the browser asks again.
- `hydrate()` tells an old page from a new one by the clocks of the server and the browser. A browser whose clock is far behind can take an answer from before a drop for one from after it, so after a change of visitor load the page anew where you can.
- A failed `change` of a query that another drop of the client crossed may leave the query at `initial` until the server answers.
- Where there is no SHA-256, on a page that is not served securely, a `POST` is cached only in the memory of the page, and only with a body of up to 2,000 characters, which is then [in the key as it is](cache.md#a-post-that-reads). With a store that you gave it is not cached, unless the call has a `key` of its own.
- A cached call reads an answer up to `maxBodySize` characters into memory. A longer one is handed on as it comes and not kept, so two callers that asked at once make two requests.
- Functions in a source of a query, such as `parseJson` or a hook, do not tell two queries apart: two sources that differ only in them are one.
- A `scope` that is a function is asked again at each first read of a query, so that nothing of the visitor before is shown. One that takes the request or gives a promise cannot be asked then: the client remembers nothing for such a call, and a query shows its answer only after it has asked the store.
- For the headers that [the `Vary` of an answer](cache.md#the-vary-of-an-answer) names, one answer is kept, the last one: two values that take turns are a request each time. Name the header in `vary` to keep an answer for each. What the client remembers is not compared, and neither is a header that the browser adds by itself, such as the cookie. What `api.set` writes where no answer is kept is given for every value, since no `Vary` is known yet.

## What is not there

- A server part for `query()` in the rune files of React, Vue and Angular: [`getby.js/re-runes/*`](re-runes.md) is for the browser. Its bound [`resource`](re-runes.md#a-resource-on-a-server) has `load()` and `dehydrate()`, with a client of one visitor. Without re-runes React has [`useQuery()`](react.md), Vue [`query()`](vue.md) and Angular [`query()`](angular.md).
- Suspense and `use()` in React, and answers that are streamed from the server.
- Events between servers. Between tabs there is [`syncTabs`](browser.md#between-tabs).
- Devtools, and infinite queries outside re-runes. With re-runes there is [`pages`](re-runes.md#a-list-that-grows-pages), which has no window of pages and no page before the first.
- A query of several calls, such as a list and one request for each of its items. A query has one source. Make the calls in a function of your own, each with the cache, or give the list and each item a query.
- An entry that hands the server's answers over for Vue outside Nuxt. SvelteKit has [`getby.js/sveltekit`](sveltekit.md), Nuxt has [`getby.js/nuxt`](nuxt.md), Angular has [`provideGetby`](angular.md#on-a-server), React has [`<Hydrate>`](react.md#on-a-server) and Next.js has [`getby.js/next`](next.md), for the App Router; elsewhere [`dehydrate()` and `hydrate()`](server-rendering.md) are carried by hand.
- Checking an answer against a schema.
- Reading `Expires`, `stale-while-revalidate` and the other directives of `Cache-Control`. `max-age` is read [when asked for](cache.md#let-the-server-say-for-how-long).
- Caching of binary answers.
