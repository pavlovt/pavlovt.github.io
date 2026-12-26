# Example: cloudflare

Cloudflare Workers: a notice board. A posted notice goes into a Cloudflare Queue, its consumer pins it and tells every open WebSocket, a Cron Trigger sends a summary each hour, and the board, its lock and the rate limit are kept in Durable Objects. main.ts is the Worker.

## examples/cloudflare/app.ts

```ts
/**
 * Cloudflare Workers: a notice board. A posted notice goes into a Cloudflare Queue, its consumer
 * pins it and tells every open WebSocket, a Cron Trigger sends a summary each hour, and the board,
 * its lock and the rate limit are kept in Durable Objects. `main.ts` is the Worker.
 *
 * Guide: docs/cloudflare.md
 *
 * Not like Nest: no server is started. Cloudflare calls the Worker for a request, a Cron Trigger or
 * a batch of a queue, and nothing runs between the calls, so nothing is kept in memory either.
 */
import { Controller, createApp, Get, HttpCode, Injectable, type Input, inject, Post } from 'hinojs'
import { Cache, cache } from 'hinojs/cache'
import {
  Bindings,
  type CreateWorkerOptions,
  cloudflareQueues,
  type DurableStoreNamespace,
  type DurableStores,
  durableStores,
  type QueueBinding,
  type SocketObjectNamespace,
} from 'hinojs/cloudflare'
import { Locks, locks } from 'hinojs/lock'
import { Consume, createQueue, type JobContext, Queues, queues } from 'hinojs/queue'
import { RateLimit, rateLimit } from 'hinojs/rate-limit'
import { Cron, schedule } from 'hinojs/schedule'
import { type Connection, type Handlers, Socket, Sockets, sockets } from 'hinojs/ws'
import { z } from 'zod'

// The bindings of `wrangler.jsonc`. `npx wrangler types` writes them: then delete this block.
declare global {
  namespace Cloudflare {
    interface Env {
      BOARD_TITLE: string
      HINO: DurableStoreNamespace
      SOCKETS: SocketObjectNamespace
      NOTICES: QueueBinding
    }
  }
}

// A database belongs here too, as `defineDatabase()` over Hyperdrive: see "Database" in the guide.

const notice = { body: z.object({ text: z.string().trim().min(1).max(500) }) }
const Notices = createQueue('notices', notice.body, { attempts: 3 })

export interface Pinned {
  id: string
  text: string
}

const live = {
  send: {
    board: z.object({ notices: z.array(z.object({ id: z.string(), text: z.string() })) }),
    pinned: z.object({ id: z.string(), text: z.string() }),
    summary: z.object({ count: z.number() }),
  },
}

/** The last notices. Without a database they are a cache entry, which a day later is gone. */
@Injectable()
export class Board {
  private cache = inject(Cache)
  private locks = inject(Locks)
  private sockets = inject(Sockets)

  async notices(): Promise<Pinned[]> {
    return (await this.cache.get<Pinned[]>('board')) ?? []
  }

  async pin(pinned: Pinned) {
    // Two batches of the queue may run at once, in two isolates: the lock is over all of them.
    await this.locks.run(
      'board',
      async () => {
        const before = await this.notices()
        // A job may be delivered twice.
        if (before.some(({ id }) => id === pinned.id)) return
        await this.cache.set('board', [pinned, ...before].slice(0, 10), { ttl: 86_400_000 })
      },
      { wait: 5_000 },
    )
    await this.sockets.of(NoticeController, 'watch').all().send('pinned', pinned)
  }

  async summarize() {
    const count = (await this.notices()).length
    await this.sockets.of(NoticeController, 'watch').all().send('summary', { count })
  }
}

@Controller('notices')
export class NoticeController {
  private board = inject(Board)
  private queues = inject(Queues)
  private env = inject(Bindings)

  @Get()
  async list() {
    return { title: this.env.BOARD_TITLE, notices: await this.board.notices() }
  }

  // Five a minute from one address, counted in a Durable Object for all isolates.
  @RateLimit({ limit: 5, window: 60_000 })
  @Post('', notice)
  @HttpCode(202)
  post({ body }: Input<typeof notice>) {
    return this.queues.add(Notices, body)
  }

  // All sockets of the app are in one Durable Object, and this method runs there.
  @Socket('live', live)
  async watch(_input: Input, socket: Connection<typeof live>): Promise<Handlers<typeof live>> {
    void socket.send('board', { notices: await this.board.notices() })
    return {}
  }
}

@Injectable()
export class BoardJobs {
  private board = inject(Board)

  @Consume(Notices)
  pin({ text }: z.infer<typeof notice.body>, job: JobContext) {
    return this.board.pin({ id: job.id, text })
  }

  // In UTC, and in `triggers.crons` of wrangler.jsonc too. The test compares the two.
  @Cron('0 * * * *', { name: 'summary' })
  summary() {
    return this.board.summarize()
  }
}

type Stores = Pick<DurableStores, 'cache' | 'locks' | 'rateLimit'>

/** What the app is made of. A test gives stores in memory; the Worker takes those of `env.HINO`. */
export function options(env: Cloudflare.Env, stores: Stores = durableStores(env.HINO)) {
  return {
    controllers: [NoticeController],
    providers: [Board, BoardJobs],
    plugins: [
      cache({ store: stores.cache }),
      locks({ store: stores.locks }),
      rateLimit({ limit: 100, window: 60_000, store: stores.rateLimit }),
      // `ids: false`: no job is added with an id of its own here.
      queues({ adapter: cloudflareQueues({ notices: env.NOTICES }, { ids: false }) }),
      schedule(),
      sockets(),
    ],
    socketObjects: env.SOCKETS,
  } satisfies CreateWorkerOptions
}

/** The app outside of a Worker, as a test makes it. `createWorker()` provides `Bindings` itself. */
export function buildApp(env: Cloudflare.Env, stores: Stores) {
  const { providers, ...rest } = options(env, stores)
  return createApp({
    ...rest,
    providers: [...providers, { provide: Bindings, useValue: env }],
    serve: false,
    logger: false,
  })
}
```

