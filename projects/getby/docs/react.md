# React

`useQuery()` from `getby.js/react` makes a call a part of a component. It needs React 18 or later, and is tested with React 19.

```tsx file=Todos.tsx
import { useState } from 'react'
import { useQuery } from 'getby.js/react'

export function Todos() {
  const [status, setStatus] = useState('all')
  const todos = useQuery<Todo[]>(api, { url: '/todos', query: { status } }, { staleTime: 5000, keepPrevious: true })

  return (
    <>
      <button onClick={() => setStatus('open')}>Open only</button>
      {todos.error ? <p role="alert">Failed to load</p> : null}
      <ul>
        {(todos.current ?? []).map((todo) => (
          <li key={todo.id}>{todo.title}</li>
        ))}
        {todos.current?.length ? null : <li>{todos.loading ? 'Loading' : 'Nothing yet'}</li>}
      </ul>
    </>
  )
}
```

`api` is the client of the app, which a module exports. In a browser there is no provider. A page that a server renders needs one: see [On a server](#on-a-server).

The [example](https://github.com/pavlovt/getby/tree/main/examples/react) is a whole app, in `StrictMode`.

## The source

The second argument says what to fetch. It is a value, given at each render: a URL, an object with `url` and the options of a call, or `null`, `undefined` or `false` for "do not fetch yet".

```tsx
function Profile({ id }: { id: number | null }) {
  const user = useQuery<User>(api, id ? `/users/${id}` : null)
  return <h1>{user.current?.name}</h1>
}
```

**Equal values are one source.** An object that is written in the component is another object at each render, and still the same source, so it needs no `useMemo`. When the value says something else, the query loads the new URL.

**It has to say the same while the state is the same.** A source that has `Date.now()` in it asks up to 100 times and then stops, with a `TypeError` in `error`. An `AbortSignal`, a `Blob` or an instance of a class counts as itself: make it once, with `useState` or `useMemo`. A component that makes a new one at each render turns the query off, with a `TypeError` in `error`: at the third render in a row with another one. The query has a signal of its own, so you do not need to give one. A function in a source, such as a hook, does not count.

The cache options beside the source are a part of it: with another `scope` it is another query.

## What it gives

| | |
|---|---|
| `current` | the data, or `initial` |
| `loading` | a request runs or is about to |
| `error` | what the last request threw. The data of this source stays; one of the source before, shown by `keepPrevious`, goes |
| `stale` | what is shown was old when it was taken (past its `staleTime`), was dropped since, or is of the source before. It does not turn on by itself when the `staleTime` passes |
| `storedAt` | when the answer that is shown was stored, in milliseconds since 1970 |
| `refetch()` | makes a request now. It never rejects: a failure is in `error` |
| `invalidate()` | drops this path with any query, so every page and filter of the list |
| `set(value)` | writes the cache, and every query of this URL shows it |
| `change(value, write)` | shows the value now and runs the write. See [Show a write before it is done](#show-a-write-before-it-is-done) |
| `load()` | fetches now unless a fresh answer is kept, and gives the data. It never rejects |
| `stop()` | from now on it hears no drop, asks for nothing and keeps what it shows. For [a page that deletes what it shows](invalidation.md#a-page-that-deletes-what-it-shows). `refetch()` or `load()` starts it again |
| `clear()` | shows `initial` at once, with no `error`, and asks again while it is read. For the data of a visitor who leaves: after `await api.invalidate()`, which alone goes on showing what is there |

The first five are the values of this render. The functions stay the same ones for as long as the component is shown, and so does the whole object while nothing in it changes, so both can be named in the dependencies of an effect.

## When it fetches

- **While the component is shown.** The request starts after the first render, and one that runs is stopped when the component goes.
- **When the source says something else.** The request that ran for the old one is stopped.
- **When its answer is dropped**, by a write, `api.invalidate` or `invalidate()`. The old data is shown until the new one is there.

An answer that is kept is shown at once, also a stale one, and then a new one is fetched behind it. Queries of one URL share their answer, and one request.

The client remembers the answers it has parsed. So a component that is shown later shows a known answer at its first render, and `initial` is never seen in between. What is remembered is [as old as the cache keeps it](cache.md#fresh-and-stale) at most, five minutes by default. For data that must not be shown old at all, see [Data that someone acts on](#data-that-someone-acts-on).

When a refetch brings the same data, `current` stays the same object.

So after a write there is nothing to do:

```ts
await api.post('/todos', { title: 'Write the guide' }) // every query of /todos loads again
```

## Data that someone acts on

A query shows what is kept before it has asked, and keeps the data when a request fails: `error` is set, and `current` is still the old answer. That is right for a list, and wrong beside a button that acts on what is shown, such as "Restore this version": the server may hold something else by now.

For such data, turn the cache off in the source, and let the button wait for the answer:

```ts
type Version = { text: string }

const version = useQuery<Version>(api, { url: `/versions/${id}`, cache: false })

const mayAct = () => version.current !== undefined && !version.loading && !version.error && !version.stale
```

- With `cache: false` nothing that is kept or remembered is shown: each time the source changes or comes back, `current` is `initial` until the server has answered. Without `keepPrevious`, which shows the answer of the source before, marked `stale`.
- While the source stays, the query still shows its answer during a `refetch()` and after one that failed. So the check of `loading`, `error` and `stale` is needed with any query.
- The answer is as old as the request. Where the server can change under the page, send what was shown with the write, such as a version number or an `ETag`, and let the server refuse.

## The options

| Option | Default | What it does |
|---|---|---|
| `initial` | `undefined` | What `current` is while there is no answer. |
| `keepPrevious` | `false` | While another page or filter loads, show the one before. When that load fails, `current` is `initial` beside the `error`. |
| `finish` | `false` | Let a request end and keep its answer when the last reader left, and keep what was shown for its `gcTime` [from then](cache.md#an-answer-that-outlives-its-reader). |
| `refetchOnFocus` | `false` | Fetch a stale answer again when the tab is shown or the network returns. |
| `refetchOnReconnect` | `false` | Fetch a stale answer again when the network returns, and not when the tab is shown. `refetchOnFocus` does both. |
| `refetchInterval` | none | Ask again this many milliseconds after the last answer. |
| `select` | none | Give `current` a part of the answer, or something made of it. |
| `max` | `50` | How many answers the query remembers by itself, for as long as the cache keeps them. The client remembers them for every query too. An answer that is not cached is not remembered. |

The [cache options](cache.md#the-options) `staleTime`, `gcTime`, `staleWhileRevalidate`, `staleIfError`, `tags`, `vary`, `scope` and `key` go beside them.

The options are read at each render, so a function among them may be written in the component and may use its state.

With `initial`, `current` is never `undefined`:

```tsx
function Count() {
  const list = useQuery(api, '/todos', { initial: [] as Todo[] })
  return <p>{list.current.length}</p>
}
```

`keepPrevious` holds while the URL, the query or the body changes. With another `scope` or header the old data may be another user's, so it is not shown.

`refetchInterval` asks again this long after the last answer or failure, and several queries of one address share the request. It asks only while the component and the page are shown. A function gets the data and can stop it. It also runs at each render, so one that reads state or props follows them:

```tsx
function Progress({ id }: { id: number }) {
  const job = useQuery<Job>(api, `/jobs/${id}`, {
    refetchInterval: (data) => (data?.status === 'done' ? false : 2000),
  })
  return <p>{job.current?.status}</p>
}
```

When a later render gives another time, it counts from when the wait began. `Infinity`, or more than a timer can hold (2 147 483 647), is no interval.

`select` makes what `current` is, and gives the same object while its result says the same. The cache keeps the whole answer, and `set` writes the whole one.

```tsx
function Open() {
  const open = useQuery(api, '/todos', { select: (todos: Todo[]) => todos.filter((todo) => !todo.done).length })
  return <p>{open.current} open</p>
}
```

With a client that [knows its API](openapi.md), the path of the source gives the type of the answer, and nothing is named.

## A render changes nothing

React may run a render and throw it away, and in `StrictMode` it runs each one twice. So `useQuery` only reads in a render: it gives what the source of that render shows, an answer that is known or `initial`, and starts nothing. After the render has stayed, in an effect, the query goes over to the source and loads it.

A render that is thrown away therefore stops no request and starts none. In `StrictMode` a component that is shown makes one request, not two.

## Write the value

`set` takes a value, or a function of the old one. One that gives `undefined` changes nothing.

```tsx
import type { Query } from 'getby.js/react'

function Clear({ todos }: { todos: Query<Todo[]> }) {
  return <button onClick={() => todos.set((old) => old?.filter((todo) => !todo.done))}>Clear</button>
}
```

## Show a write before it is done

`change(value, write)` shows `value` at once and runs `write`. When the write fails, what was saved last comes back, the path is fetched again, and the failure is thrown. Of two changes that run at once and both fail, neither value stays: the query goes back to the one before the first. After a drop that began while the write ran, such as the `api.invalidate()` of a sign-out, nothing is put back: the value that was not saved goes, and the query shows what the server says. When it succeeds, the write has dropped the path, and the query shows what the server has.

```tsx
import type { Query } from 'getby.js/react'

function Done({ todo, id }: { todo: Query<Todo>; id: number }) {
  const done = () =>
    todo.change(
      (old) => old && { ...old, done: true },
      () => api.patch(`/todos/${id}`, { done: true }),
    )
  return <button onClick={() => done().catch(() => {})}>Done</button>
}
```

## The state of a write

`useAction(api, write)` holds what a form needs to show:

```tsx
import { useState } from 'react'
import { useAction } from 'getby.js/react'

export function Add() {
  const [title, setTitle] = useState('')
  const add = useAction(api, (text: string) => api.post('/todos', { title: text }))

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault()
        void add.run(title)
      }}
    >
      <input value={title} onChange={(event) => setTitle(event.target.value)} />
      <button disabled={add.pending}>Add</button>
      {add.error ? <p role="alert">Not saved</p> : null}
    </form>
  )
}
```

A failure of `run` is in `error`, and it gives `undefined`: it does not reject. `run(input, { throw: true })` rejects with what this very run threw: use it where the caller must know how its own run ended, since `error` is of the run that was started last. `run` stays the same function, and runs the `write` of the last render. A run does not stop the one before it, and `pending` is true while any of them runs. The second argument of `write` is the client. `reset()` puts the `error` away, as for a message that is closed: a run that has not ended goes on, and its failure is not shown.

## An answer that comes in parts

`useStream(api, open, options)` is an action whose answer grows, such as the text of a model. `open` gets the input of `run` and a signal, and gives the parts: what [`readEvents` or `readLines`](streams.md) make of a call. `reduce` says what `current` becomes with each part:

```tsx
import { useState } from 'react'
import { readEvents } from 'getby.js'
import { useStream } from 'getby.js/react'

export function Chat() {
  const [message, setMessage] = useState('')
  const answer = useStream(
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

  return (
    <>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          void answer.run(message)
        }}
      >
        <input value={message} onChange={(event) => setMessage(event.target.value)} />
        {answer.pending ? (
          <button type="button" onClick={answer.stop}>
            Stop
          </button>
        ) : (
          <button>Ask</button>
        )}
      </form>
      <p>{answer.current}</p>
      {answer.error ? <p role="alert">The answer was cut</p> : null}
    </>
  )
}
```

`current` is what has come so far, `pending` is true until the stream ends, and a failure is in `error`, with what had come still in `current`. `run(input)` never rejects. It gives `{ end, value }`: `end` is `'done'` for a whole answer, `'stopped'` when the run was left before its end, and `'failed'`, with `error`, when it broke. `stop()` ends the request, and `reset()` also makes `current` `initial` again.

- **`run`, `stop` and `reset` stay the same functions**, and use the `open` and the `reduce` of the last render. `initial` is that of the first render.
- **A new `run` ends the one before**, and `current` starts at `initial` again. A part of an older run is never shown.
- **Give the signal to the call.** `stop()`, `reset()`, a new run and the component going abort it, and that is what closes the connection.
- **React renders once for the parts that one read of the network brought**, however many they are.
- **The messages of a conversation are your own state**, and only a whole answer is one of them: `const result = await answer.run(message)`, then `if (result.end === 'done')` add `result.value` to the list. A run that was stopped, replaced by a newer one or cut gives what had come, and says so. Read the failure there too: the `error` that a handler holds is that of the render it was made in.
- **A route says a failure in the middle with an event**, because its status went out with the headers: Hino's `@Sse()` sends one named `error`, with the problem as JSON, and ends the stream as any other. So `reduce` throws for it, as above: the run has failed, `error` has what was thrown, and `current` keeps what came. Without that the event is taken for a part.

[Calling a model](ai.md#a-stream-in-a-component) says what it does in each case.

## Signing out

Data on the screen follows the source. Give `null` when there is no user, and drop what is kept:

```ts
await api.invalidate()
```

## On a server

In Next.js, see [Next.js](next.md): it has the client of a request, and the provider and `<Hydrate>` below do the rest.

A client that a module exports serves every visitor of a server, so it must never render a page there: the next visitor would read it. `<GetbyProvider>` sees to that. Put it around the app, with the client of the app:

```tsx file=Root.tsx
import type { ReactNode } from 'react'
import { GetbyProvider } from 'getby.js/react'

export function Root({ children }: { children: ReactNode }) {
  return <GetbyProvider client={api}>{children}</GetbyProvider>
}
```

- **In a browser** it gives the components `api` itself.
- **On a server** it gives each render a client of its own, with the options of `api` and nothing of what `api` keeps.
- **`useQuery(api, …)` and `useAction(api, …)` below it use that client**, so a component is written once, with the client of the module, for both places.
- **`useClient()`** gives that client, for a call that a component makes by itself. `useClient<paths>()` types it by an OpenAPI document.

Without a provider nothing is shared either: on a server a query with the client of a module shows `initial`, because such a client [remembers nothing](server-rendering.md#one-visitors-data). The HTML then has no data.

A read on a server never starts a request. So the server awaits the calls of the page first, with a client of the request, and hands the answers over. `<Hydrate>` gives them to the client of the provider, on the server and in the browser, before the components below it are rendered:

```tsx file=server.tsx
import type { ReactNode } from 'react'
import { renderToString } from 'react-dom/server'
import { createClient } from 'getby.js'
import { Hydrate, GetbyProvider } from 'getby.js/react'

export async function render(request: Request, app: ReactNode) {
  // The client of this request: the site's origin, and the visitor's cookie. The origin is from your settings,
  // not from the request: its `Host` is the visitor's word, and the cookie would go where it says.
  const origin = 'https://example.com'
  const own = createClient({
    baseURL: origin,
    // The cookie goes to the site itself and nowhere else, so it is not a header of the client.
    fetch: (asked, init) => {
      if (new URL(asked.url).origin === origin) asked.headers.set('cookie', request.headers.get('cookie') ?? '')
      return fetch(asked, init)
    },
    cache: { shared: false },
  })
  await Promise.allSettled([own('/api/todos'), own('/api/me')])
  const answers = own.dehydrate()

  const html = renderToString(
    <GetbyProvider client={api}>
      <Hydrate data={answers}>{app}</Hydrate>
    </GetbyProvider>,
  )
  // Put `answers` in the page as JSON, with `<` escaped (see below): the browser renders the same tree with them.
  return { html, answers }
}
```

```tsx file=browser.tsx
import type { ReactNode } from 'react'
import { hydrateRoot } from 'react-dom/client'
import { Hydrate, GetbyProvider } from 'getby.js/react'

export function start(root: Element, app: ReactNode) {
  hydrateRoot(
    root,
    <GetbyProvider client={api}>
      <Hydrate data={answers}>{app}</Hydrate>
    </GetbyProvider>,
  )
}
```

The HTML has the data, the browser shows the same at its first render, and for answers that the server fetched in the last minute it asks for nothing while it takes the page over. Write the call on the server as the query has it: a call is known by its URL, its query and its body. An answer of a call with headers other than `accept`, or a `scope` of its own, is not handed over, and an old answer or one from before a drop is [asked for again or not taken](server-rendering.md#an-answer-of-the-server-is-fresh-for-a-moment). See [Server rendering](server-rendering.md).

- **In a `<script>`, escape `<`.** `JSON.stringify` leaves `</script>` as it is, so a text that your API answers could end the script and start one of its own. Write `JSON.stringify(answers).replace(/</g, '\\u003c')`. A `<script type="application/json">` needs the same.
- **`data` is one object** for the answers of a page. A new object literal at each render gives them again each time.
- **`<Hydrate>` can be anywhere below the provider**, and more than once: around a page, with the answers of that page. Given newer answers later, the queries that are shown take them.
- **`baseURL` of the provider** is the origin of the site, for a client with relative URLs and a component that makes a call by itself during the render on a server. A query needs none: it asks for nothing there.
- **With more than one client**, put a provider around the app for each, and say whose the answers are: `<Hydrate data={answers} client={other}>`.

`getby.js/react` is marked `'use client'`, so in Next.js its components can be rendered by a Server Component.
