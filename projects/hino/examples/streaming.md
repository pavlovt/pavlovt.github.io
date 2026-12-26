# Example: streaming

Streaming: a route that sends server-sent events, for text that arrives piece by piece or the progress of long work. EventLog gives a feed ids, so that a client that reconnects gets what it missed, and EventLogs gives each user a feed of their own.

## examples/streaming/app.ts

```ts
/**
 * Streaming: a route that sends server-sent events, for text that arrives piece by piece
 * or the progress of long work. `EventLog` gives a feed ids, so that a client that
 * reconnects gets what it missed, and `EventLogs` gives each user a feed of their own.
 *
 * Guide: docs/streaming.md
 *
 * Not like Nest: `@Sse()` has Nest's name, but the handler returns an async iterable
 * (usually it is an async generator), not an RxJS Observable, and yields plain values, not
 * `MessageEvent` objects. `@Sse()` goes with `@Get`, `@Post` or any other route decorator.
 */

import {
  type AppOptions,
  Controller,
  createApp,
  EventLog,
  EventLogs,
  Get,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
  Public,
  Put,
  Sse,
  sse,
  ssePing,
} from 'hinojs'
import { auth, callerKey, SignedIn } from 'hinojs/auth'
import type { Context } from 'hono'
import { z } from 'zod'

// In place of a real sign-in, which the examples auth-jwt and better-auth have: a token names
// the user. Every record below has an owner, and is looked up together with the caller.
const tokens = new Map([
  ['token-of-ada', 'ada'],
  ['token-of-bob', 'bob'],
])
export const Caller = callerKey<string>()
const signIn = () =>
  auth<string>({
    authenticator: () => ({
      challenge: 'Bearer',
      authenticate: (c) => tokens.get(c.req.header('authorization')?.replace(/^Bearer /, '') ?? ''),
    }),
  })

@Injectable()
export class Writer {
  private drafts = new Map([[1, { owner: 'ada', text: 'Hino is an application layer for Hono' }]])
  stoppedEarly = 0
  // The last 100 changes of each owner. In memory: one instance, and lost at a restart. With one
  // log for all, the ids would say how much the others write, and who writes much would push out
  // the changes of who does not.
  readonly changes = new EventLogs<{ draftId: number }>({ size: 100, maxEvents: 10_000 })
  // One feed for everybody, so one log.
  readonly releases = new EventLog<{ version: string }>({ size: 100 })

  // A draft of somebody else is not found.
  own(id: number, owner: string) {
    const draft = this.drafts.get(id)
    if (draft?.owner !== owner) throw new NotFoundException(`No draft with id ${id}`)
    return draft
  }

  write(id: number, owner: string, text: string) {
    this.own(id, owner).text = text
    this.changes.add(owner, { draftId: id })
  }

  // Stands for a language model that writes a summary word by word.
  async *summarise(text: string, signal: AbortSignal) {
    try {
      for (const word of text.split(' ')) {
        if (signal.aborted) return
        yield word
        await new Promise((resolve) => setTimeout(resolve, 1))
      }
    } finally {
      if (signal.aborted) this.stoppedEarly += 1
    }
  }
}

const summary = {
  params: z.object({ id: z.coerce.number() }),
  // Describes one event. Each event's data is passed through it.
  response: z.object({ word: z.string() }),
}

const edit = { params: summary.params, body: z.object({ text: z.string().min(1).max(10_000) }) }

const resume = {
  // What a reconnecting EventSource sends by itself.
  headers: z.object({ 'last-event-id': z.string().optional() }),
  // For the first connection of an EventSource, which cannot set a header.
  query: z.object({ lastEventId: z.string().optional() }),
}

@Controller('drafts')
export class DraftController {
  private writer = inject(Writer)

  // Each yielded value is one event with the value as JSON. The status is 200, also for POST.
  // `signal` aborts when the client goes away or the app shuts down: pass it on.
  @Sse()
  @Post(':id/summary', summary)
  async *summary({ params, signal }: Input<typeof summary>, c: Context) {
    // An error before the first yield is an ordinary HTTP error: here a 404.
    const draft = this.writer.own(params.id, Caller.get(c))
    // A model may take long to begin. This sends the status and the headers now, and is no event.
    yield ssePing
    for await (const word of this.writer.summarise(draft.text, signal)) yield { word }
  }

  @Put(':id', edit)
  write({ params, body }: Input<typeof edit>, c: Context) {
    this.writer.write(params.id, Caller.get(c), body.text)
  }

  // Where a client goes on from after it loaded the state: take it before reading the drafts.
  @Get('changes')
  changes(_input: Input, c: Context) {
    return { lastId: this.writer.changes.lastId(Caller.get(c)) }
  }

  // Sends what came after the id, then each new change. An id that the log no longer has is a
  // 410: the client loads the state again. The key is the caller, and never what a client sends.
  @Sse()
  @Get('changes/events', resume)
  async *events({ headers, query, signal }: Input<typeof resume>, c: Context) {
    yield* this.writer.changes.read(Caller.get(c), headers['last-event-id'] || query.lastEventId, signal)
  }

  // The same for a feed that all share. `filter` could leave out what this caller does not want.
  @Sse()
  @Public()
  @Get('releases/events', resume)
  async *releases({ headers, query, signal }: Input<typeof resume>) {
    yield* this.writer.releases.read(headers['last-event-id'] || query.lastEventId, signal)
  }

  // sse() gives an event a name and an id.
  @Sse()
  @Public()
  @Get('progress')
  async *progress() {
    for (const percent of [0, 50, 100]) yield sse({ event: 'progress', id: percent, data: { percent } })
    yield sse({ event: 'done', data: { ok: true } })
  }
}

export const options = {
  controllers: [DraftController],
  plugins: [signIn()],
  guards: [SignedIn],
  requireGuards: true,
  // How long an open stream may go on after the app starts to close. Default 2000.
  streamGrace: 1_000,
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/streaming/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/streaming/app.test.ts

```ts
import { signedInAs } from 'hinojs/auth'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options, Writer } from './app.js'

