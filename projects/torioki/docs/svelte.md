# Svelte

`query()` from `torioki/svelte` makes a call reactive. It needs Svelte 5.7 or later.

```ts file=todos.svelte.ts
import { query } from 'torioki/svelte'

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

**It has to give the same value while the state is the same.** A source that has `Date.now()` in it asks without end. One that makes a new `AbortSignal` or `Blob` each time is turned off, with a `TypeError` in `error`. The query has a signal of its own, so you do not need to give one.

## What a query has

| | |
|---|---|
| `current` | the data, or `initial` |
| `loading` | a request runs or is about to |
| `error` | what the last request threw. The data stays |
| `refetch()` | makes a request now. It never rejects: a failure is in `error` |
| `invalidate()` | drops this path with any query, so every page and filter of the list |
| `set(value)` | writes the cache, and every query of this URL shows it |
| `load()` | fetches now unless a fresh answer is kept, and gives the data. Also on a server. It never rejects |

## When it fetches

- **When something reads it**, in a template, a `$derived` or an `$effect`. A query that nobody reads makes no request.
- **When the source gives something else.** The request that ran for the old one is stopped.
- **When its answer is dropped**, by a write, `api.invalidate` or `invalidate()`. The old data is shown until the new one is there.

An answer that is kept is shown at once, also a stale one, and then a new one is fetched behind it. Queries of one URL share their answer.

In a browser the client remembers the answers it has parsed. So a query that is made later, in another component or page, shows a known answer at its first read, and `initial` is never seen in between.

When a refetch brings the same data, `current` stays the same object.

So after a write there is nothing to do:

```ts
await api.post('/todos', { title: 'Write the guide' }) // every query of /todos loads again
```

## The options

| Option | Default | What it does |
|---|---|---|
| `initial` | `undefined` | What `current` is while there is no answer. |
| `keepPrevious` | `false` | While another page or filter loads, show the one before. |
| `refetchOnFocus` | `false` | Fetch a stale answer again when the tab is shown or the network returns. |
| `max` | `50` | How many answers the query remembers by itself. The client remembers them for every query too. |

The [cache options](cache.md#the-options) `staleTime`, `gcTime`, `staleWhileRevalidate`, `staleIfError`, `tags`, `vary`, `scope` and `key` go beside them.

With `initial`, `current` is never `undefined`:

```ts
const list = query(api, () => '/todos', { initial: [] as Todo[] })
list.current.length
```

`keepPrevious` holds while the URL, the query or the body changes. With another `scope` or header the old data may be another user's, so it is not shown.

## Signing out

Data on the screen follows the source. Give `null` when there is no user, and drop what is kept:

```ts
await api.invalidate()
```

## On the server

A read on a server never starts a request. `current` is what the client of the request knows, or `initial`.

So await the calls of the page before it is rendered, in SvelteKit in `load`, and hand the answers to the browser with `api.dehydrate()` and `api.hydrate()`. The page in the browser then shows them at its first read and asks for nothing. See [Server rendering](server-rendering.md).

The client that renders a page on a server has to be the request's own. A query in a module, as at the top of this page, is for the browser.
