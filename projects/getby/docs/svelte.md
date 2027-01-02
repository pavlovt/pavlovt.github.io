# Svelte

`query()` from `getby.js/svelte` makes a call reactive. It needs Svelte 5.7 or later.

```ts file=todos.svelte.ts
import { query } from 'getby.js/svelte'

export const filter = $state({ status: 'all' })

export const todos = query<Todo[]>(api, () => ({ url: '/todos', query: { status: filter.status } }), {
  staleTime: 5000,
  keepPrevious: true,
})
```

```svelte file=Todos.svelte
<script lang="ts">
  import { filter, todos } from './todos.svelte.js'
</script>

<button onclick={() => (filter.status = 'open')}>Open only</button>
{#if todos.error}<p role="alert">Failed to load</p>{/if}
{#each todos.current ?? [] as todo (todo.id)}
  <li>{todo.title}</li>
{:else}
  <li>{todos.loading ? 'Loading' : 'Nothing yet'}</li>
{/each}
```

It can be made in a module, as here, or in a component. There is no provider.

## The source

The second argument gives what to fetch. It runs again when the state it reads changes, and the query then loads the new URL.

```ts
const user = query<User>(api, () => (selected.id ? `/users/${selected.id}` : null))
```

It gives a URL, an object with `url` and the options of a call, or `null`, `undefined` or `false` for "do not fetch yet".

**It has to give the same value while the state is the same.** A source that has `Date.now()` in it asks up to 100 times and then stops, with a `TypeError` in `error`. One that makes a new `AbortSignal` or `Blob` each time is turned off, with a `TypeError` in `error`. The query has a signal of its own, so you do not need to give one.

