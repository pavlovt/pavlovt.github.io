# Nuxt

`torioki/nuxt` is a module for Nuxt 4: queries in components, server rendering, and a client of its own for each request on the server.

```ts no-check
// nuxt.config.ts
export default defineNuxtConfig({
  modules: ['torioki/nuxt'],
})
```

The module takes the client from `app/torioki.ts`, its default export:

```ts
// app/torioki.ts
import { createClient } from 'torioki'

export default createClient({ cache: { staleTime: 10_000 } })
```

Another file is named with the option `torioki: { client: '~/api' }`.

## In a page

`query`, `action`, `stream` and `useClient` of [`torioki/vue`](vue.md) are imported by themselves. A query is made in `setup`, as [in Vue](vue.md#make-it-in-setup):

```vue
<script setup lang="ts">
import api from '../torioki'

const route = useRoute()
const todo = query<Todo>(api, () => ({ url: '/api/todos/{id}', params: { id: route.params.id } }))
</script>

<template>
  <h1 v-if="todo.current">{{ todo.current.title }}</h1>
  <p v-else>{{ todo.error ? 'Not found' : 'Loading' }}</p>
</template>
```

**A part of the address is the visitor's.** Put it in a path with [`params`](calls.md#path-parameters), or check it first: `..` in it would call another route, with their cookies.

## What happens on a server

Nothing has to be written for it:

- **Each request gets a client of its own**, with the options of yours. A path is resolved against the origin of the request, and the visitor's cookie goes to that origin and nowhere else.
- **A query of a `setup` is waited for**, and its answer is in the HTML.
- **The answers go to the browser in the payload** of Nuxt. The browser shows them at its first read and asks for nothing while it takes the page over.
- **The HTML has only what is in the payload.** A query that failed, or whose answer is [not handed over](server-rendering.md#what-is-not-in-the-html), renders as the browser has it before it has asked: `initial`, no `error`, and `loading` true. A failure with a status that stays, such as a `404`, is [handed over as that status](server-rendering.md#a-failure-is-handed-over-as-its-status): the page above shows "Not found" for a todo that is not there, in the HTML and in the browser, which does not ask again.
- **`status: true` gives the page the status of a query that was refused.** In `nuxt.config`: `torioki: { status: true }`. A status that is handed over, such as `404`, is that of the page, a `401` leaves it alone, and any other failure makes it `503`. Without it the page answers `200`. The page is still yours: for Nuxt's error page, throw `createError` yourself.
- **A session that is renewed while the page is rendered reaches the visitor.** An API may set a cookie with any answer, and here the server is the one that gets it. The module puts its `Set-Cookie` on the answer of the page, unless that is on its way already. It is one of a call to the site's own origin that carried the visitor's own cookie and no other credential: not of a call as another account, not of one with an `authorization` or an API key beside the cookie, as the session may be of the account that key names, and not of another site. A header that is not in [the list](server.md#the-rule) is not seen: a service that signs in by another name needs `credentials: 'omit'`. The answer of that page is then `private, no-store`, so that no cache gives the cookie to somebody else. It is on by default, because without it a visitor is signed out later and nothing says why. `torioki: { cookies: false }` in `nuxt.config` turns it off. The calls that the page still makes go with the cookie it came with.
- **For another account, such as a service with a token,** make a client from this one: `useClient().create({ headers: { authorization }, credentials: 'omit' })`. Its answers are kept apart from the visitor's and are not handed over with them. Without `credentials: 'omit'` the visitor's cookie goes along too. See [A call as somebody else](cache.md#a-call-as-somebody-else).
- **Where it runs is what Nuxt says**, not whether there is a `window`: a server that defines one is still a server.

A call to the app's own origin goes through `event.fetch` of Nuxt, so a server route answers it in the same process. For an API that the app holds in another way, such as a Hino app that is not a route, export `serverFetch` beside the client. It gets the request with the cookie, on the server only:

```ts no-check
// app/torioki.ts
export default createClient({ baseURL: '/api' })
export const serverFetch = import.meta.server ? (request: Request) => hinoApp.fetch(request) : undefined
```

A client with a `fetch` of its own keeps it for other origins.

An answer of a call with headers other than `accept`, a `scope` or a `key` of its own is [not handed over](server-rendering.md#what-is-handed-over-and-what-is-not), so it is not in the HTML, and the browser asks for it.

## A call of your own

`useClient()` in a `setup` gives the client of the request. Use it for a call outside a query on a server, such as in `useAsyncData`, so that the visitor's cookie goes with it:

```ts no-check
const client = useClient()
const { data } = await useAsyncData('me', () => client<Visitor>('/api/me'))
```

## A route that calls a model

A route of Nitro (h3 1) gives its request no `signal`, and goes on reading an answer that nobody takes. So a route that streams from a model keeps the model, and its bill, going after the reader has left. Make the signal from the response, and give it to the call:

```ts no-check
export default defineEventHandler(async (event) => {
  const left = new AbortController()
  event.node.res.once('close', () => {
    if (!event.node.res.writableFinished) left.abort()
  })
  return model.fetch('/v1/chat/completions', {
    method: 'POST',
    body: { ...(await readBody(event)), stream: true },
    signal: left.signal,
  })
})
```

