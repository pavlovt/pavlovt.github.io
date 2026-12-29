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
import { readEvents } from 'torioki'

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
- Leaving the loop closes the connection.
- An abort is thrown as it is, at the next read: events that had already arrived are still given first, so check your signal where that matters. A connection that is lost on the way throws a `ToriokiError` of kind `'network'`.
- It also takes a `Response`, as `api.fetch` gives. A `Response` of `api.fetch` is not checked for an error status.

## Lines of JSON

`readLines` gives each line of `application/x-ndjson`, parsed. Empty lines are skipped:

```ts
import { readLines } from 'torioki'

const body = await api<ReadableStream<Uint8Array>>('/export')
for await (const todo of readLines<{ id: number; title: string }>(body)) {
  console.log(todo.title)
}
```

A second argument takes the place of `JSON.parse`, for dates or big numbers. It closes and throws as `readEvents` does.

## Follow changes

`followChanges` of `torioki/browser` listens to an event stream of the server, and drops what has changed, so that the queries of those paths load again, whoever made the change:

```ts
import { followChanges } from 'torioki/browser'

const stop = followChanges(api, '/changes', { drops: '/todos' })
```

`drops` is all that the feed speaks of, in any form [`invalidate`](invalidation.md) takes. Where one event says which part changed, `change` picks it:

```ts
import { followChanges } from 'torioki/browser'

followChanges(api, '/changes', {
  drops: '/projects',
  change: ({ data }) => `/projects/${JSON.parse(data).project}`,
})
```

`change` gives nothing for an event that drops nothing. When it throws, all of `drops` is dropped.

- **It comes back.** When the stream ends or is lost, or a request fails, it opens again after a wait that grows up to 30 seconds, or the wait the server asked for with `retry:`, and sends `Last-Event-ID`. A request that is refused, such as with a `401`, is logged once; a lost connection is not.
- **Your own write usually loads twice.** The write drops what it changed, and the event that the server then sends for it drops that again. torioki cannot tell which events come from your own writes. Where an event names the page that wrote, for example by an id that the write sends in a header, let `change` give nothing for it, but only when the write has already dropped all that the event would. Do not leave events out by user: another tab of the same user would keep the old answers.
- **A gap drops everything it speaks of.** An event may have been missed while it was away, so after every new connection all of `drops` is dropped. The first connection drops nothing: a change in the moment between a page's first answers and the feed opening is not seen.
- **`204` ends it**, as for an `EventSource`.
- **Only `text/event-stream` is followed.** Another answer, such as the page of an app at a wrong path, is logged and drops nothing; it is asked for again.
- **The call is one of the client**, so its `baseURL`, headers, hooks and cookies are sent. `request` adds options of the call, such as a header.
- **Where there is no page**, as on a server, it does nothing. A script reads the feed with `readEvents`.
- **Each tab that follows holds one connection.** Over HTTP/1.1 a browser has six to one server.

The function it gives stops it. In a component, give it back to whatever ends with the component:

```ts no-check
$effect(() => followChanges(api, '/changes', { drops: '/todos' })) // Svelte
useEffect(() => followChanges(api, '/changes', { drops: '/todos' }), []) // React
```

[`examples/live`](https://github.com/pavlovt/torioki/tree/v0.24.0/examples/live) is such a page.
