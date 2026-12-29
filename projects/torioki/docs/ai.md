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

The SDKs of OpenAI, Anthropic and the AI SDK take a `fetch`. Give them a wrapper of one line:

```ts no-check
import OpenAI from 'openai'
import { createClient } from 'torioki'

const api = createClient({ invalidates: false })

const openai = new OpenAI({
  maxRetries: 0, // one side retries, not both
  fetch: (input, init) =>
    api.fetch(input, { ...init, cache: { staleTime: 3_600_000, scope: 'service' } }),
})
```

A header that changes the answer and is not a key, such as `anthropic-version` or `OpenAI-Organization`, goes in `vary`: `cache: { scope: 'service', vary: ['anthropic-version'] }`. A streamed answer passes through untouched and is never kept: see [Streams](#streams).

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

- **Leaving the loop, or aborting the call's `signal`, closes the connection**, so the provider stops. On your own route, give the call to the model the signal of your request: whoever leaves ends both.
- **A busy model is known before the first word**: the call rejects with its `429`, so your route can still answer with a status.
- **The time limit of a call ends with its headers.** A stream that goes quiet is ended by the caller's `signal`.
- **A model client has `invalidates: false`**: every stream is a `POST` that is not kept, and would drop the kept answers of its path.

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

A tool that calls your API through torioki asks once however often the model wants the same list, and a write drops it by itself. Make one client for each user, with their credential and their id as the `scope`. Give the model the words of a failure, not a stack:

```ts
import { ToriokiError } from 'torioki'

async function tool(url: string): Promise<string> {
  try {
    return JSON.stringify(await api(url))
  } catch (error) {
    if (!(error instanceof ToriokiError) || !error.status) throw error
    return `Error ${error.status}: ${error.statusText}`
  }
}
```

The MCP client takes a `fetch` too: `new StreamableHTTPClientTransport(url, { fetch: api.fetch })` gives it time limits and retries.
