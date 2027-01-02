# Changelog

## 0.34.0

- **Changed:** what `api.set` writes over a kept answer is given only to a request with the same values of the headers that the `Vary` of that answer named, as the answer itself was. It was given for every value, so a value written for one visitor could reach another.
- **Changed:** a drop that the store fails sends its `invalidate` event all the same. The client forgets what it remembers and the queries ask again. `api.invalidate` still rejects.
- **Fixed:** `cache: { mode: undefined }` of a call or of `create()` leaves the mode of the client. It turned `no-store` off.

## 0.33.0

- **Added:** `update` of a write: `api.post('/todos', todo, { update: (made) => list.update((all) => [...all, made]) })`. It runs with the parsed answer before the write drops what it made old, and what it writes by hand, with `api.set` or a bound resource, is not dropped and not asked for again. See [writing the answer of a write](invalidation.md#writing-the-answer-of-a-write).
- **Added:** `writeQuery` of a client or a call writes the `query` as the API reads it, such as `role=admin,editor`. See [the URL](calls.md#the-url).
- **Added:** `reset()` of an action puts its `error` away.
- **Added:** `offline: 'wait'` for a call or a client: a call that is made while the browser is offline waits until it is online. The body is the one that was given, and the headers of a write are made when it is sent. `api.cancelWaiting()` ends what waits, such as when the visitor signs out. See [offline](errors.md#calls-that-wait-while-offline).
- **Added:** `order` for a call: calls with the same one are sent one after another. See [order](errors.md#calls-one-after-another).
- **Added:** `finish: true` of a query, and of `bind(api, { resource: { finish: true } })`: a request ends and its answer is kept when its last reader has left, and a query's answer is kept for its `gcTime` from then. See [an answer that outlives its reader](cache.md#an-answer-that-outlives-its-reader).
- **Added:** a fetcher for the `resource` of `bind(api)`, for a read that is made of several calls: `resource(() => id, async (id, { api }) => …, { tags: ['board'] })`. A drop of what the calls inside have read, or of one of its `tags`, has it run again. See [a read that is made of several calls](re-runes.md#a-read-that-is-made-of-several-calls).
- **Added:** `refetchInterval` of a bound `resource`, which re-runes has from 0.22, asks the server also while the answer is fresh in getby's cache.
- **Added:** `clear()` of a query, as a `resource` of re-runes has it: it shows `initial` at once, with no `error`, and asks again while it is read. A drop alone goes on showing the data until the new answer comes, and for good when that is refused.
- **Added:** `testAsBrowser()` of `@re-runes/core/testing` (0.22.0) is heard by getby too: a test in plain Node has clients that are one visitor's, without a `window` and a `document`. Not in production. See [in a test](server.md#in-a-test).
- **Changed:** a `DELETE` forgets its own path and no longer has it asked for again by who shows it, which gave a `404`. The lists above are asked for as before. For an address that goes on existing, such as `/cart`, name it: `api.delete('/cart', { invalidates: ['/cart'] })`.
- **Changed:** with `responseType: 'json'`, of the client or of the call, an empty 200 to a `GET` is a failure of the kind `parse`. It was `undefined`, so an answer that was cut off looked like one. A write, a 204, a 205 and a `HEAD` give `undefined` as before, and so does every call without the option.
- **Changed:** with `keepPrevious`, when the next address fails, the answer of the address before goes: `current` is `initial` beside the `error`. It stayed, and looked like an answer of the address that failed.
- **Changed:** an answer that cannot be parsed is not kept: the next call asks again, and not only when its `staleTime` has passed.
- **Changed:** a bound `resource` that has shown several calls asks again, after a drop, only for the one that it shows. The others are asked for when they are read.
- **Changed:** `retry` works for a `POST` whose call asks for the cache (`cache: true`, or cache options), as for a `GET`: it says that it reads. Name `methods` in `retry` to decide it yourself.
- **Fixed:** with a `baseURL` of the call, what another host gave for a path was shown at first for the same path of the client: by `api.known`, in the first render of a query, and after `hydrate()`. Call and client now have keys of their own there.
- **Fixed:** a query whose answer is kept and within its `staleTime` no longer says `loading` for a moment when it is shown again. It says so when it asks.
- **Fixed:** a function as `baseURL` is refused by `requestClient`, `eventClient`, `provideGetby` and `<GetbyProvider>` too, with the message of `createClient`. Its source text became a part of the path.
- **Fixed:** `api.set` for a page of a bound `pages` is no longer lost when the list is loading again and that page has been answered. The list ended with the answer from before the write.
- **Fixed:** a drop right after an `api.set` that is not awaited drops what was written too. It came first, so the written value stayed as fresh and the server was not asked.

## 0.32.0

- **Breaking:** torioki is now called getby, and its package is `getby.js`. The names that it exports, the command, the option of Nuxt and the header of `writeId` changed with it: `ToriokiError` is `GetbyError`, `ToriokiProvider` is `GetbyProvider`, `createTorioki` is `createGetby`, `provideTorioki` is `provideGetby`, `torioki paths` is `getby paths`, `x-torioki-write` is `x-getby-write`. What is stored has the new name too, so caches and cookies start empty. **What to do:** see [Coming from torioki](coming-from.md#from-torioki). The entries below this version have the old name.
- **Changed:** the three entries of re-runes need `@re-runes/react`, `@re-runes/vue` or `@re-runes/angular` 0.20.0 or later, which has `bindPages`. 0.17 to 0.19 no longer do. **What to do:** update the re-runes package with getby.
- `bind(api)` of `getby.js/re-runes/*` gives `pages`: a list that grows page by page with `more()`, `hasMore` and `loadingMore`, where `next` gives the call of the next page. A write that drops one of its pages has the pages that are shown asked for again in order, and an answer that is stored for one page takes its place. See [re-runes](re-runes.md#a-list-that-grows-pages).
- **Fixed:** with `writeId`, an event that comes before the answer of its write no longer makes the client lose what it asked for after the event, where the write drops a wider path than the event names, such as `/projects` against `/projects/7`. The queries showed the new answers, but the store did not keep them, so the next visit asked for them again. `deleteTags` of a `Store` now gets a second argument, `except`: not to remove what has one of these tags too. `memoryStore`, the default, reads it. `indexedDBStore` and a store that does not read it ask once more, as before.
- `run(input, { throw: true })` of an action rejects with what this very run threw. `error` is of the run that was started last, so the failure of an earlier one that ran at the same time could not be learned. Without the option nothing changes.
- **Fixed:** `refetch()` and `invalidate()` of a bound `resource` or `pages` ask the server, also where the `staleTime` of the call holds. They were answered from getby's cache.
- **Fixed:** what `set()` or `update()` wrote into a bound `resource` or `pages` is no longer replaced by an older answer of getby's cache, when its call is read again or by another resource of the client.
- **Fixed:** an answer that `api.set`, a query or another call stored reaches a bound `resource` or `pages` that keeps an answer for that call and shows another.
- **Fixed:** several queries of one address with a `refetchInterval` send one request at each tick, and when the page is shown again. They sent two, one after the other.
- **Changed:** `error.data` is the parsed JSON or the text of a failure, also where the call has `responseType: 'blob'`, `'arrayBuffer'` or `'stream'`, as the docs say. With `ignoreResponseError` the answer is read as the call says, as before.
- **Fixed:** `timeout`, and a query whose call has a `signal`, work in browsers without `AbortSignal.any`: Safari before 17.4, Chrome before 116, Firefox before 124.
- **Fixed:** a `baseURL` that is a path, such as `/api`, outside a browser fails with a message that names it, in place of `Invalid URL`.
- **Fixed:** a function as `baseURL` is refused with a message that says so, when the client is made and for a call. Without the types it was taken, and its source text became a part of the path. **What to do** where the base depends on the call: give `baseURL` with the call.
- **Fixed:** with a re-runes later than 0.20.1, a bound `resource` or `pages` whose answer was dropped while nothing read it is `loading` from the first render. That render had the old answer as a settled one, and the next was `loading`. And only the answers that the drop was of are asked for again, where a drop of anything made all that the resource kept old. With 0.20.0 and 0.20.1 nothing changes.
- **Fixed:** `api.set` for a call that a bound `resource` or `pages` keeps reaches it also while nothing reads it. Its next reader began with the answer from before. And `api.set` ends when the resources have the answer, so what is read after it is the new one.
- **Fixed:** a drop right after `await api.set(...)` no longer leaves the answer from before in a query, such as `useQuery`, until the server has answered. `api.set` ends when the queries on screen have the answer, also those that ask for the call at that time: they show it at once, and go on asking. The same for a bound `resource` or `pages` that has just begun with an answer of the server (`hydrate`).
- **Fixed:** `api.set` while a bound `resource` or `pages` asks for that call is no longer replaced by the answer that was on its way. The cache had the written one, and the resource showed the other.
- **Fixed:** after `set()` or `update()` of a bound `resource` or `pages`, the next request for the call is answered from getby's cache when that has the same answer, as after `api.set` with it. It went to the server.
- A `POST` that reads is cached on a page that is not served securely too, where the browser has no SHA-256. Its key then has the body itself, up to 2,000 characters, and is only in the memory of the page: with a store that was given, on a server and for a client that is shared, such a call is not cached, as before. A call with credentials of its own is not either. A call with a `key` of its own needs no SHA-256 any more, with any store. See [a POST that reads](cache.md#a-post-that-reads).
- `refetchOnReconnect` of a query fetches a stale answer again when the network returns, and not when the tab is shown. `refetchOnFocus` does both, as before. For the `resource` and `pages` of re-runes it is an option of `bind`: `bind(api, { resource: { refetchOnReconnect: true } })`.
- `bind(api, { resource: { forgetDropped: true } })` of `getby.js/re-runes/*`: a `resource` or `pages` that nothing reads forgets what a drop named, as `useQuery` does, so that what was deleted is not seen again until the new answer is here. Without the option nothing changes. See [forgetting what was dropped](re-runes.md#forgetting-what-was-dropped).
- A tag may be a list: `tags: [['todos', 7]]` is dropped by `invalidate({ tags: [['todos']] })` and by `[['todos', 7]]`. A text is as it was, and is not the same as a list of it. A store needs nothing new. The type is `Tag`. See [tags](invalidation.md#tags).
- Docs: a write to all members of a `keyed` does not reach one that was given up before.
- Docs: what the `tags` of an event look like, and when a query keeps two accounts apart.

## 0.31.1

- **Fixed:** a load that a query starts by itself reads the source first: after a drop, at the time of `refetchInterval`, when the page is shown again or the network returns, and the first load. It used the source as it was at the last read. So where the state had changed and nothing had read the query yet, as before the next render of a zoneless Angular app, `api.invalidate()` asked for a call whose source was off by then, or for the call before it. A source that throws at such a time asks nothing and is written to the console, and the load is made when the query is read and the source gives a call again. A source that differs on every run can now stop with its error before it has asked at all, where it asked up to 100 times.

## 0.31.0

- `torioki/re-runes`: `query`, `action`, `stream` and `bind` for a rune file that is written once for React, Vue and Angular, beside the runes of `@re-runes/core/runes`. It has the types, which are the same in all three, and functions that throw. The plugin of `@re-runes/react` or `@re-runes/vue`, or the builder of `@re-runes/angular`, puts the entry of its framework in its place. That needs `@re-runes/*` 0.19 or later; the entries of the frameworks go on with 0.17. [One rune file for three frameworks](re-runes.md#one-rune-file-for-three-frameworks).
- `@re-runes/core` is an optional peer dependency, for the types of that entry. An app that does not import it needs nothing new.

## 0.30.0

What the audit of 0.28.0 left open, as it was decided after 0.29.0.

- **Changed:** only a `POST` can be made a read with `cache: true` or cache options. A `PUT`, a `PATCH` or a `DELETE` with them was answered from the cache the second time, so it was not sent, and it dropped nothing. It is now sent every time and drops what it changed, whatever its call says of the cache. **What to do:** nothing, unless an app relied on a write that is not sent.
- **Changed:** the headers that the `Vary` of an answer names are compared. An answer is kept with what its request had of each, and given only to a request with the same values; another value is a request. Before, a call with `accept-language: en` got the answer that was kept for `bg`, unless the header was in `vary`. [The `Vary` of an answer](cache.md#the-vary-of-an-answer) has the rules:
  - One answer is kept for a call, the last one. **What to do** where two values take turns: name the header in `vary`, and each has an answer of its own.
  - A credential that `Vary` names, such as `Authorization`, is compared by a hash and never written as text. So a token that was renewed is another value.
  - A header that the browser adds by itself, as the cookie, is not seen and changes nothing. `Accept-Encoding` is not compared. With a `key` function nothing is: it stands in place of the headers.
  - An entry has a new field for it, `vary`. An older torioki that reads the same store does not know it, as [Versions](versions.md#what-is-in-a-store-after-an-upgrade) says.
- A process of Node that has a `window` and a `document`, as a server with jsdom has, is told once with `console.warn` that its client is taken for that of a browser, which is one visitor's. Not in a test, not in Electron, and not where the client says `shared`. Nothing else changes for it: [A server that looks like a browser](server-rendering.md#a-server-that-looks-like-a-browser).
- **Fixed:** `pageClient(api, page.url)` of `torioki/sveltekit` did not compile with SvelteKit 3, whose `page.url` is a read-only URL. It takes anything that has an `origin`.
- The SvelteKit example is type-checked in CI, with `svelte-check`. Its imports of `#lib/api` are written `#lib/api.ts`, which TypeScript resolves.
- The weekly audit of the development tools passes: `tar` and `minimatch`, which come in through Nuxt, are forced to the versions that have the fixes. torioki itself installs nothing.

## 0.29.0

What an audit of 0.28.0 found. Two of the fixes are about whose answer is shown in a browser where the visitor changes.

- **Fixed:** with a `scope` that is a function, such as `scope: () => session.userId`, the client and a query showed the answer of the visitor before at a first read, until the load had asked the store: `api.known()` gave it, and so did a new query and one whose source came back. The store was right. The function is now asked again wherever an answer is remembered by the name of its call. **Changed** with it: a `scope` that takes the request or gives a promise cannot be asked at once, so the client remembers nothing for such a call, and a query shows its answer after it has asked the store. A page that a server renders is as before.
- **Fixed:** `indexedDBStore` goes on when the browser has closed its connection, as it may for a page in the background. The first call after it failed, and where that was `api.invalidate()` at signing out, the answers of the visitor stayed in the store, in the page and in the other tabs.
- **Fixed:** the `headers` of the `request` of `followChanges` are those of any call: a function is asked for each connection, `null` takes a header of the client out, and `undefined` sends none. Before, a function was left out in silence, so the feed was asked for with the headers of the client alone, and `null` was sent as the text `null`.
- **Fixed:** `staleIfError` gave back an answer that was dropped while the request ran, such as by `api.invalidate()` at signing out. It now gives what the store has then: nothing after a drop, and what `api.set` wrote in that time.
- **Fixed:** `clear()` of `indexedDBStore` leaves no URL behind. The store also noted each key that was written or removed, and kept those notes. They, and the answers whose lifetime has ended, are now removed by later writes too, and not only by a drop. A drop removes the answers first where the disk has no room for its notes.
- **Changed:** an answer with `Vary: *` is not kept, and a `304` with it removes what is kept. The names of a `Vary` are still not read: [name the header in `vary`](cache.md#the-options).
- **Changed:** a `key` that gives `undefined`, `null` or `''` is no key, and the call is not cached. As text it was one key, so every such call got the answer of the first.
- `cache: 'only-if-cached'` works: it gives what is kept, however old, and never asks. With nothing kept the answer is a `504`. Before, it threw a `TypeError` of the platform, or made a request.
- **Changed:** in `query`, a date is its ISO text and a plain object is JSON, as in a form. Before, a date was sent as `String(date)`, with the time zone of the machine in it, so a server and a browser did not name one call the same; an object was sent as `[object Object]`. **What to do:** a server that parsed the old text of a date reads the ISO text.
- **Changed:** a body that is an instance of a class is refused with a `TypeError`, unless it has a `toJSON()` or is a body of `fetch`. It was sent as the text `[object Object]`, and so was a `Map`. **What to do:** give a plain object, or give the class a `toJSON()`.
- **Changed:** a `retry` that is no number of retries is a `TypeError` before anything runs, as a wrong `timeout` is. It was reported as a failure of the network, to `mapError` and `onError`.
- **Fixed:** a store that throws on a read is told to `onError`, as [Stores](stores.md#when-a-store-fails) says, once for a call. Nothing heard of it.
- `application/ndjson` is a stream, as `application/x-ndjson` is: it was given as a `Blob`.
- **Fixed:** a `resource` of `bind(api)` that was given an answer of the server with `hydrate` heard no write and no `api.set` until it had asked by itself, so the page went on with the old answer. It hears both from its first read.
- **Fixed:** with `actionDrops` of `requestClient`, a second client in one server action, with another `baseURL` or `namespace`, wrote over what the first had dropped, also a drop of everything. The browser now hears of the drops of all of them. And `invalidate()` of a client made with `create()` from the client of the request, or of one with `cache: false`, could end before its cookie was set.
- **Changed:** in `torioki/vue`, a query in a component that `<KeepAlive>` keeps and does not show stops, as that of a component that is gone: its request is aborted, and it hears no drop and has no `refetchInterval`. When the component is shown again, it checks its answer and asks if that is old. A stream and an action go on.
- **Fixed:** `followChanges` opens its stream again after an event whose `id` has characters outside Latin-1. It never did, and said nothing. **Changed** with it: `Last-Event-ID` is sent as UTF-8, as an `EventSource` does. An id of ASCII characters is sent as before.
- **Fixed:** `readEvents` and `readLines` take a long line in time that grows with its length, and not with its square.
- **Changed:** `return()` on the iterator of `readEvents` or `readLines` closes the connection at once, also while it waits for the next part. The `next()` that waits ends with `done`.
- `require('torioki')` works: every entry has a `default` condition in `exports`. Before, a CommonJS file got `ERR_PACKAGE_PATH_NOT_EXPORTED`. `torioki/nuxt/runtime` still loads only in an app of Nuxt.
- **Fixed:** `torioki paths --check` took a file for up to date when a path differed only in a space, a `;` or a comma before a bracket. What is in the text of a path counts now, and what a formatter changes around it still does not.
- **Changed:** an option of `torioki paths` takes no value that begins with `--`, unless it is written with `=`. `-o $FILE --check` with an empty `FILE` wrote a file named `--check` and passed; now it fails with `-o needs a value.`
- A `URL` or `URLSearchParams` in the options of a call is quoted in the name of the call, so two lists of them that differ are two calls. A page that was built ahead by an older version and names such a call is asked for again.
- Docs: every export is in [API](api.md), with the options of the Nuxt module. Which failures and cookies of a server reach the browser is said right for each framework. [Limits](limits.md) says what a `scope` function and the server's `Vary` do.

## 0.28.0

- `resource` of `bind(api)`, in `torioki/re-runes/react`, `torioki/re-runes/vue` and `torioki/re-runes/angular`: the `resource` of re-runes with torioki under it. The source gives the call and there is no fetcher: `resource<Todo[]>(() => ({ url: '/todos', query: { done: filter.done } }))`. A write through the client that drops the call has it asked for again, with no `refetch()`; an answer that `api.set`, a query or another call stores for it is shown; and a drop that came while nothing read the resource is seen by the next reader. On a server, with a client that visitors share, such a resource keeps nothing: `load()` gives the answer to the one who asked. [re-runes](re-runes.md#resource-bound-to-the-client)
- **Changed:** the three entries of re-runes need `@re-runes/react`, `@re-runes/vue` or `@re-runes/angular` 0.17.0 or later, which has `bindResource`. 0.14 to 0.16 no longer do. **What to do:** update the re-runes package with torioki.

## 0.27.0

- `bind(api)` in `torioki/re-runes/react`, `torioki/re-runes/vue` and `torioki/re-runes/angular`: the `query`, `action` and `stream` of one client, called without it. An app names its client once (`export const { query, action, stream } = bind(api)`), and a rune file writes `query(() => '/todos')`. `query(api, …)` works as before. [re-runes](re-runes.md#query-action-and-stream)

## 0.26.0

What an audit of the apps that use torioki asked for, and a leak between two accounts that is fixed.

- **Fixed:** a call that sends a credential of its own, such as the `cookie` of another account, shared its answer with the calls of the client to the same address: the client of a request on a server, or that of a browser, could show that account's answer as the visitor's, join its request, or hand it to the page. Such an answer now has a key of its own, with a hash of the credentials, and a client remembers it only where the call names the credential in its plain `headers`. The same holds for a call that leaves out a credential of the client, that has other `credentials`, or whose own `onRequest` hook sets one. The keys of all other calls are as they were. See [A call as somebody else](cache.md#a-call-as-somebody-else).
- **Changed:** a client of `create()` with another credential than the client it was made from (in its `headers`, by its `credentials` or by its `onRequest`) no longer shares answers with it. Before, each was given what the other had asked for. The key of its answers has a hash of its credential, as that of such a call has. **What to do:** give the token of the person who is signed in to `createClient`, or give the client of `create()` a `scope` of its own, such as `api.create({ headers, cache: { scope: () => userId } })`. Without that, a token that is renewed is another credential: each query on screen is empty from its next load until the new answer comes, also with `keepPrevious`. And where the platform has no SHA-256, as on a page that is not served securely, such answers are not kept. Drops still reach all of them.
- **Changed:** a `scope` or a `key` of a client says whose the answer of another credential is only if it is a function that takes the request. `scope: () => session.userId` knows the person of the client, and a call or a client of `create()` with the token of a service was given that person's answer, and the other way round.
- **Changed:** on a shared client, a `fetch` given to `create()` or to a call is cached only with a `scope` or a `key` that is said there or later. One of the client before counted too, and `fetch` may add the credential of each visitor. [Who gets which answer](server.md#who-gets-which-answer) has all cases.
- `apikey`, `x-token`, `x-user-token` and `x-session-id` are credentials now, as `x-api-key` is: on a shared client a request with one of them is not cached without a `scope`.

- `torioki/vue`, `torioki/nuxt`, `torioki/angular` and the three `torioki/re-runes/` entries are no longer experimental: every entry is a part of what 1.0 promises.
- `api.send(call, options?)`: sends a call that another typed client made, such as `request()` of Hino's client, and gives the parsed body, typed by the call. `api.known`, `api.peek`, `api.set` and `api.forget` take such a call in place of the URL. The options are over those of the call; their headers and their query are joined with it, and an `undefined` leaves what the call has. `responseType` and `ignoreResponseError` are not among them, as the answer would not have the type of the call. The types are `ReadyCall` and `ReadyOptions`.
- `followChanges` shares its stream: calls with the same client, URL and `request` use one, and one event is one drop. The last one that is stopped closes it.
- `linger` of `followChanges` keeps the stream for a while after it is stopped, for the next page, and `dropAtEnd` drops what it speaks of when nobody follows it any more, so that those answers can have a long `staleTime`.
- `query.stop()`, in every entry: the query hears no drop, asks for nothing and keeps what it shows, for a page that deletes what it shows. `refetch()` or `load()` starts it again.
- `actionDrops: true` of `requestClient` in `torioki/next`, with `useActionDrops(api, pending)` and `takeActionDrops(api)` of the new entry `torioki/next/client`: what the writes of a server action dropped on the server is dropped in the browser too, also after a `redirect()`.
- **Changed:** in Nuxt and Angular, a cookie that the API sets while a page is rendered, such as of a session that it renews, is on the answer of the page, which is then `private, no-store`. Only of a call to the site's own origin with the visitor's own cookie and no other credential. `cookies: false` of the module and of `provideTorioki` turns it off.
- **Changed:** a stream of `followChanges` is opened again after `api.invalidate()` of everything, as at signing in or out: it was opened as the visitor before. And a call that comes while the stream is lost opens it at once.

## 0.25.0 (2026-12-29)

Two things that the audit of Hino's trackers asked for.

- `writeId` of a client, and `writeId` of `followChanges`: a write of the page loads once, not a second time at its own event. With `createClient({ writeId: true })` each write to the client's own origin has an id in the header `x-torioki-write`, the server puts it into the event of that write, and `followChanges(api, url, { drops, writeId: ({ data }) => JSON.parse(data).write })` leaves out what the write has dropped itself. What the event speaks of beyond that is dropped as before, and so is all of it in doubt: an id that is not known, a write that failed, a second event of one write.
- `api.invalidate(target, { writeId })` does the same for a stream that the app reads itself.
- An `invalidate` event of `api.subscribe` may have `except`, the names that the other drop of the same change has dropped.
- A write that is answered with `202` is not done yet, so its event drops all. A query whose load after the first of the two drops failed loads at the second. And with a store that takes time, neither the write nor `invalidate` ends before the paths of the other are dropped.
- **Changed:** a call that a server was refused with a status that stays is handed to the browser: the status, and nothing else of the answer. A query of it has `error` with that status in the HTML and at the first read in the browser, a `ToriokiError` without `data` that `mapError` gets, and the browser does not ask again, as for an answer of the server. Before, such a query rendered `loading` on a server in Vue, Nuxt and Angular, and the browser asked a second time. The statuses are `400`, `403`, `404`, `405`, `406`, `410`, `414`, `422` and `451`. A `401`, a `408`, a `429`, a `500` or above, a failure of the network and a time limit are not handed over, and neither is the failure of a call that is not cached, that has headers other than `accept`, a `scope` or a `key` of its own, or whose answer says `no-store`: the browser asks, as before.
- `dehydrate()` gives those calls under `failures`, left out when there are none. The format stays `v: 1`: an older torioki in the browser does not read the field and asks, and a page without it is taken as before.
- **Changed:** after such a refusal the client no longer gives the answer that it remembered of that call from before (`api.known`), so a query that is made then does not show it at its first read.
- `status: true` of `provideTorioki` in `torioki/angular` and of the module of `torioki/nuxt`: the answer of a page that the server renders has the status of a query that was refused. A status that is handed over is the page's, a `401` leaves it alone, and any other failure makes it `503`. `createTorioki` of `torioki/vue` has the same number as `torioki.status`.
- Fixed: an answer of a server that a query read where nothing followed it, as in an event handler, counted as just fetched for as long as the query lived, so a query that was followed minutes later asked for nothing. It is fresh for five seconds from the hand-over, as the documentation says. `api.known()` gives that time as `freshUntil`.
- `cacheInfo(response).unkept`: where an answer would be kept, for a call that is cached whose answer was not stored.
- Examples: every app that follows changes names its writes, and the API puts the id into its events. A browser test counts the requests of one write. The Nuxt and the Angular app answer `404` for the page of a todo that is not there.

## 0.24.1 (2026-12-29)

- Fixed: an answer of a call whose only header is `accept` is handed from a server to a browser. Hino's typed client adds that header to every call, so no query of its `request()` was handed over before. One that has no other header is now in the HTML of a page that a server rendered, and the browser does not ask for it again.

## 0.24.0 (2026-12-29)

Answers that come in parts, shown as they come (steps 31 to 33 of the plan), and what the review of them found.

- `stream` in `torioki/svelte`, `torioki/vue`, `torioki/angular` and the three re-runes entries, `useStream` in `torioki/react`, and `createStream` and `createHookStream` in `torioki/reactive`: an answer that comes in parts, with `current`, `pending`, `error`, `run`, `stop` and `reset`. A new run ends the one before, the request ends when its reader goes, and nothing is kept.
- `run()` of a stream says how it ended: `{ end: 'done' | 'stopped', value }` or `{ end: 'failed', value, error }`. Only `done` is a whole answer. It never rejects.
- `torioki/nuxt` imports `stream` by itself.
- `readEvents` and `readLines` close the connection when they are left before the first part, and give a line that ends in `\r` without waiting for more.
- Fixed: `followChanges` follows only `text/event-stream`, so a page at a wrong path drops nothing, and a `retry:` that no timer can wait for no longer makes it ask without a pause.
- Docs: a client for an agent's tools keeps a `private` answer only with `cache: { shared: false }`; the wrapper under an SDK keeps only the calls whose answer depends on their body; a failure in the middle of a `@Sse()` answer is an event that a stream has to read; a Nitro route gives a request no `signal`.
- Examples: a `/chat` page with `stream` in every app, the model's streams, and a server with a chat route.

## 0.23.0 (2026-12-29)

Streams (step 28 of the plan).

- `readEvents(response)` and `readLines(response)`: the events of an event stream, also of a `POST`, and the lines of `application/x-ndjson`, as they come. Leaving the loop closes the connection; one that is lost is a `ToriokiError` of kind `'network'`.
- `followChanges(api, url, { drops })` in `torioki/browser`: follows an event stream of the server and drops what changed, opens it again with `Last-Event-ID`, and drops all it speaks of after a gap.
- A cached call no longer reads an answer whole when it is longer than `maxBodySize` and no header said so: it is handed on as it comes and not kept. Two callers that ask for such an answer at once now make two requests, as they did where `content-length` said it.
- `examples/live`, and the other examples follow changes with `followChanges` in place of an `EventSource`.

## 0.22.0 (2026-12-29)

re-runes, the server's `max-age`, and the browser's memory (steps 25 and 27 of the plan), and a leak between visitors on a server that is fixed.

- Fixed: on a server, a query or an action that a module made with the client of the module kept one visitor's answer, written value or failure, and the next visitor read it. `torioki/svelte`, `torioki/reactive` and `torioki/vue` were affected, in every version before this one. While nobody follows it, a query of a client that is shared between visitors now keeps nothing: `load()` gives the answer to the one who asked, and two visitors who load at once each get their own.
- **Breaking:** there, `current`, `error`, `stale` and `storedAt` stay as they were after `load()`, `refetch()`, `set()` and `change()`, and an action has no `error` and is not `pending`. A script or a test in Node that reads `current` after `load()` with nobody following makes its client with `cache: { shared: false }`.
- Fixed: in Vue, Nuxt and Angular a value written with `set()` or `change()` on a server is in the HTML only when it is handed to the browser.
- `torioki/re-runes/react`, `torioki/re-runes/vue` and `torioki/re-runes/angular`, experimental: `query` and `action` for rune files, with re-runes 0.14 or later. State that a source reads while a component renders is followed in all three.
- `cache.followMaxAge`: the server's `max-age`, less its `Age`, says for how long an answer is fresh, and `s-maxage` first where the cache is shared. `staleTime` counts where the answer says nothing.
- A `304` writes its headers over those of what is kept, so the new `ETag` and `Cache-Control` count.
- `torioki/browser`: `indexedDBStore()`, a store that survives a reload, and `syncTabs(api)`, which brings the drops of one tab to the others.
- `examples/re-runes`, a rune file in each framework, and `examples/offline`, the browser store and the tabs in a browser.

## 0.21.0 (2026-12-29)

What the review of the entries for Vue, Nuxt and Angular left to decide (step 26 of the plan). All three are experimental.

- **Breaking:** in Vue, Nuxt and Angular the HTML of a server has only what is handed to the browser. A query that failed there (a `404` rendered "Not found"), one whose answer is not cached (`cache: false`, `Cache-Control: no-store`) and one of a call with headers, a `scope` or a `key` of its own had their state in the HTML, and the browser, which is handed none of it, showed "Loading" over it and asked again: a hydration mismatch. Such a query now renders as the browser has it before it has asked: `current` is `initial`, `error` is nothing and `loading` is true. Nothing more is handed over, so what was kept out of the cache or says whose it is stays out of the page. Who took the status of a page from the `error` of a query on a server makes that call with `useClient()` or `injectClient()`.
- **Changed:** on a server, `loading` of a query in Vue, Nuxt and Angular is true when it has a source and no answer to show, also for a query that the server does not wait for. It was false, and true at the first read in the browser.
- Fixed: a server that defines `window` and `document` (jsdom, domino) was taken for a browser, and the entries gave every visitor the client of the module: one visitor was shown another's answer. `torioki/angular` now goes by Angular's `PLATFORM_ID`, and `torioki/nuxt` by `import.meta.server` and the `ssrContext` of the app.
- `createTorioki` of `torioki/vue` takes `onServer`, which says where the app runs: `onServer: import.meta.env.SSR` in Vite. Without it a server is where there is no `window` or no `document`, as before. A render to a string that was taken for a browser now throws, and names the option.
- On such a server Vue and Angular fetch only with a client that they made for the request: the core takes any other for a browser's.
- `createQuery` of `torioki/reactive` takes a second argument, `page`, for an entry that renders on a server with the client that fetched.
- Not changed: the core, and the entries for SvelteKit, React and Next.js, still take a server that defines `window` and `document` for a browser. Nothing tells such a server from a test in jsdom, which `docs/server.md` says to use. The docs say to make the client of the module with `cache: { shared: true }` there.

## 0.20.0 (2026-12-29)

Nuxt and Angular, asked for by Hino's trackers (steps 23 and 24 of the plan).

- `torioki/nuxt`, experimental: a module for Nuxt 4. Each request on the server gets a client of its own, with the origin of the request and the visitor's cookie, which goes to that origin and nowhere else. A call to the site's own origin goes through `event.fetch`, or the app's `serverFetch`. The answers go to the browser in the payload, so it asks for nothing while it takes the page over. `query`, `action` and `useClient` are imported by themselves. It needs Nuxt 4 or later.
- `torioki/angular`, experimental: `query` and `action` on signals, ended by `DestroyRef`, `provideTorioki` and `injectClient`. On a server each request gets a client of its own with the visitor's cookie for the site's own origin, a query is waited for with `PendingTasks`, and the answers go to the browser in `TransferState`. It needs Angular 22 or later.
- `examples/nuxt` and `examples/angular`, with server rendering and the browser test of the other apps.
- Fixed: in Next.js, a call with `credentials: 'omit'` no longer gets the visitor's cookie.
- The samples of a server set up by hand in Vue and React add the cookie in a `fetch`, for the site's own origin, and not in the headers of the client, which go to every origin.

## 0.19.0 (2026-12-29)

Vue, asked for by Hino's trackers (step 22 of the plan).

- `torioki/vue`, experimental: `query(api, source, options?)` and `action(api, write)` on Vue's refs, counted by component and effect scope, `createTorioki({ client, server? })`, which gives an app that a server renders a client of its own and waits for the queries of a `setup` with `onServerPrefetch`, and `useClient()`. It is not part of what 1.0 promises. It needs Vue 3.5 or later.
- `examples/vue`, a Vite app with the pages and the browser test of the other apps.

## 0.18.0 (2026-12-29)

What the second app of real use found: the admin of brace-cms (step 39 of the plan).

- **Changed:** what a client and a query remember has an age. The parsed answers that `api.known` gives and that a query shows at once stayed until 500 newer ones pushed them out (50 in a query), whatever the `gcTime`: a query whose source came back hours later showed the old answer while it asked, and kept it when the request failed. Now an answer is not given once it is older than the larger of the `gcTime` and the `staleTime`, five minutes by default, as `docs/cache.md` said of every answer: of the call that stored it, and of the call that asks. The time counts from when it was stored or last confirmed with a `304`; for an answer of `hydrate()`, from the hand-over. A reader that comes back to a query after that time sees `initial` until the server answers. A query that is read all the time keeps what it shows, as before.
- **Changed:** a query whose call is not cached (`cache: false`, `'no-store'`, a client without a cache, the rule of a server) remembers no answer of a source it has left. When the source comes back, `current` is `initial` until the server answers; before, the old answer was shown at once while the query was read. `keepPrevious` is as it was.
- **Changed:** `eventClient(event, { fetch })` of `torioki/sveltekit` calls the `fetch` that it is given. The types took it and the code put `event.fetch` in its place. Who passed one that must not be called should take it out.
- The docs say: how to show data that someone acts on (`cache: false`, and a check of `loading`, `error` and `stale`), that the HTML of a sign-in page with the status 200 is given as text unless the client says `responseType: 'json'`, how to keep one client for a request in SvelteKit (`event.locals`), and when the server part saves no request.

## 0.17.0 (2026-12-28)

What the first app of real use found: the dashboard of qa-gard (step 39 of the plan).

- **Changed:** `mapError` of a client or of a call now does its work in the calls that give data (`api()`, the shortcuts, `api.raw`) and so in every query and `action`. The types took it and the client dropped it: only `api.fetch` used it. It gets the `ToriokiError` of a bad status, a failure of the network, a time limit or a body that cannot be parsed, and what it returns is what the call rejects with, what `onError` gets and the `error` of a query. It does not run for an abort by the caller, for a status that `ignoreResponseError` lets through, or for what an `onResponse` hook throws. A client that has a `mapError` for `api.fetch` and also makes calls that give data now gets its errors from those calls too: there it is given a `ToriokiError`, not what `fetch` threw. `api.fetch` is as it was.
- An `onRequest` hook that throws when a call is sent again after a `401` now rejects with what it threw, as on the first send. Before, it came out as a failure of the network.
- The docs say: how to give a client the list of what every write drops (`invalidates: ['/']` with a `baseURL`), that in Svelte a function of `refetchInterval` does not yet follow other state that it reads, that a client is a server's in a test that runs in Node, and that there is no query of several calls.

## 0.16.1 (2026-12-28)

For coding assistants (step 34 of the plan). No change in behaviour.

- A page "torioki for agents", `docs/for-agents.md`: the rules in short, the code that habit from other clients writes and what to write, and lines to paste into `AGENTS.md`. It is first in `llms.txt`.
- Every export and option has a doc comment, so the types say what each one does.

## 0.16.0 (2026-12-28)

The rules that 1.0 would freeze, decided (step 36 of the plan).

- **Breaking:** `api.set` and `set` of a query take the value as a call gives it, after the `onResponse` hooks. An answer written by hand is marked in its entry (`byHand: true`), and no `onResponse` hook runs on it: not for a call, `api.fetch`, `api.peek` or `api.read`. With a hook that unwraps the body, `set` took the wrapped body, and the query that wrote showed another value than the others. Who wrote the wrapped body now writes the value.
- **Breaking:** `api.peek`, `api.set`, `api.keyOf` and `api.where` run the `onRequest` hooks, as a call does. Their key is that of the request after the hooks, so a hook that changes the URL or a header named in `vary` no longer makes them miss, and on a shared client a call that a hook signs has no place for any of them. A hook now also runs where nothing is sent, and up to three times for a load of a query: one that counts requests counts too many.
- **Changed:** a query whose source was another one 100 times in a row, with no answer read in between, stops with a `TypeError` that says so, and asks nothing. A source that differs on every run, such as `query: { t: Date.now() }`, asked without end. The query asks again when its source has stayed the same for a second, then two, and so on.
- `docs/api.md` says that `invalidates` is `false` by default for a `POST` that asks for the cache.

## 0.15.0 (2026-12-28)

What an independent read of the server part found.

- **Breaking:** `dehydrate()` leaves out an answer of a call that has headers, a `cache.scope` or a `cache.key` of its own. Its name held them as plain text, so a call with `headers: { authorization }` put the token in the page. Say whose the calls are in the options of the request's client, which were never in a name.
- **Changed:** `hydrate()` no longer puts an older answer over a newer one. It does not take an answer that is older than the one the client has, or one from before the last drop of the client. An answer that the server fetched more than a minute ago, as of a page built ahead, is shown with `stale` true and asked for again; it counted as fresh. The server's clock may be ahead of the browser's: the docs say what is reckoned with.
- **Changed:** when two `change` calls of a query overlap and both fail, the query goes back to what was saved, not to the value of the first. The path is fetched again once, when the last of them has ended.
- A `change` that fails after a drop began, such as the `api.invalidate()` of a sign-out, puts nothing back: the value before could be shown to the next visitor, and stay when the refetch failed. A drop counts from when it is called, also with a store that takes its time.
- `api.set` writes nothing and gives `false` on a shared client whose `onRequest` hook adds a credential, for a call with no `scope` and no `key`. It stored the answer for every visitor.
- A retry after a sign-in no longer waits for a request that was sent before it.
- A `baseURL` such as `/api` works in `torioki/next`, in `torioki/sveltekit` and under `<ToriokiProvider>` on a server: it is a path of the origin that the server is given.
- A `<ToriokiProvider>` inside another keeps the client of the render.

## 0.14.0 (2026-12-28)

- `torioki/next`, for the App Router of Next.js 16: `requestClient({ origin })` gives the client of a request for Server Components, one for each request through React's `cache()`. It sends the visitor's cookies to `origin` and to no other origin, and keeps nothing for another request. A page gives `api.dehydrate()` to `<Hydrate>` of `torioki/react`: the HTML has the data, and the browser asks for nothing while it takes the page over.
- It opts out of what Next.js does to `fetch`: a call is not answered with an earlier one of the same render, and is sent with `cache: 'no-store'` unless it names a `cache` of `fetch` or `next` itself.
- `next` is an optional peer dependency, 16 or above.
- `examples/next`, with the pages and the browser test of the other apps. The test now also fails on an error in the console while a page is taken over, and asks for the pages of four visitors at once.

## 0.13.1 (2026-12-28)

- `known()` and `dehydrate()` no longer give an answer that the server has since said not to keep (a `304` or a `200` with `no-store`).
- A body that an `onResponse` hook replaced is let go also with no `timeout`, in the calls that give data. With `api.fetch` it stays the hook's to read or cancel.
- An `onResponse` hook that gives the answer of an `api.fetch` leaves no timer behind.
- A `retry.delay` that throws no longer leaves the refused answer's body open, and an abort is heard while `onRetry` runs.
- `onError` also hears of an `onResponse` hook that throws while a kept answer is read, as when a query takes another writer's `set`.
- An entry of a store with a header or a `statusText` that no `Response` takes is a miss, where it made the call throw.
- A `refetchInterval` function that throws is logged once for a wait, not at every render of `useQuery`.

## 0.13.0 (2026-12-28)

- `retry: { onRetry }` is told before each wait of a retry: which one, the answer or the failure that is tried again, and how long the wait is.

## 0.12.0 (2026-12-28)

- **Breaking:** `//host/x` is a path, joined to `baseURL` (and to the origin of a page) as any other. It led to another host, with the headers of the client: a server that passed a visitor's path on was an open proxy. Write another host with its scheme.
- **Breaking:** `vary` and `tags` of the client, of `create()` and of a call are joined to one list, and so are those of a query and of the `cache` of its source. The call's list replaced the client's: its key lost a header that the client had named, and a drop of the client's tag left its answer. Such calls get other keys, so what a shared store keeps for them is asked for once more.
- A `304` with `Cache-Control: no-store`, or with `private` or `Set-Cookie` where the store is shared, gives the kept answer to that call and removes it. It was kept, and with a `staleTime` given as fresh, as if the server had not said it. A call that waited for the same request makes its own.
- With a `staleTime` of 0, a `304` stores the answer again when more than half of its lifetime is over. An answer that was confirmed every minute was still removed after its `gcTime`, with its `ETag`, and then sent whole. The new lifetime is that of the call that confirmed it.
- A `POST` whose call asks for the cache (`cache: true` or cache options) no longer drops its path and its parent when it could not be kept: the cache switched off, no `scope` on a server, or no SHA-256. It drops what `invalidates` names.
- The safety rule of a server also sees `x-auth-token`, `x-access-token` and `x-session-token`.
- The timer of `timeout` ends when the body has been read or let go. It stayed until its time was over for every call that had answered, so a busy server held thousands of them. A `Response` of `api.fetch` keeps it, as before.
- `timeout` must be above 0 and at most 2 147 483 647, or the call throws a `TypeError`. Such a value ended the call at once.
- No copy of a `401` is left unread with `onUnauthorized`: an unread copy held its connection in Node until it was collected. The `response` of the hook can be read until the hook ends.
- A body that an `onResponse` hook did not read, because it gave another `Response`, is let go.
- `torioki/react`: a source with a `File`, a `Blob` or another object that is not plain, changed twice with no render between (a file picked again while the first is sent), no longer shows the error of a source that is made at each render. It showed for one render and went. Three such changes in a row still show it for one render.
- The `onError` hooks hear of what an `onResponse` hook throws, and of a failed request that `staleIfError` answered with what was kept.
- The memory of a client no longer keeps an answer when the entry it came from and the one that replaced it are both gone.
- **Changed:** the default wait before a retry is between half of what it was and the whole, by chance. A `delay` of your own and what `Retry-After` asks are as before.
- `torioki paths`: a segment `__proto__` beside `proto` no longer loses its path; a carriage return or a line separator in a path is written as an escape, and a backslash before an `n` is read back right; a reserved word is refused as `--name`, `--check=...` is refused, and `"paths": []` is not a document.
- A `refetchInterval` of `Infinity`, or of more than a timer holds, made a query ask without end; it is no interval now. A function that throws goes to `console.error` and is no interval. In `useQuery`, another or no interval at a later render takes effect then.
- `api.known()` gives nothing for a call with `cache: false` or `'no-store'`, and a query with one no longer takes a server's answer in place of its request.
- A `Date` that a `parseJson` reviver makes no longer counts as a new answer at each fetch.
- An optional field of a typed `multipart/form-data` body takes a `Blob`.
- `eventClient()` keeps `cache: 'no-store'` and the other strings. The client of a request on a server keeps the `namespace` and `maxBodySize` of the first.
- `memoryStore().set` with a lifetime of 0 or less stores nothing. `hydrate()` skips what is not an answer.
- **Changed:** `torioki/reactive` no longer exports the types `Held`, `InitialOf` and `SourceOf`, which were for `useQuery` alone.
- The package is built from an empty `dist/`, so no file of an older version is published with it.
- An entry of a shared store that is damaged (a status that is none, headers that are not pairs) is a miss, where it made the call throw.

## 0.11.0 (2026-12-28)

- `torioki/react`: `useQuery(api, source, options)` and `useAction(api, write)`, with everything that `query()` and `action()` have. The source is a value given at each render, and equal values are one source. A render changes nothing, so `StrictMode` and a render that React throws away start and stop no request. React 18 or later is an optional peer dependency.
- `<ToriokiProvider client={api}>` gives each render on a server a client of its own, so the client of a module never renders a page there; `useClient()` gives it, and `<Hydrate data={api.dehydrate()}>` gives it the answers of the server, there and in the browser.
- `torioki/reactive` has `createHookQuery` and `createHookAction`, for a framework that runs a component again as a whole.
- Docs: [React](https://pavlovt.github.io/projects/getby/docs/react/). The example is `examples/react`.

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
- Docs: [OpenAPI](https://pavlovt.github.io/projects/getby/docs/openapi/) is about the client that knows its API, the paths, and how to keep both files up to date; [path parameters](https://pavlovt.github.io/projects/getby/docs/calls/#path-parameters) are on the page of the calls.

## 0.7.0 (2026-12-28)

- A query takes the `request()` of Hino's typed client (hinojs 0.62.0) as its source, and is typed by it.

## 0.6.0 (2026-12-28)

- The client remembers the answers it has parsed: a query that is made later, in another component or page, shows a known answer at its first read.
- `api.dehydrate()` and `api.hydrate(data)` hand the answers of a server to the browser. A hydrated answer is shown at the first read, and the page asks for nothing while it hydrates.
- `load()` of a query fetches now and gives the data, also on a server. A read on a server never starts a request.
- `current` stays the same object when a refetch brings the same data.
- `torioki/reactive` exports `createQuery`, for a framework that has no entry.
- A client whose cache is shared between visitors remembers nothing, and `dehydrate()` and `hydrate()` throw on it: the client that renders a page on a server is made for the request, with `cache: { shared: false }`.
- Docs: [Server rendering](https://pavlovt.github.io/projects/getby/docs/server-rendering/) and [Another framework](https://pavlovt.github.io/projects/getby/docs/reactive/).

## 0.5.1 (2026-12-28)

The code is that of 0.5.0.

- Docs: [OpenAPI](https://pavlovt.github.io/projects/getby/docs/openapi/), a typed client made from an OpenAPI document over `api.fetch`, with an example of openapi-fetch.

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

- [Documentation](https://pavlovt.github.io/projects/getby/docs/): guides, a reference and the limits. The README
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
