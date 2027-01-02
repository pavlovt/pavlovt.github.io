# re-runes

[re-runes](https://pavlovt.github.io/projects/re-runes/) brings Svelte's runes to React, Vue and Angular. getby has `query`, `action` and `stream` for its rune files, with an entry for each framework, and it is what sends the calls of a [`resource`](#resource-bound-to-the-client) and tells it when an answer is old.

## query, action and stream

| Framework | Import from | With |
|---|---|---|
| React 19 | `getby.js/re-runes/react` | `@re-runes/react` 0.20 or later |
| Vue | `getby.js/re-runes/vue` | `@re-runes/vue` 0.20 or later |
| Angular | `getby.js/re-runes/angular` | `@re-runes/angular` 0.20 or later |

They are the `query`, `action` and `stream` of [`getby.js/svelte`](svelte.md). Name the client once, in a file of the app: `bind(api)` gives the three for that client, and a [`resource`](#resource-bound-to-the-client).

```ts file=api.ts
import { createClient } from 'getby.js'
import { bind } from 'getby.js/re-runes/react'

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

In Vue and Angular the rune file is the same, with `@re-runes/vue` and `getby.js/re-runes/vue`, or `@re-runes/angular` and `getby.js/re-runes/angular`. [`examples/re-runes`](https://github.com/pavlovt/getby/tree/v0.34.0/examples/re-runes) has all three.

### One rune file for three frameworks

A rune file that React, Vue and Angular share cannot name one of them. It imports from `getby.js/re-runes`, and its runes from `@re-runes/core/runes`:

```ts file=api.ts
import { createClient } from 'getby.js'
import { bind } from 'getby.js/re-runes'

export const api = createClient({ baseURL: '/api' })
export const { query, action, stream, resource } = bind(api)
```

```ts file=todos.rune.ts
import { $state } from '@re-runes/core/runes'
import { action, api, query } from './api.ts'

export const filter = $state({ done: false })

export const todos = query<Todo[]>(() => ({ url: '/todos', query: { done: filter.done } }))

export const add = action(async (title: string) => {
  await api.post('/todos', { title })
})
```

- **It needs `@re-runes/*` 0.19 or later**: `@re-runes/core`, and the package of the app's framework with its plugin, or the builder of Angular. That reads `getby.js/re-runes` as `getby.js/re-runes/react`, `/vue` or `/angular` in every file of the app that it processes. The three entries themselves need 0.17, as above.
- **Without the plugin, or with an older one, the first call throws**: `getby: bind of getby.js/re-runes ran in a file that was not compiled`, and the message says what to set up. The plugin leaves out what is in `node_modules`, so the shared files are source of the app or of its workspace.
- **The types are the same in all three**, and `getby.js/re-runes` has those. What differs is when a query or a stream stops and what `loading` says before anything reads it, as [Where to make a query](#where-to-make-a-query) and [An answer that comes in parts](#an-answer-that-comes-in-parts) say. A shared file relies on neither.

### With the client in each call

Each of the three also takes the client as its first argument, which is what `bind` does for you. Use it for a client that is made later than the file, such as one of a test, or where two clients meet in one file:

```ts
import { query } from 'getby.js/re-runes/react'

export const todos = query<Todo[]>(api, () => '/todos')
```

- A client that knows its API ([OpenAPI](openapi.md)) gives the type of an answer by its path in both forms. With `bind`, a type that is named (`query<Todo[]>(…)`) is refused for such a client, as it is with the client in the call.
- An app with two clients binds each, and names what it takes: `const { query: adminQuery } = bind(admin)`.
- The write of an `action` gets the client as its second argument: `action((title: string, api) => api.post('/todos', { title }))`.

### An answer that comes in parts

`stream` is [the one of Svelte](svelte.md#an-answer-that-comes-in-parts), in a rune file:

```ts file=chat.rune.ts
import { readEvents } from 'getby.js'
import { stream } from 'getby.js/re-runes/react'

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
import { query } from 'getby.js/re-runes/react'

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

For answers in the HTML of the server use the framework's own entry: [`getby.js/react`](react.md) and [`getby.js/next`](next.md), [`getby.js/vue`](vue.md) and [`getby.js/nuxt`](nuxt.md), or [`getby.js/angular`](angular.md).

## resource, bound to the client

`bind(api)` also gives `resource`: the [`resource` of re-runes](https://pavlovt.github.io/projects/re-runes/docs/resource/), with getby under it. The source gives the call, and there is no fetcher.

```ts no-check
// api.ts
export const { query, action, stream, resource } = bind(api)
```

```ts no-check
// todos.rune.ts
import { $state } from '@re-runes/react'
import { action, api, resource } from './api.ts'

export const filter = $state({ done: false })

export const todos = resource<Todo[]>(() => ({ url: '/todos', query: { done: filter.done } }), { initial: [] })

// The POST drops `/todos`, and `todos` hears it: no `refetch()` and no `invalidate()` here.
export const add = action(async (title: string) => {
  await api.post('/todos', { title })
})
```

It is a resource in every way: `current`, `loading`, `error`, `set()`, `update()`, `begin()`, `for`, `when`, `keepPrevious`, groups, and `load()` with `dehydrate()`. What getby adds:

- **A write through the client is shown.** `api.post('/todos', …)` drops `/todos` and what is below it, as [for every call](invalidation.md), and a resource that keeps an answer with one of those tags asks again. So does `api.invalidate()`, and a drop that came from another tab.
- **An answer that is stored is shown.** What `api.set('/todos', next)`, a query or another call stores for a call that a resource shows, the resource shows too, with no request. So it is for a call whose answer it keeps and does not show now, and for a resource that nothing reads: its next reader begins with what was stored. `api.set` while the resource asks for that call is kept too: the answer that is on its way is from before it, and is not shown.
- **A drop that nobody heard is not lost.** A resource hears a drop while something reads it. The next reader finds that a drop was missed, and the answers are asked for again. With a re-runes later than 0.20.1 only the answers that were dropped are (for `pages`, every list that is kept, when one of its pages was), and `loading` is `true` from the first render. With an earlier one all that the resource keeps are, and the first render has the old answer with `loading: false`.
- **One store says what is fresh.** Give `staleTime` to the call, where getby reads it: `{ url: '/todos', cache: { staleTime: 60_000 } }`. A source value that comes back is then answered from getby's cache, with no request. Leave the `staleTime` of the resource itself at `0`. `refetch()` and `invalidate()` ask the server all the same, and what you wrote with `set()` or `update()` is not undone by an older answer of that cache: the next request for the call goes to the server, unless that cache has the same answer, as after `api.set` with it.
- **What was dropped can be forgotten.** A resource that nothing reads keeps its answer after a drop, and its next reader begins with it: what was deleted is seen until the new answer is here. With `bind(api, { resource: { forgetDropped: true } })` it forgets what the drop named, and the next reader begins with `initial`, as `useQuery` and a `query` that is made anew do. See [Forgetting what was dropped](#forgetting-what-was-dropped).
- **The rest of the client**: parsing, errors with a `status`, retries, time limits, requests that are shared, and a cache that survives a reload when the client has one.

The options are in two places. What belongs to the call is in the call, as a query takes it: `query`, `headers`, `cache`, `retry`, `timeout`. What belongs to the resource is its second argument: `initial`, `keepPrevious`, `when`, `groups`, `max`, `refetchOnFocus`, `name`, `hydrate`.

**What an answer depends on belongs in the call.** A resource keeps its answers by the call alone. A header that the client adds by itself is not part of it, also one that `cache.vary` names: getby keeps an answer for each value, but a resource that already has one, as a resource of a module or of `keyed` has, shows it and asks for nothing. So a token that says whose answer it is goes in the `headers` of the call, read from `$state`, so that the resource follows it. When the visitor changes, call `clear()` too.

### Forgetting what was dropped

```ts no-check
export const { query, action, stream, resource, pages } = bind(api, {
  resource: { forgetDropped: true, refetchOnReconnect: true },
})
```

These are options of `bind`, for every `resource` and `pages` that it gives.

`refetchInterval` is an option of each resource, from re-runes 0.22: `resource(() => '/jobs', { refetchInterval: 5000 })`. It asks the server whatever the `staleTime` of the call is, once for all who read it, not while the tab is hidden, and not while a request still runs.

`forgetDropped`:

- While something reads the resource, a drop changes nothing of what is shown: the old answer stays until the new one is here. When the last reader leaves before that, the old one is forgotten then.
- Only what the drop named goes. The other answers are shown to the next reader at once. They are asked for again then, from getby's cache while the `staleTime` of their call holds, also where the `staleTime` of the resource has not ended.
- A list of `pages` goes as a whole, when one of its pages was dropped.
- An answer that came with `hydrate`, or was written with `set()`, and that no request has confirmed goes with any drop: where it is kept is not known yet.
- A write that `begin()` has started is refused once the resource has forgotten something, as after `clear()`: its `set()` gives `false`.
- In Vue and Angular a resource of a module is read for ever from its first read, so it forgets only before that.

`refetchOnReconnect` asks again when the network returns and the answer is stale or the last request failed, and not when the tab is shown. The resource's own `refetchOnFocus` does both.

`finish` lets a request end, and getby's cache keep its answer, also when nothing waits for it any more: the last reader left, or the source gives another call. Without it the request is aborted, and a page that was left early and is opened again asks twice. `refetch()`, `clear()` and a drop end the request all the same, and a call with `cache: false` is always aborted. A fetcher goes on as a whole, so there the calls that are not cached end too.

### A list that grows: pages

`bind(api)` also gives `pages`: the [`pages` of re-runes](https://pavlovt.github.io/projects/re-runes/docs/resource/), for a list that shows more as you scroll. `next` gives the call of the page after the last one, or `undefined` at the end. It is given the last page, the first call, and the pages so far.

```ts file=feed.rune.ts
import { bind, type ResourceCall } from 'getby.js/re-runes/react'
import { api } from './api.ts'

const { pages } = bind(api)

interface TodoPage {
  items: Todo[]
  nextCursor?: string
}

export const feed = pages<TodoPage>(() => ({ url: '/todos/feed', query: { limit: 20 } }), {
  next: (last, first): ResourceCall | undefined => {
    if (!last.nextCursor) return undefined
    const call = typeof first === 'string' ? { url: first } : first
    return { ...call, query: { ...call.query, cursor: last.nextCursor } }
  },
})
```

`feed.current` is the pages so far, `feed.more()` asks for the next, `feed.hasMore` says whether there is one, and `feed.loadingMore` that it is on its way. With `all: true` every request reads to the end. In a file of the app, name it with the others: `export const { query, action, stream, resource, pages } = bind(api)`.

- **Each page is a call of its own** in getby, with its own key and tags. A call that is a `POST` with the cursor in its body needs `cache: true` or cache options to be kept, as every `POST` does.
- **A drop of one page has every page that is shown asked for again**, in order, since the cursor of a page comes from the one before it. The pages that were not dropped come from getby's cache while the `staleTime` of their call holds.
- **An answer that is stored for one page** by `api.set`, a query or another list takes the place of that page, with no request. Not while the whole list is asked for again and that page has already come: the list is then shown as it was read, until the page is next asked for.
- **On a server** it is as [the resource](#a-resource-on-a-server): with a client that visitors share, `load()` gives the first page (or all of them with `all`) to the one who asked, and nothing is kept.

For one resource or list for each id, wrap it in `keyed` of re-runes: `keyed((id: string) => resource<User>(() => `/users/${id}`))`.

**A list for what a component is given**, such as a filter in its props, is a member of `keyed` too, and in React `useKeepPrevious` of re-runes keeps the list of the filter before on the screen while the next one loads:

```tsx no-check
// feed.rune.ts
export const feeds = keyed((status: string) => pages<TodoPage>(() => ({ url: '/todos/feed', query: { status } }), { next }))

// Feed.tsx
export function Feed({ status }: { status: string }) {
  const feed = useKeepPrevious(feeds.of(status))
  return <List items={feed.current} faded={feed.previous} onEnd={() => feed.more()} />
}
```

**A write to all members of a `keyed`**, `for (const one of users.values()) one.update(…)`, reaches the members that it has now. One that was given up before (more than `max`) is not among them, and getby may still have its answer: while the `staleTime` of the call holds, the member that is made anew begins with that one, from before the write. Drop the calls instead, once the server has the change: `api.invalidate('/users')`, or a tag that they share. The members that are shown ask again, and so does one that is made anew. Or write with `api.set` where the calls are known.

### resource or query

| | `resource` | `query` |
|---|---|---|
| Its answers are kept | by the call, in the resource, and in getby's cache | in getby's cache only |
| A write of your own | `set()`, `update()`, `begin()` with `for`, groups | `set()`, and `change()` with a rollback |
| Only on its page | `when` | `stop()`, and `refetch()` or `load()` to go on |
| On a server | `load()`, `dehydrate()` and `hydrate` | the framework's own entry |
| Also has | `keepPrevious`, `max`, `refetchOnFocus`, `refetchInterval` (a number) | `stale`, `storedAt`, `select`, `refetchInterval` (also a function) |
| A client that knows its API | the type is named, or carried by the call | typed by the path |
| Two accounts in one tab | kept apart by you: `clear()` at sign-out | kept apart by the key of the cache, where it says whose the answer is: with a [`scope`](server.md#say-whose-it-is), `vary`, or the credential in the call |

Both hear a write. Take `resource` when you know re-runes' and want its writes and its server rendering, and `query` for the rest of the table.

For an app that uses both, with a Hino API and one set of rune files for React, Vue and Angular, see [re-runes and getby](https://pavlovt.github.io/projects/hino/docs/re-runes/) in Hino's docs: which reads are a `query`, and why one is a `resource`.

- **A call is plain data.** It is the key of its answer in the resource: a string for the URL, and objects, lists, strings, numbers and booleans beside it. A `URL` object, a `Headers` object, a function or a `signal` in a call throws where the source gives it, with a message that names the resource. Write `String(url)`, and headers as an object.
- **The type of an answer** is the one you name, `resource<Todo[]>(…)`, or the one that the call carries: a call of [Hino's client](hino.md), `resource(() => client.todos.list.request())`, is typed by its controller. A client that knows its API from [OpenAPI](openapi.md) does not give a resource the type by its path: name it, or use `query`.
- **A resource does not know who asked.** It keeps an answer by the call alone. When the user changes in a tab that stays open, call `clear()` on the resources of the old one, or put them in a `resourceGroup` and clear that: see [Data that belongs to a user](https://pavlovt.github.io/projects/re-runes/docs/resource/#data-that-belongs-to-a-user). A query needs none of it where the key says whose an answer is: with a `scope`, a header that `vary` names, or the credential in the `headers` of the call. A credential that the client adds by itself, in its own `headers`, is not in the key.
- **In React**, a component follows a bound resource wherever the file that made it is, from `@re-runes/react` 0.17: its plugin takes a file that imports `getby.js/re-runes/react` for a rune file. A `*.rune.ts` file is still where state belongs.
- **In Vue and Angular** a resource of a module is followed for ever from its first read, as a query is. It goes on listening, and asks again after a drop while no component shows it.

### A resource on a server

With the client of a module, which visitors share, a bound resource keeps nothing on a server: `load()` gives the answer to the one who asked, `current` stays `initial`, there is no `error`, and `dehydrate()` gives nothing, whatever is called on it: `set()`, `update()` and `refetch()` change nothing that is shown. A resource of a module would otherwise keep one visitor's answer for the next. A credential of the visitor belongs in the call, in its `headers`, as [on every server](server.md).

With a client of one visitor (`cache: { shared: false }`), made for the request with its resource, it is the resource of re-runes: `load()` keeps the answer, `dehydrate()` gives it to the page, and `hydrate` takes it in the browser. A resource with `hydrate` asks for nothing at its first read, and hears a write and `api.set` as any other.

### A read that is made of several calls

Give the bound `resource` a fetcher, where one answer is made of several calls. The source then gives any plain value, and the fetcher gets it, with `api` to ask with:

```ts file=board.rune.ts
import { bind } from 'getby.js/re-runes/react'
import { api } from './api.ts'

const { resource } = bind(api)

interface Card {
  id: number
  title: string
}

export const boardOf = (id: () => number) =>
  resource(
    () => id(),
    async (board, { api }) => {
      const [cards, members] = await Promise.all([
        api<Card[]>(`/boards/${board}/cards`),
        api<{ name: string }[]>(`/boards/${board}/members`),
      ])
      return { cards, members }
    },
    { tags: ['board'] },
  )
```

- **It hears what the calls inside hear.** What they read through the `api` that the fetcher gets is what the answer depends on, so `api.post('/boards/1/cards', …)` has the fetcher run again. The calls that were not dropped come from getby's cache while their `staleTime` holds. A call of another client, or of `fetch`, is not heard of.
- **`tags`** are more names to listen for, or a function of the value that gives them: `api.invalidate({ tags: ['board'] })` reaches the fetcher, and the calls inside, which are kept with these tags too. It is needed where a write names no path that was read.
- **The calls end with it.** `api` has the `signal` of the fetcher already. `{ signal }` is there for what does not go through `api`.
- **`refetch()`** and [`refetchInterval`](#resource-or-query) have every call inside ask the server.
- An answer that `api.set` stores for a call inside is not put in the place of its part: the fetcher is what makes the whole. Call `update()` of the resource, or `refetch()`.
- With a client that knows its API, name it: `async (board, { api }: FetcherContext<typeof client>) => …`.

### With the resource of re-runes


`resource` of re-runes, not bound, takes getby as its fetcher:

```ts no-check
export const todos = resource(
  () => filter.status,
  (status, { signal }) => api<Todo[]>('/todos', { query: { status }, signal }),
)
```

getby gives the parsing, the cache and the shared requests under it. This one does not hear a write: call its `refetch()` after one, or use the bound one above.
