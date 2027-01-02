# Streams

An answer of `text/event-stream`, `application/x-ndjson` or `application/jsonl` may have no end, so a call gives its body as it comes, and nothing of it is kept:

```ts
const body = await api<ReadableStream<Uint8Array>>('/feed')
```

The time limit of a call ends with its headers. To end a stream, give the call a `signal` and abort it.

In a browser, give a feed that may be open twice, such as in two tabs, `cache: 'no-store'`: Firefox holds a second request for a URL back while the first one still streams. `followChanges` does it by itself.

## Events

`readEvents` reads an event stream, also the answer to a `POST`, which an `EventSource` cannot send:

```ts
import { readEvents } from 'getby.js'

const body = await api.post<ReadableStream<Uint8Array>>('/chat', { message: 'Hello' })
for await (const { event, data } of readEvents(body)) {
  if (data === '[DONE]') break
  console.log(event, data)
}
```

| Field | |
|---|---|
| `event` | the name, `message` when the server names none |
| `data` | the `data` lines, joined with a newline. Text: parse it yourself |
| `id` | the last id the server sent, if any |
| `retry` | the last wait the server asked for, in milliseconds, if any |

- Comments and events with no `data` are skipped.
- Leaving the loop closes the connection. So does `return()` on its iterator, also while it waits for the next part.
- An abort is thrown as it is, at the next read: events that had already arrived are still given first, so check your signal where that matters. A connection that is lost on the way throws a `GetbyError` of kind `'network'`.
- It also takes a `Response`, as `api.fetch` gives. A `Response` of `api.fetch` is not checked for an error status.

## Lines of JSON

`readLines` gives each line of `application/x-ndjson`, parsed. Empty lines are skipped:

```ts
import { readLines } from 'getby.js'

const body = await api<ReadableStream<Uint8Array>>('/export')
for await (const todo of readLines<{ id: number; title: string }>(body)) {
  console.log(todo.title)
}
```

A second argument takes the place of `JSON.parse`, for dates or big numbers. It closes and throws as `readEvents` does.

## Follow changes

`followChanges` of `getby.js/browser` listens to an event stream of the server, and drops what has changed, so that the queries of those paths load again, whoever made the change:

```ts
import { followChanges } from 'getby.js/browser'

const stop = followChanges(api, '/changes', { drops: '/todos' })
```

`drops` is all that the feed speaks of, in any form [`invalidate`](invalidation.md) takes. Where one event says which part changed, `change` picks it:

```ts
import { followChanges } from 'getby.js/browser'

followChanges(api, '/changes', {
  drops: '/projects',
  change: ({ data }) => `/projects/${JSON.parse(data).project}`,
})
```

`change` gives nothing for an event that drops nothing. When it throws, all of `drops` is dropped.

