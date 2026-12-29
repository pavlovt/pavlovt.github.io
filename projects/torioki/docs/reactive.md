# Another framework

`torioki/reactive` has `createQuery`. It makes `query` for a framework that has no entry here, from one function of that framework. `createAction` makes `action` from the same function. The entry for Svelte is all of this:

```ts
import { createSubscriber } from 'svelte/reactivity'
import { createQuery } from 'torioki/reactive'

export const query = createQuery(createSubscriber)
```

## The function it needs

```ts
import type { CreateSubscriber } from 'torioki/reactive'

const createSubscriber: CreateSubscriber = (start) => {
  // Give back a function. The query calls it wherever one of its values is read.
  // When the first reader comes, call `start(update)`, and keep what it returns.
  // Call `update()` to make the readers read again. A query calls it after each change.
  // When the last reader goes, call what `start` returned.
  return () => {}
}
```

The one above follows nothing, which is what a framework does on a server: a query made with it never starts a request by itself, and `load()` still works. While nothing follows it, a query of a client that is shared between visitors, as every client is outside a browser without `cache: { shared: false }`, [keeps nothing](server-rendering.md#one-visitors-data): `load()` gives the answer, and `current` and `error` stay as they were. An action keeps no `error` then.

A query keeps what it knows in plain variables. It never calls `update()` while a value is being read, because a framework refuses a change of state there.

A whole app made this way is in [`examples/vanilla`](https://github.com/pavlovt/torioki/tree/main/examples/vanilla).

## A framework with hooks

Where a component runs again as a whole, as in React and Preact, there is no state to follow: the source is a value of each render, and a render may be thrown away. `createHookQuery(api, source, options)` makes a query for that:

```ts
import { createHookQuery } from 'torioki/reactive'

const made = createHookQuery<Todo[]>(api, '/todos', { staleTime: 5000 })

// As `useSyncExternalStore` takes it. The query loads while somebody listens.
const stop = made.subscribe(() => {})
// In a render: what a source shows. It changes nothing, and is the same object while it says the same.
const { current, loading, error, stale, storedAt } = made.snapshot('/todos?page=2', { staleTime: 5000 })
// After the render has stayed, in an effect: go over to its source and options.
made.go('/todos?page=2', { staleTime: 5000 })
// The functions of a query, for the source it has gone over to.
await made.query.refetch()
stop()
```

`snapshot(source, options, false)` is what a server shows, where nothing will be loaded. `createHookAction(api, write)` gives `subscribe`, `snapshot()` and `run`. [`torioki/react`](react.md) is made of the two.

## The cases

`test/contract.ts` in the [repository](https://github.com/pavlovt/torioki/blob/main/test/contract.ts) holds the cases that the query of every entry passes. An entry gives it two things: state that the framework follows, and a query that is read as a component reads it.

`api.known`, `api.forget`, `api.onHydrate`, `api.where`, `api.drops` and `api.read` are what a query uses of the client.
