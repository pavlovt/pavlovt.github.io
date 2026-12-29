# Calling a model

torioki is a fetch client, not an AI SDK. Under a call to a language model, or under the SDK that makes it, it keeps an answer by the body of its request, shares equal requests, waits out a rate limit and limits the time. The [examples](https://github.com/pavlovt/torioki/tree/main/examples/ai) run against a model that is made up, with no key.

## A client for a model

```ts
const model = createClient({
  baseURL: 'https://api.openai.com/v1',
  headers: { authorization: `Bearer ${serviceKey}` },
  // A call to a model changes nothing on its server: it must not drop what is kept.
  invalidates: false,
})

type Completion = { choices: { message: { content: string } }[] }

const answer = await model.post<Completion>(
  '/chat/completions',
  { model: 'gpt-4.1-mini', messages: [{ role: 'user', content: 'What is a cache?' }] },
  { cache: { staleTime: 3_600_000, scope: 'service' } },
)
```

A `POST` is kept only when the call itself has cache options. Its key has the URL, the `scope` and a hash of the body: the model, the messages and the temperature are in it. Two equal calls at once make one request, and later ones are answered from the cache for `staleTime`.

Asking again for a new answer is `cache: { ...options, mode: 'reload' }`, which also keeps it. With a temperature above 0 a kept answer is one of many.

## Under an SDK

The SDKs of OpenAI, Anthropic and the AI SDK take a `fetch`. Give them a small wrapper:

```ts no-check
import OpenAI from 'openai'
import { createClient } from 'torioki'

const api = createClient({
  invalidates: false,
  retry: { attempts: 3, methods: ['POST'], statuses: [429, 500, 502, 503, 504, 529] },
})

// Only the calls whose answer depends on their body alone. Under an SDK every call goes through
// here: a kept list of files would get old, and a kept upload would upload nothing.
const kept = { staleTime: 3_600_000, scope: 'service' }

const openai = new OpenAI({
  maxRetries: 0, // one side retries, not both
  fetch: (input, init) => {
    const keep = /\/(completions|embeddings|messages)$/.test(String(input))
    return api.fetch(input, { ...init, cache: keep ? kept : false })
  },
})
```

A header that changes the answer and is not a key, such as `anthropic-version` or `OpenAI-Organization`, goes in `vary`: `cache: { scope: 'service', vary: ['anthropic-version'] }`. A streamed answer passes through untouched and is never kept: see [Streams](#streams). With cache options, a streamed call made while an equal one waits for its headers waits for those too, and then asks for itself.

## Streams

A streamed answer comes in parts. Read it with [`readEvents`](streams.md#events), or `readLines` for a model that sends lines of JSON:

```ts
import { createClient, readEvents } from 'torioki'

const model = createClient({ invalidates: false })
const body = await model.post<ReadableStream<Uint8Array>>('/v1/chat/completions', {
  model: 'gpt-5-mini',
  stream: true,
  messages: [{ role: 'user', content: 'Hello' }],
})
let text = ''
for await (const { data } of readEvents(body)) {
  if (data === '[DONE]') break
  text += JSON.parse(data).choices[0]?.delta.content ?? ''
}
```

- **Leaving the loop, or aborting the call's `signal`, closes the connection**, so the provider stops. On your own route, give the call to the model the signal of your request: whoever leaves ends both. [Nitro gives a request none](nuxt.md#a-route-that-calls-a-model).
- **A busy model is known before the first word**: the call rejects with its `429`, so your route can still answer with a status.
- **The time limit of a call ends with its headers.** A stream that goes quiet is ended by the caller's `signal`.
- **A model client has `invalidates: false`**: every stream is a `POST` that is not kept, and would drop the kept answers of its path.

## A stream in a component

`stream` shows such an answer while it comes. It is in every entry: `stream` in `torioki/svelte`, `torioki/vue`, `torioki/angular` and the three of re-runes, `useStream` in `torioki/react`. The browser calls your own route, never the provider:

```ts
import { readEvents } from 'torioki'
import { stream } from 'torioki/svelte'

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

const result = await answer.run('Hello')
if (result.end === 'done') console.log(result.value)
```

`answer.current` grows with each part, `answer.pending` is true until the end, and `answer.stop()` ends the request. `run()` never rejects: it gives `{ end, value }`, and for a failure `error` too. Only `end: 'done'` is a whole answer. See [Svelte](svelte.md#an-answer-that-comes-in-parts), [React](react.md#an-answer-that-comes-in-parts), [Vue](vue.md#an-answer-that-comes-in-parts), [Angular](angular.md#an-answer-that-comes-in-parts) and [re-runes](re-runes.md#an-answer-that-comes-in-parts).

| When | What happens | `run()` gives |
|---|---|---|
| The stream comes to its end | `current` is the whole answer. | `{ end: 'done', value }` |
| `run()` while a run is on | The older request is aborted, `current` is `initial` again, and no part of the older run is shown. | the older one: `{ end: 'stopped', value }` with what it had |
| `stop()` | The request is aborted. `current` stays, with no `error`. | `{ end: 'stopped', value }` |
| `reset()` | As `stop()`, and `current` is `initial` again, with no `error`. | `{ end: 'stopped', value }` with what had come |
| The stream fails in the middle | The failure is in `error`, and `current` keeps what came. Nothing is tried again: half an answer cannot be continued. | `{ end: 'failed', value, error }` |
| The route refuses, as with a `429` | The `ToriokiError` is in `error`, and `current` is `initial`. The next `run()` starts clean. | `{ end: 'failed', value, error }` with `initial` |
| Nothing reads it any more | The request is aborted, as that of a query is: the component went, or the page was left. | `{ end: 'stopped', value }` |

- **A failure in the middle has to be said by the route, and read by `reduce`.** The status went out with the headers, so a `200` says nothing of it. Hino's `@Sse()` sends an event named `error` with the problem as JSON and ends the stream as any other; a provider's stream has its own sign. `reduce` throws for it, as above. Without that, the event is a part like the others: its `text` is `undefined`, and half an answer ends as a whole one.
- **`error` is of the run that was started last, and what `run()` gives is of that run.** Decide by the result what to do with an answer: `error` may be read too early, in React it is the one of the render that a handler was made in, and on a server it is not kept.
- **The signal that `open` gets is what ends the request.** Give it to the call. It is aborted with no reason, so what a `catch` or the client's `onError` gets is an `AbortError`. Without the signal a stop still ends the run: the loop over the parts is left, which closes the connection when the next part comes, and an answer that comes after the stop is closed unread.
- **`current` changes once for the parts that one read of the network brought**, not once for each.
- **`reduce` gives a new value** and leaves the one it got as it is. With `reduce`, `initial` is needed: it is what `current` is before the first part. Without both, `current` is the list of the parts.
- **Nothing is kept**: not in the store, not in the client's memory, not in `dehydrate()`. The answer is in that object only, and another `stream` of the same call starts with nothing.
- **On a server, a stream of a module keeps nothing at all**, as [a query there](server-rendering.md#one-visitors-data): with nobody reading it and a client that visitors share, `run()` gives the value, and a failure, to its caller only: `current`, `pending` and `error` stay as they were, and one run does not end another.
- **The messages of a conversation are your own state**: a list that gets the question, and the answer when `run()` gave `end: 'done'`.
- **Where it ends by itself.** In Svelte, Vue and Angular a stream ends with the component, scope or service that made it, also when nothing has read it. In React it ends when the component goes. One that a module makes ends with its last reader, or in the re-runes entries of Vue and Angular not by itself.

A model that sends lines of JSON has `readLines` in the place of `readEvents`, and an SDK's stream is an `AsyncIterable` too: `open` may give either.

## Rate limits

```ts
const model = createClient({
  retry: { attempts: 3, methods: ['POST'], statuses: [429, 500, 502, 503, 504, 529] },
})
```

`POST` and Anthropic's `529` are not retried by default: a model call that is sent twice is paid twice. The wait is what the server says, in `retry-after-ms` or `Retry-After` (see [retries](errors.md#retries)). For a provider that knows `Idempotency-Key`, `idempotencyKey: true` adds one.

With an SDK, set either its `maxRetries: 0` or no `retry` here.

## What to keep, and what not

- **Keep** an answer that depends on nothing but what is in the body and the headers in `vary`.
- **Do not keep** a call that names state on the provider's side by an id, such as a thread or a `previous_response_id`: the same body would give another answer.
- **Do not keep** a call whose tools do something or search the web.
- Only an answer with a status of 200 to 299 is stored: never a `429` or an error.

## Whose answer is whose

A request with `authorization`, `x-api-key`, `api-key` or `x-goog-api-key` is **not kept** on a server until it says whose it is ([the rule](server.md)). What to say:

- **Your server calling the provider** with the service's key: `scope: 'service'`, when the answer depends on nothing but the body. It is wrong when a header says who asks.
- **Your own route**, such as `/chat` behind a cookie: the `scope` is the user's id whenever the route adds something of the user that the body does not show, such as a system prompt, their documents or a memory. When in doubt, the user's id.
- **In a browser** the cache is one visitor's. A provider's key is never in the code of a browser: call your own route.

## Counting tokens

A hook sees every answer. Count by the answer's `id`, so that a kept answer, or one that two calls shared, is counted once:

```ts
const counted = new Set<string>()
let tokens = 0
const model = createClient({
  invalidates: false,
  async onResponse({ response }) {
    if (!response.ok || !response.headers.get('content-type')?.includes('json')) return
    const { id, usage } = await response.clone().json()
    if (usage && !counted.has(id)) {
      counted.add(id)
      tokens += usage.total_tokens
    }
  },
})
```

## The tools of an agent

A tool that calls your API through torioki asks once however often the model wants the same list, and a write drops it by itself. Make a client for each run of the agent, with the user's credential and `cache: { shared: false }`, and let it go with the run:

```ts
import { createClient } from 'torioki'

const toolsClient = (userToken: string) =>
  createClient({
    baseURL: 'https://api.example.com',
    headers: { authorization: `Bearer ${userToken}` },
    cache: { shared: false, staleTime: 60_000 },
  })
```

It has no `store`, so what it keeps is its own. That is also what keeps an answer with `Cache-Control: private`, as APIs send for a user's data: a client that [may be shared](server.md) does not keep it, with a `scope` or without. Never let such a client serve a second user.

Give the model the words of a failure, not a stack, and check a path or URL that the model wrote as one [from a visitor](server.md#a-url-from-a-visitor):

```ts
import { ToriokiError } from 'torioki'

async function tool(url: string): Promise<string> {
  try {
    return JSON.stringify(await api(url))
  } catch (error) {
    if (!(error instanceof ToriokiError) || error.kind !== 'http') throw error
    return `Error ${error.status}: ${error.statusText}`
  }
}
```

The MCP client takes a `fetch` too: `new StreamableHTTPClientTransport(url, { fetch: api.fetch })` gives it time limits and retries.