## What a query has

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
| `load()` | fetches now unless a fresh answer is kept, and gives the data. Also on a server, where a query of a module [keeps nothing](server-rendering.md#one-visitors-data) of it. It never rejects |
| `stop()` | from now on it hears no drop, asks for nothing and keeps what it shows. For [a page that deletes what it shows](invalidation.md#a-page-that-deletes-what-it-shows). `refetch()` or `load()` starts it again |
| `clear()` | shows `initial` at once, with no `error`, and asks again while it is read. For the data of a visitor who leaves: after `await api.invalidate()`, which alone goes on showing what is there |

## When it fetches

- **When something reads it**, in a template, a `$derived` or an `$effect`. A query that nobody reads makes no request.
- **When the source gives something else.** The request that ran for the old one is stopped.
- **When its answer is dropped**, by a write, `api.invalidate` or `invalidate()`. The old data is shown until the new one is there.

An answer that is kept is shown at once, also a stale one, and then a new one is fetched behind it. Queries of one URL share their answer.

In a browser the client remembers the answers it has parsed. So a query that is made later, in another component or page, shows a known answer at its first read, and `initial` is never seen in between. What is remembered is [as old as the cache keeps it](cache.md#fresh-and-stale) at most, five minutes by default. For data that must not be shown old at all, see [Data that someone acts on](#data-that-someone-acts-on).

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

const version = query<Version>(api, () => ({ url: `/versions/${id}`, cache: false }))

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

With `initial`, `current` is never `undefined`:

```ts
const list = query(api, () => '/todos', { initial: [] as Todo[] })
list.current.length
```

`keepPrevious` holds while the URL, the query or the body changes. With another `scope` or header the old data may be another user's, so it is not shown.

## Ask again and again

`refetchInterval` asks again this long after the last answer or failure, and several queries of one address share the request, so a slow server is not asked twice at once. It asks only while the query is read and the page is shown, and catches up when the page is shown again. A function gets the data and can stop it. One that reads a value made from this same query, in place of its argument, needs a return type, `(): number | false => …`, or TypeScript cannot infer the types:

```ts
const job = query<Job>(api, () => `/jobs/${id}`, {
  refetchInterval: (data) => (data?.status === 'done' ? false : 2000),
})
```

The function runs after each answer or failure of the query, after a `set`, and when the page is shown again. It is not yet run again when other state that it reads changes: a query whose interval depends on something else, such as the data of another query, is started with `refetch()` in an `$effect` when that changes, and its answer then starts the wait.

`Infinity`, or more than a timer can hold (2 147 483 647), is no interval.

## A part of the answer

`select` makes what `current` is. It may read state, and it gives the same object while its result says the same. The cache keeps the whole answer, and `set` writes the whole one.

```ts
const open = query(api, () => '/todos', { select: (todos: Todo[]) => todos.filter((todo) => !todo.done).length })
```

## Write the value

`set` takes a value, or a function of the old one. One that gives `undefined` changes nothing.

```ts
await todos.set((old) => old?.filter((todo) => !todo.done))
```

## Show a write before it is done

`change(value, write)` shows `value` at once and runs `write`. When the write fails, what was saved last comes back, the path is fetched again, and the failure is thrown. Of two changes that run at once and both fail, neither value stays: the query goes back to the one before the first. After a drop that began while the write ran, such as the `api.invalidate()` of a sign-out, nothing is put back: the value that was not saved goes, and the query shows what the server says. When it succeeds, the write has dropped the path, and the query shows what the server has.

```ts
await todos.change(
  (old) => old?.map((todo) => (todo.id === id ? { ...todo, done: true } : todo)),
  () => api.patch(`/todos/${id}`, { done: true }),
)
```

## The state of a write

`action(api, write)` holds what a form needs to show:

```svelte
<script lang="ts">
  import { action } from 'getby.js/svelte'

  let title = $state('')
  const add = action(api, (title: string) => api.post('/todos', { title }))
</script>

<form onsubmit={(event) => (event.preventDefault(), add.run(title))}>
  <input bind:value={title} />
  <button disabled={add.pending}>Add</button>
  {#if add.error}<p role="alert">Not saved</p>{/if}
</form>
```

A failure of `run` is in `error`, and it gives `undefined`: it does not reject. `run(input, { throw: true })` rejects with what this very run threw: use it where the caller must know how its own run ended, since `error` is of the run that was started last. A run does not stop the one before it, and `pending` is true while any of them runs. The second argument of `write` is the client. `reset()` puts the `error` away, as for a message that is closed: a run that has not ended goes on, and its failure is not shown.

## An answer that comes in parts

`stream(api, open, options)` is an action whose answer grows, such as the text of a model. `open` gets the input of `run` and a signal, and gives the parts: what [`readEvents` or `readLines`](streams.md) make of a call. `reduce` says what `current` becomes with each part:

```svelte
<script lang="ts">
  import { readEvents } from 'getby.js'
  import { stream } from 'getby.js/svelte'

  let message = $state('')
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
</script>

<form onsubmit={(event) => (event.preventDefault(), answer.run(message))}>
  <input bind:value={message} />
  {#if answer.pending}
    <button type="button" onclick={answer.stop}>Stop</button>
  {:else}
    <button>Ask</button>
  {/if}
</form>
<p>{answer.current}</p>
{#if answer.error}<p role="alert">The answer was cut</p>{/if}
```

| | |
|---|---|
| `current` | what has come so far: `initial` before the first part. Without `reduce` it is the list of the parts |
| `pending` | true from `run()` until the stream ends, fails or is stopped |
| `error` | what the run that was started last threw. `current` keeps what had come |
| `run(input)` | opens a stream. It never rejects, and gives `{ end, value }`: `end` is `'done'`, `'stopped'`, or `'failed'` with `error` |
| `stop()` | ends the request. `current` stays |
| `reset()` | stops, and `current` is `initial` again, with no `error` |

- **A new `run` ends the one before**, and `current` starts at `initial` again. A part of an older run is never shown. The older `run()` resolves as `'stopped'`, with what it had.
- **Give the signal to the call.** `stop()`, `reset()`, a new run and leaving the page abort it, and that is what closes the connection.
- **It ends with the component that made it**, read or not, and when nothing reads it any more: the request is aborted. One that a module makes ends with its last reader, so a module that only awaits `run()` has to call `stop()` itself.
- **Nothing is tried again**, and nothing is kept: half an answer cannot be continued, and the answer is in this object only.
- **The messages of a conversation are your own state**, and only a whole answer is one of them: `const result = await answer.run(message)`, then `if (result.end === 'done')` add `result.value` to the list. A run that was stopped, replaced by a newer one or cut gives what had come, and says so.
- **A route says a failure in the middle with an event**, because its status went out with the headers: Hino's `@Sse()` sends one named `error`, with the problem as JSON, and ends the stream as any other. So `reduce` throws for it, as above: the run has failed, `error` has what was thrown, and `current` keeps what came. Without that the event is taken for a part.

[Calling a model](ai.md#a-stream-in-a-component) says what it does in each case.

## Signing out

Data on the screen follows the source. Give `null` when there is no user, and drop what is kept:

```ts
await api.invalidate()
```

## On the server

A read on a server never starts a request. `current` is what the client of the request knows, or `initial`.

So await the calls of the page before it is rendered, in SvelteKit in `load`, and hand the answers to the browser with `api.dehydrate()` and `api.hydrate()`. The page in the browser then shows them at its first read and, for answers that were just fetched, asks for nothing. See [Server rendering](server-rendering.md).

The client that renders a page on a server has to be the request's own. A query in a module, as at the top of this page, is for the browser.
