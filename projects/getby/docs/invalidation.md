# Dropping and writing answers

Most of the time you do nothing: a write drops the answers it made old.

## What a write drops

After a successful `POST`, `PUT`, `PATCH` or `DELETE`, two things are dropped:

- the answers at the path of the write, and everything below it;
- the answers of its parent path, with any query.

A `POST` whose call asks for the cache (`cache: true`, or cache options) is a read: it drops only what [`invalidates`](#what-a-write-drops) names, also when its answer could not be kept. Only a `POST`: any other write drops as above, whatever its call says of the cache.

| Write | What is dropped |
|---|---|
| `POST /users` | `/users`, `/users?page=2`, `/users/7`, `/users/7/orders` |
| `PATCH /users/7` | `/users/7`, `/users/7/orders`, and the lists `/users` and `/users?page=2` |

The drop is done before the call gives you its answer, so a read after it is a new one.

When a write changes something else, name it. `invalidates` then replaces the rule:

```ts
await api.post('/orders', { item: 7 }, { invalidates: ['/orders', '/stock', { tags: ['reports'] }] })
await api.post('/analytics', { page: '/' }, { invalidates: false }) // drops nothing
```

Where most writes change answers at other paths, as when a run that starts at `/projects/1/flows/2/runs` shows in `/projects/1` and in `/groups`, give the list to the client. Every write of it then drops that, and a call can still name its own:

```ts
const dashboard = createClient({ baseURL: '/api', invalidates: ['/'] })
```

A path in the list is joined to the `baseURL`, so `'/'` is everything at and below `/api`: every write drops every answer of that API, and what is shown is asked for again. That is right for an app with few writes and many answers that depend on each other. Name the paths, or [tags](#tags), where it asks for too much.

## Writing the answer of a write

The drop comes before the call gives you its answer. So what you write by hand after it, such as the new todo into a list, meets a request for that list which is on its way already. Give the write an `update` instead. It gets the parsed answer before the drop, and the drop leaves what it has written:

```ts
await api.post<Todo>('/todos', { title: 'Buy milk' }, {
  update: async (todo) => {
    const kept = await api.peek<Todo[]>('/todos')
    if (kept) await api.set('/todos', [...kept.data, todo])
  },
})
```

Nobody asks for `/todos` then, and `/todos?page=2`, which was not written, is dropped as ever. With a [bound resource](re-runes.md) it is `update: (todo) => list.update((all) => [...all, todo])`.

- The call waits for the function. It runs for a write that went well, also with `invalidates: false`, and not for a read.
- If it throws, the error is in the console, everything is dropped as without it, and the call still gives its answer.
- While two such functions of one client run at the same time, getby cannot tell which of them wrote what. What was written by hand then is dropped with the rest: one request more, and the data is right. So keep the function short.
- Another tab, and another server of a shared store, drops all that the write names.

## A page that deletes what it shows

After `api.delete('/tasks/7')` the answers at `/tasks/7` and below it are forgotten, and nobody who shows them asks again: the server would answer with a `404`, just before the page leads elsewhere. The lists above it are asked for again. Who reads `/tasks/7` next asks the server.

An address that goes on existing after a `DELETE`, such as `/cart`, is to be asked for. Name it:

```ts
await api.delete('/cart', { invalidates: ['/cart'] })
```

With a list of your own in `invalidates`, of the call or of the client, what it names is asked for again, also what was deleted. The same goes for a deletion that the server has only taken (`202`), and for other tabs. There, or where the page deletes its subject with a `POST`, stop its query first:

```ts no-check
const task = query(api, () => `/tasks/${id}`)

async function remove() {
  task.stop()
  try {
    await api.post(`/tasks/${id}/archive`)
  } catch (error) {
    task.refetch() // not done: the page goes on
    throw error
  }
  goto('/tasks')
}
```

After `stop()` the query hears no drop, asks for nothing and keeps what it shows, also when its source changes on the way to the next page. The drop is as ever, so the list and every other query load again. A source that turns to nothing does not do this: such a query [shows nothing](svelte.md#what-a-query-has).

A component that stays for another thing, such as a route whose `id` changes, calls `refetch()` or `load()` to go on.

## Dropping by hand

```ts
await api.invalidate('/users') // /users with any query, and everything below it
await api.invalidate({ exact: '/users' }) // /users with any query, and nothing below it
await api.invalidate({ tags: ['reports'] }) // what was stored with this name
await api.invalidate(['/users', '/teams']) // several
await api.invalidate() // everything this client stored
```

A string is a path, not a pattern: `'/users/*'` does not mean anything.

If the store fails, `invalidate` rejects, because the old answer may still be there.

A second argument is for a drop that an event of the server asks for: `api.invalidate('/todos', { writeId })` leaves out what a write of this client has dropped already, when `writeId` is the id of that write. See [a write of your own](streams.md#a-write-of-your-own).

## Tags

A tag is a name for answers that have no path in common:

```ts
await api('/reports/sales', { cache: { staleTime: 300_000, tags: ['reports'] } })
await api('/dashboard', { cache: { staleTime: 300_000, tags: ['reports'] } })

await api.invalidate({ tags: ['reports'] }) // both
```

A tag may be a list, for names that are below another. A drop of a list takes every answer whose list begins with it:

```ts
await api('/reports/sales', { cache: { staleTime: 300_000, tags: [['reports', 2026]] } })

await api.invalidate({ tags: [['reports', 2026]] }) // this year
await api.invalidate({ tags: [['reports']] }) // every year
```

- A list has texts, numbers and booleans, and `1` is not `'1'`.
- A text is only itself: `'reports'` and `['reports']` are two names, and a drop of one leaves the other. The same holds for a text that is written like a list, such as `'["reports"]'`.
- The answer is stored with a name for each list that its own begins with, so a store needs nothing new.
- An answer that is kept from before its call had the list has none of these names. The next call with the list asks again, and stores it with them.

## Looking without asking

`peek` gives what is kept, however old, and never makes a request:

```ts
const kept = await api.peek<User[]>('/users')
if (kept) console.log(kept.data, kept.stale, new Date(kept.storedAt))
```

## Writing an answer

`set` stores an answer as if the server had sent it. It gives `false`, and writes nothing, for a call that would not be cached.

```ts
await api.set('/users/7', { id: 7, name: 'Ada' })
```

Give `peek` and `set` the options that the call has, such as its `query` or `scope`: they are part of the key. The `onRequest` hooks run for both, as for a call. `set` takes the value as a call gives it: no `onResponse` hook runs on what it wrote.

A drop waits for the writes by hand that the same client began before it, so a drop right after `set` has the server asked also where `set` was not awaited. It waits for a second at most: a write that takes longer is not kept.

## Hearing of changes

```ts
const stop = api.subscribe((event) => {
  if (event.type === 'set') console.log('stored', event.url)
  else console.log('dropped', event.tags)
})
stop()
```

Events are heard by a client and by those made from it with `create()`, in one process. They do not go to other tabs or servers.

The `tags` of an event are names with the `namespace` of the client in front, which is `getby` unless you gave another:

| Tag | What was dropped |
|---|---|
| `getby` | everything |
| `getby:under:https://example.com/api/todos` | this address and what is below it |
| `getby:exact:https://example.com/api/todos` | this address alone, with any query |
| `getby:tag:todos` | what has `todos` in its `tags` |
| `getby:tag:~["todos",7]` | what has the list `['todos', 7]` in its `tags`, or one that begins with it |

The address is a whole one, with its origin. Those of a `set` event are all the names that the stored answer can be dropped by.

An `invalidate` event may have `except`: the names that [a write of the client](streams.md#a-write-of-your-own) or its event has dropped just before, after the same change. What has one of them was asked for again then, and a query does not ask for it a second time, unless that load failed. `tags` has all that the second drop names, also what the first took from the store already. A listener that looks only at `tags` drops more than it has to, and never too little.
