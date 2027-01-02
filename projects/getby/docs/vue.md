# Vue

`query()`, `action()` and `stream()` from `getby.js/vue` make calls reactive. It needs Vue 3.5 or later.

```ts
import { ref } from 'vue'
import { query } from 'getby.js/vue'

const status = ref('all')
const todos = query<Todo[]>(api, () => ({ url: '/todos', query: { status: status.value } }), {
  staleTime: 5000,
  keepPrevious: true,
})
```

```vue
<script setup lang="ts">
import { query } from 'getby.js/vue'
import { api } from './api'

const props = defineProps<{ id: number }>()
const todo = query<Todo>(api, () => `/todos/${props.id}`)
</script>

<template>
  <p v-if="todo.error">Failed to load</p>
  <h1 v-else-if="todo.current">{{ todo.current.title }}</h1>
  <p v-else>Loading</p>
</template>
```

## The source

The second argument is a function that gives what to fetch. It runs again when the refs or reactive state it reads change, and the query then loads the new URL. So write `status.value`, not `status`.

It gives a URL, an object with `url` and the options of a call, or `null`, `undefined` or `false` for "do not fetch yet". It has to give the same value while the state is the same, as [for Svelte](svelte.md#the-source).

## What a query has

The same as in [Svelte](svelte.md#what-a-query-has): `current`, `loading`, `error`, `stale`, `storedAt`, `refetch()`, `invalidate()`, `set(value)`, `change(value, write)`, `load()`, `stop()` and `clear()`. The options are the same too: `initial`, `keepPrevious`, `refetchOnFocus`, `refetchInterval`, `select`, `max` and the [cache options](cache.md#the-options).

**Read the properties where you use them**, such as `todos.current` in the template or in a `computed`. `const { current } = todos` copies the value of that moment, and it does not change. A query is not a `ref`, and `reactive()` leaves it as it is.

The data is what was parsed, not a reactive object: to change it, use `set` or `change`. A field that is changed by hand is not noticed, and it would change what the cache holds.

## When it fetches

- **When something reads it**: a template, a `computed` or a watcher of a component or of an [effect scope](https://vuejs.org/api/reactivity-advanced.html#effectscope). A query that nobody reads makes no request, and neither does a read in an event handler.
- **While a reader is there.** Also the component or scope that made the query counts, from the first read. When the last one is gone, the query stops and its request is aborted. A component that `<KeepAlive>` keeps and does not show is no reader: its query stops, and starts again when the component is shown. For a query that has to go on, make it in a store or in an effect scope of its own.
- **When the source gives something else**, or **when its answer is dropped** by a write.

A query made in a store of Pinia, or in an `effectScope`, lives as long as that scope.

## Make it in `setup`

Make a query in `setup`, in a composable that `setup` calls, or in an effect scope. That is what a query counts as its owner, and what a server waits for.

A query that a module makes, with a `computed` of it that the module makes too, is followed while a component shows the `computed`. But when the component that read it first goes and another still shows it, the query stops and starts again: a request that was running is asked again, and an answer that is not cached is loaded again. After the last such component goes, the query stops at its next change, so one more request may be made. A query made in `setup`, a composable or a store has none of this.

## The state of a write

```ts
import { ref } from 'vue'
import { action } from 'getby.js/vue'

const title = ref('')
const add = action(api, async (text: string) => {
  await api.post('/todos', { title: text })
  title.value = ''
})
```

`add.run(title.value)` does not reject: a failure is in `add.error`, and `add.pending` is true while a run has not ended. `run(input, { throw: true })` rejects with what this very run threw: use it where the caller must know how its own run ended, since `add.error` is of the run that was started last. The second argument of `write` is the client. `reset()` puts the `error` away, as for a message that is closed: a run that has not ended goes on, and its failure is not shown.

## An answer that comes in parts

`stream(api, open, options)` is an action whose answer grows, such as the text of a model. `open` gets the input of `run` and a signal, and gives the parts: what [`readEvents` or `readLines`](streams.md) make of a call. `reduce` says what `current` becomes with each part:

```ts
import { readEvents } from 'getby.js'
import { stream } from 'getby.js/vue'

const answer = stream(
  api,
  async (message: string, signal) =>
    readEvents(await api.post<ReadableStream<Uint8Array>>('/api/chat', { message }, { signal })),
  {
    initial: '',
    reduce: (text, event) => {
      // A failure in the middle comes as an event named `error`: the status was sent before it.
      if (event.event === 'error') throw new Error(JSON.parse(event.data).title)
      return text + JSON.parse(event.data).text
    },
  },
)
```

```vue
<template>
  <form @submit.prevent="answer.run(message)">
    <input v-model="message" />
    <button v-if="answer.pending" type="button" @click="answer.stop()">Stop</button>
    <button v-else>Ask</button>
  </form>
  <p>{{ answer.current }}</p>
  <p v-if="answer.error" role="alert">The answer was cut</p>
</template>
```

`answer.current` is what has come so far, `answer.pending` is true until the stream ends, and a failure is in `answer.error`, with what had come still in `current`. `run(input)` never rejects. It gives `{ end, value }`: `end` is `'done'` for a whole answer, `'stopped'` when the run was left before its end, and `'failed'`, with `error`, when it broke. `stop()` ends the request, and `reset()` also makes `current` `initial` again. A new `run` ends the one before, and none of its parts is shown.

- **The messages of a conversation are your own state**, and only a whole answer is one of them: `const result = await answer.run(message)`, then `if (result.end === 'done')` add `result.value` to the list. A run that was stopped, replaced by a newer one or cut gives what had come, and says so.
- **A route says a failure in the middle with an event**, because its status went out with the headers: Hino's `@Sse()` sends one named `error`, with the problem as JSON, and ends the stream as any other. So `reduce` throws for it, as above: the run has failed, `error` has what was thrown, and `current` keeps what came. Without that the event is taken for a part.

Make it in `setup`, as a query: its request is aborted when the component goes, also when nothing has read it, and not when `<KeepAlive>` only takes the component off the page. One that a module makes is aborted when the last component that reads it goes. Give the signal to the call: aborting it is what closes the connection. [Calling a model](ai.md#a-stream-in-a-component) says what it does in each case.

## Signing out

Data on the screen follows the source. Give `null` when there is no user, and drop what is kept:

```ts
await api.invalidate()
```

A part of the address of a page is the visitor's. Put it in a path with [`params`](calls.md#path-parameters), or check it first: `..` in it would call another route, with their cookies.

## On a server

A client that a module exports serves every visitor of a server, so the app that renders a page needs one of its own. `createGetby` makes it, for each app, which means for each request:

```ts no-check
// Where the app is made for a request. The origin is from your settings, not from the request.
const origin = 'https://example.com'
const app = createSSRApp(App)
const getby = createGetby({
  client: api,
  server: {
    baseURL: origin,
    // The visitor's cookie, to the site itself and nowhere else.
    fetch: (asked, init) => {
      if (new URL(asked.url).origin === origin) asked.headers.set('cookie', request.headers.cookie ?? '')
      return fetch(asked, init)
    },
  },
})
app.use(getby)

const html = await renderToString(app)
const answers = getby.client.dehydrate()
// Put `answers` in the page, with `<` written as `\u003c`.
```

- **A query made in `setup` is waited for**, with `onServerPrefetch`, and its answer is in the HTML. Not one whose source reads the answer of another query: that one shows `initial` on the server.
- **The HTML has only what is handed over.** An answer that is not cached, one of a call with headers other than `accept`, a `scope` or a `key` of its own, and a failure that may pass are [not in it](server-rendering.md#what-is-not-in-the-html): such a query renders `initial` with `loading` true, as the browser has it before it has asked. A failure with a status that stays, such as a `404`, is [handed over as that status](server-rendering.md#a-failure-is-handed-over-as-its-status), and the query has `error`.
- **`getby.status` is the status for the answer of the page**, after `renderToString`: that of a query that was refused with a status that stays, `503` for any other failure but a `401`, and nothing when no query failed. Set it on your answer: `response.statusCode = getby.status ?? 200`.
- **`onServer` says where the app runs**, for a server that defines `window` and `document` (jsdom, domino), which would be taken for a browser: `createGetby({ client: api, onServer: import.meta.env.SSR })` in Vite. Without it a server is where one of the two is missing. A render to a string that was taken for a browser throws, and says so.
- `server` holds what the client of this request gets besides: the origin when the client's `baseURL` is a path, and a `fetch` that adds the visitor's cookie or calls the API in the same process. It is used on a server only. `headers` there would go with every call, also to another origin, so a cookie does not belong in them.
- In the browser, give the answers to the client before the app is mounted. It then shows them at the first read and asks for nothing:

```ts no-check
const app = createSSRApp(App)
app.use(createGetby({ client: api }))
api.hydrate(window.__ANSWERS__)
app.mount('#app')
```

In a `setup`, `useClient()` gives the client of the plugin, for a call of your own, and `query()`, `action()` and `stream()` use it by themselves when they are given `api`. See [Server rendering](server-rendering.md) for what is handed over and what is not.

Without the plugin, a client that every visitor shares renders nothing but `initial`, with `loading` true, so no visitor's data can reach another through the HTML.