## examples/cloudflare/main.ts

```ts
import { createWorker } from 'hinojs/cloudflare'
import { socketObject } from 'hinojs/cloudflare/objects'
import { options } from './app.js'

// The classes of the two Durable Objects of wrangler.jsonc.
export { HinoStore } from 'hinojs/cloudflare/objects'

const worker = createWorker(options)
export default worker
export class HinoSockets extends socketObject(worker) {}
```

## examples/cloudflare/app.test.ts

```ts
import { readFileSync } from 'node:fs'
import { memoryStore as cacheStore } from 'hinojs/cache'
import { cronTriggers } from 'hinojs/cloudflare'
import { memoryStore as lockStore } from 'hinojs/lock'
import { memoryStore as limitStore } from 'hinojs/rate-limit'
import { Scheduler } from 'hinojs/schedule'
import { connect } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { buildApp } from './app.js'

// The app on Node, with fakes for the bindings and stores in memory. How it runs on workerd, with
// the real queue and Durable Objects, is in test/cloudflare/example.workers.ts of the repository.
function fakes() {
  const sent: unknown[] = []
  const env = {
    BOARD_TITLE: 'Notices',
    NOTICES: { send: async (body: unknown) => void sent.push(body) },
  } as unknown as Cloudflare.Env
  const stores = { cache: cacheStore(), locks: lockStore(), rateLimit: limitStore() }
  return { env, stores, sent }
}

const post = (text: string) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ text }),
})

test('a notice goes into the queue, five a minute', async () => {
  const { env, stores, sent } = fakes()
  const app = await buildApp(env, stores)

  for (let i = 0; i < 5; i++) expect((await app.request('/notices', post('hello'))).status).toBe(202)
  expect((await app.request('/notices', post('once more'))).status).toBe(429)

  expect(sent).toHaveLength(5)
  expect(sent[0]).toMatchObject({ queue: 'notices', payload: { text: 'hello' } })
  await app.close()
})

test('the job of the hour tells the open sockets', async () => {
  const { env, stores } = fakes()
  const app = await buildApp(env, stores)
  const socket = await connect(app, '/notices/live')
  await socket.next('board')

  await app.get(Scheduler).run('summary')

  expect(await socket.next('summary')).toMatchObject({ data: { count: 0 } })
  await app.close()
})

test('wrangler.jsonc has the Cron Triggers of the app', async () => {
  const { env, stores } = fakes()
  const file = readFileSync(new URL('wrangler.jsonc', import.meta.url), 'utf8')
  const config = JSON.parse(file.replace(/^\s*\/\/.*$/gm, ''))
  const app = await buildApp(env, stores)

  expect(config.triggers.crons.toSorted()).toEqual(cronTriggers(app))
  await app.close()
})
```