- **It comes back.** When the stream ends or is lost, or a request fails, it opens again after a wait that grows up to 30 seconds, or the wait the server asked for with `retry:`, and sends `Last-Event-ID`. A request that is refused, such as with a `401`, is logged once; a lost connection is not.
- **Your own write loads twice, unless its event says whose it is.** The write drops what it changed, and the event that the server then sends for it drops that again. [A write of your own](#a-write-of-your-own) has the way to one load. Do not leave events out by user in `change`: another tab of the same user would keep the old answers.
- **A gap drops everything it speaks of.** An event may have been missed while it was away, so after every new connection all of `drops` of all who follow is dropped. The first connection drops nothing: a change in the moment between a page's first answers and the feed opening is not seen.
- **`204` ends it**, as for an `EventSource`. What `dropAtEnd` asks for is dropped then, also when it is the first answer.
- **Only `text/event-stream` is followed.** Another answer, such as the page of an app at a wrong path, is logged and drops nothing; it is asked for again.
- **The call is one of the client**, so its `baseURL`, headers, hooks and cookies are sent. `request` adds options of the call, such as a header. Its `headers` may be a function: it is asked for each connection, so a token that was renewed is sent.
- **Where there is no page**, as on a server, it does nothing. A script reads the feed with `readEvents`.
- **Each tab that follows holds one connection.** Over HTTP/1.1 a browser has six to one server.

The function it gives stops it. In a component, give it back to whatever ends with the component:

```ts no-check
$effect(() => followChanges(api, '/changes', { drops: '/todos' })) // Svelte
useEffect(() => followChanges(api, '/changes', { drops: '/todos' }), []) // React
```

### Several pages on one feed

Calls of `followChanges` with the same client, URL and `request` share one stream, and one event is one drop, whatever each of them drops. So every page and component that needs a feed can follow it. Between two pages that follow the same feed it is worth keeping, and with nobody on it nothing says any more what changes:

```ts
import { followChanges } from 'getby.js/browser'

declare const id: string

const stop = followChanges(api, `/projects/${id}/changes`, {
  drops: [`/projects/${id}`, '/tasks'],
  linger: 1000,
  dropAtEnd: true,
})
```

- **`linger`** keeps the stream for that many milliseconds after it is stopped, so that a link from one page to the next opens no other. Until then the events are heard as before, so `change` and `writeId` of the page that left may still run. A page that follows the same `drops` takes over at once.
- **`dropAtEnd`** drops all of `drops` when nobody follows them any more. With it the answers of the feed can have a long `staleTime`: they are new while the feed is followed, and are asked for again when it was not.
- **Other options for the same feed are no other stream.** What the calls name for an event is dropped together. Where one of them reads the id of [a write](#a-write-of-your-own) from the event, it counts for all. Another `request`, or another client, is another stream, and so is one whose `request` has a function that is made anew for each call.
- **A page that comes while the stream is lost** makes it open at once, not at the end of the wait. The wait and the failures are the same for all.
- **When everything is dropped**, with `api.invalidate()` and no path as at [signing in or out](invalidation.md), the stream is opened again, as whoever is signed in then, without the `Last-Event-ID` of the one before. Pages that were leaving are forgotten.

[`examples/live`](https://github.com/pavlovt/getby/tree/v0.33.0/examples/live) is such a page.

## A write of your own

A write drops what it changed, and so does the event that the server sends for it: every query that is shown loads twice. For one load, the client gives each write an id, the server puts the id into the event, and `followChanges` reads it there:

```ts
import { createClient } from 'getby.js'
import { followChanges } from 'getby.js/browser'

const api = createClient({ baseURL: '/api', writeId: true })

followChanges(api, '/changes', {
  drops: '/todos',
  writeId: ({ data }) => JSON.parse(data).write,
})
```

With `writeId: true` a write carries the header `x-getby-write`, with an id of its own: 24 characters that nobody can guess, another for every write. `writeId: 'x-write'` names another header. The server copies the value into the event of that write, which is yours to write:

```ts no-check
app.post('/api/todos', async (c) => {
  const todo = await save(await c.req.json())
  changes.send({ changed: 'todos', write: c.req.header('x-getby-write') })
  return c.json(todo)
})
```

An event with the id of a write of this client leaves out what that write has dropped itself. The rest of what the event speaks of is dropped as ever, so nothing stays old:

- **Which requests carry the id.** A write: not a `GET` or a `HEAD`, not a `POST` that [asks for the cache](cache.md#a-post-that-reads), and not one with `invalidates: false`, which drops nothing. And only to the origin of the client's `baseURL`, or of the page where it has none: a header of your own makes a browser ask another origin first whether it may send it, and a server that does not allow it refuses the write. An API on another origin is named as the `baseURL`, and allows the header with `Access-Control-Allow-Headers`. `writeId: false` in the options of a call sends none.
- **A write through `api.fetch` has it too**, so one of a library that was given `api.fetch`, such as [Hino's typed client](hino.md).
- **The order does not matter.** Whichever comes first, the answer of the write or its event, drops all of its own. The other one leaves out what the first has dropped.
- **An event that speaks of more drops the rest.** A write to `/todos/7` drops that todo and the list, and its event may say that `/projects` changed too: the queries of the todo and of the list are not asked again, and those of the projects are. In the store too, what the first of the two has dropped and was asked for again stays. That is so with `memoryStore`, the default. Another store, such as `indexedDBStore` or one of Hino's, may drop such an answer with the rest: it is asked for when a page next needs it, not now.
- **In doubt, all is dropped.** An id that this client does not know, as in another tab of the same visitor or after a reload. A write that failed, ran out of time or was given up, also when the server did it. A write that was answered with `202`. A query whose load after the first of the two drops failed, also when it fails after the second. A second event with the id of one write, such as after a retry that the server took twice. An event that comes more than a minute after the answer of its write. A write that is not among the last 100.
- **What the server has to keep to.** It answers the write, and sends the event, when the change can be read, not before: the page asks at once at whichever comes first, and not again at the other. A write that is answered with `202` is taken and not done yet, so its id is forgotten and its event drops all. And an event has the id of a write only when it speaks of that write alone, once. An event that joins several changes has none.
- **A retry sends the same id**, and so does the call that is sent again after [a sign-in](errors.md#signing-in-again).
- **The id says nothing of the visitor**, and is not a secret: every page that follows the feed reads it in the event.

A stream that you read yourself, such as a WebSocket or the typed stream of a library, gives the id to `invalidate`:

```ts
declare const socket: WebSocket

socket.onmessage = (message) => {
  const { project, write } = JSON.parse(message.data)
  void api.invalidate(`/projects/${project}`, { writeId: write })
}
```

`syncTabs` does not carry the ids: a tab that hears the drop of another tab and also the event of the server loads more than once.