// The tests are signed in as one user, unless they say otherwise.
const ada = signedInAs('ada')

test('each yielded value arrives as one event', async () => {
  const app = await createTestApp({ ...options, overrides: [ada] })

  const response = await app.request('/drafts/1/summary', { method: 'POST' })
  expect(response.status).toBe(200)
  expect(response.headers.get('content-type')).toBe('text/event-stream')

  // Reading the body to its end waits for the stream to finish.
  // The first thing is the ping, a comment: a client gets no event for it.
  const [ping, ...events] = (await response.text()).trim().split('\n\n')
  expect(ping).toBe(':')
  expect(events.slice(0, 2)).toEqual(['data: {"word":"Hino"}', 'data: {"word":"is"}'])
  expect(events).toHaveLength(7)
})

test('named events carry their name and id', async () => {
  const app = await createTestApp({ ...options, overrides: [ada] })
  const text = await (await app.request('/drafts/progress')).text()
  expect(text).toContain('event: progress\ndata: {"percent":50}\nid: 50\n\n')
  expect(text.endsWith('event: done\ndata: {"ok":true}\n\n')).toBe(true)
})

test('an error before the first event is an ordinary HTTP error', async () => {
  const app = await createTestApp({ ...options, overrides: [ada] })
  const response = await app.request('/drafts/9/summary', { method: 'POST' })
  expect(response.status).toBe(404)
  expect(response.headers.get('content-type')).toBe('application/problem+json')
})

test('a client that stops reading stops the work', async () => {
  const app = await createTestApp({ ...options, overrides: [ada] })
  const response = await app.request('/drafts/1/summary', { method: 'POST' })

  const reader = response.body!.getReader()
  await reader.read() // the ping
  await reader.read() // the first word
  await reader.cancel()

  await new Promise((resolve) => setTimeout(resolve, 20))
  expect(app.get(Writer).stoppedEarly).toBe(1)
})

test('a client that reconnects gets what it missed', async () => {
  const app = await createTestApp({ ...options, overrides: [ada] })
  const { lastId } = (await (await app.request('/drafts/changes')).json()) as { lastId: string }
  const written = await app.request('/drafts/1', {
    method: 'PUT',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ text: 'A new text' }),
  })
  expect(written.status).toBe(204)

  const feed = await app.request('/drafts/changes/events', { headers: { 'last-event-id': lastId } })
  const reader = feed.body!.getReader()
  let text = ''
  while (!text.includes('draftId')) text += new TextDecoder().decode((await reader.read()).value)
  expect(text).toContain('data: {"draftId":1}')
  await reader.cancel()

  const gone = await app.request('/drafts/changes/events', { headers: { 'last-event-id': 'unknown' } })
  expect(gone.status).toBe(410)
})

test('the draft of somebody else is not found', async () => {
  const app = await createTestApp(options)
  const response = await app.request('/drafts/1/summary', {
    method: 'POST',
    headers: { authorization: 'Bearer token-of-bob' },
  })
  expect(response.status).toBe(404)
})

test('what one user writes does not show in the ids of another', async () => {
  const app = await createTestApp(options)
  const lastId = async (token: string) => {
    const response = await app.request('/drafts/changes', { headers: { authorization: `Bearer ${token}` } })
    return ((await response.json()) as { lastId: string }).lastId
  }
  const before = await lastId('token-of-bob')
  const adas = await lastId('token-of-ada')
  app.get(Writer).write(1, 'ada', 'A new text')
  expect(await lastId('token-of-bob')).toBe(before)
  expect(await lastId('token-of-ada')).not.toBe(adas)
})

test('a feed that all share', async () => {
  const app = await createTestApp(options)
  const { releases } = app.get(Writer)
  const { lastId } = releases
  releases.add({ version: '2.0' })
  const feed = await app.request('/drafts/releases/events', { headers: { 'last-event-id': lastId } })
  const reader = feed.body!.getReader()
  let text = ''
  while (!text.includes('data:')) text += new TextDecoder().decode((await reader.read()).value)
  expect(text).toContain('data: {"version":"2.0"}')
  await reader.cancel()
})
```
