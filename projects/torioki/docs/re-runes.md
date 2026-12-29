# re-runes

[re-runes](https://pavlovt.github.io/projects/re-runes/) brings Svelte's runes to React, Vue and Angular. torioki has `query`, `action` and `stream` for its rune files, with an entry for each framework, and it also works as the fetcher of `resource`.

## query, action and stream

| Framework | Import from | With |
|---|---|---|
| React 19 | `torioki/re-runes/react` | `@re-runes/react` 0.14 or later |
| Vue | `torioki/re-runes/vue` | `@re-runes/vue` 0.14 or later |
| Angular | `torioki/re-runes/angular` | `@re-runes/angular` 0.14 or later |

They are the `query`, `action` and `stream` of [`torioki/svelte`](svelte.md). Name the client once, in a file of the app: `bind(api)` gives the three for that client.

```ts file=api.ts
import { createClient } from 'torioki'
import { bind } from 'torioki/re-runes/react'

export const api = createClient({ baseURL: '/api' })
export const { query, action, stream } = bind(api)
```

A rune file calls them without the client. The source is a function, and it may read `$state`:

```ts file=todos.rune.ts
import { $state } from '@re-runes/react'
import { action, api, query } from './api.ts'

export const filter = $state({ done: false })

export const todos = query<Todo[]>(() => ({ url: '/todos', query: { done: filter.done } }))

export const add = action(async (title: string) => {
  await api.post('/todos', { title })
})
```

A component reads it. It renders again when the answer comes, when `filter.done` changes, and after a write:

```tsx no-check
import { add, filter, todos } from './todos.rune.ts'

export function Todos() {
  return (
    <>
      <button type="button" onClick={() => (filter.done = !filter.done)}>Done</button>
      <button type="button" onClick={() => add.run('Ship it')}>Add</button>
      {todos.loading && <p>Loading...</p>}
      <ul>{todos.current?.map((todo) => <li key={todo.id}>{todo.title}</li>)}</ul>
    </>
  )
}
```

In Vue and Angular the rune file is the same, with `@re-runes/vue` and `torioki/re-runes/vue`, or `@re-runes/angular` and `torioki/re-runes/angular`. [`examples/re-runes`](https://github.com/pavlovt/torioki/tree/v0.27.0/examples/re-runes) has all three.

### With the client in each call

Each of the three also takes the client as its first argument, which is what `bind` does for you. Use it for a client that is made later than the file, such as one of a test, or where two clients meet in one file:

```ts
import { query } from 'torioki/re-runes/react'

export const todos = query<Todo[]>(api, () => '/todos')
```

- A client that knows its API ([OpenAPI](openapi.md)) gives the type of an answer by its path in both forms. With `bind`, a type that is named (`query<Todo[]>(…)`) is refused for such a client, as it is with the client in the call.
- An app with two clients binds each, and names what it takes: `const { query: adminQuery } = bind(admin)`.
- The write of an `action` gets the client as its second argument: `action((title: string, api) => api.post('/todos', { title }))`.

### An answer that comes in parts

`stream` is [the one of Svelte](svelte.md#an-answer-that-comes-in-parts), in a rune file:

```ts file=chat.rune.ts
import { readEvents } from 'torioki'
import { stream } from 'torioki/re-runes/react'

export const answer = stream(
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

A component shows `answer.current`, and calls `answer.run(message)` and `answer.stop()`. `run()` never rejects, and says how the run ended: `{ end: 'done', value }` is a whole answer, `'stopped'` and `'failed'` give what had come.

In React the request is aborted when no component reads the stream any more, so a component that only awaits `run()` reads `pending` too, or calls `stop()` when it goes. In Vue and Angular a stream made in a component or a service ends with it, read or not; one that a rune file makes runs until it ends or is stopped, as its query is followed for ever.

### Where to make a query

Do not call `query()` in the body of a React component: each render would make another one. Make it in a `*.rune.ts` file, or for each component with `useFactory`:

```tsx
import { useFactory } from '@re-runes/react'
import { query } from 'torioki/re-runes/react'

export function User({ id }: { id: number }) {
  const user = useFactory(() => query<User>(api, () => `/users/${id}`))
  return <p>{user.current?.name}</p>
}
```

`useFactory` runs once, so the source above keeps the first `id`. Give the component `key={id}`, or keep the `id` in `$state`.

In React a component follows what it reads from an import of a rune file, or from what `useFactory` gave. A query that reaches it in another way is not followed.

- In React a query stops when the last component that reads it goes.
- In Vue and Angular a query that was made in a component stops with that component. One that was made at module level is followed for ever from its first read: it fetches again after a drop, and its `refetchInterval` goes on, also while no component shows it.
- In React `loading` is also `true` for a query that nothing follows yet, has a source and nothing to show: a component reads it before anything listens. So a read in an event handler of a query that no component shows says `true`, although nothing is asked.

### On a server

These entries are for the browser. On a server, which is where re-runes follows nothing (there is no `document`), a query asks for nothing by itself and shows what a browser shows at its first read, before it has asked: `current` is `initial`, `error` is nothing, and `loading` is `true` while the source is on. That is the same in React, Vue and Angular, so the HTML of a server is what the browser takes over.

A query keeps nothing there, whatever is called on it. `load()` and `refetch()` still fetch, and `set()` and `change()` still write the cache, but `current`, `error` and `loading` stay as they are. With the client of a module, `load()` gives the answer to the one who asked, and each visitor who calls it gets an answer of their own. An action of a module keeps no `error` there, and is not `pending`.

For answers in the HTML of the server use the framework's own entry: [`torioki/react`](react.md) and [`torioki/next`](next.md), [`torioki/vue`](vue.md) and [`torioki/nuxt`](nuxt.md), or [`torioki/angular`](angular.md).

## With resource

torioki also works as the fetcher of `resource`:

```ts no-check
export const todos = resource(
  () => filter.status,
  (status, { signal }) => api<Todo[]>('/todos', { query: { status }, signal }),
)
```

`resource` gives `current`, `loading` and `error`, and torioki gives the parsing, the cache and the shared requests under it. [Its guide](https://pavlovt.github.io/projects/re-runes/docs/resource/) has the details.

A write drops the answers that torioki keeps, but `resource` does not hear of it. Call its `refetch()` after a write. A query of torioki does hear of it.
