# Example: instances

More than one instance of the app: a cron job that only one of them runs, a slow one that no two of them run at the same time, and a change that all of them hear of over a shared transport such as Redis.

## examples/instances/app.ts

```ts
/**
 * More than one instance of the app: a cron job that only one of them runs, a slow one that no
 * two of them run at the same time, and a change that all of them hear of over a shared
 * transport such as Redis.
 *
 * Guide: docs/instances.md
 *
 * Not like Nest: no Redis module and no `@nestjs/schedule` add-on for locks. A cron job
 * asks for one with `{ lock: true }`, and `broadcast` is `emit` for every instance. What
 * the instances share is given to the plugins: `memoryLock()`, `memoryStore()` and
 * `memoryTransport()` in tests, `redisLock(redis)`, `redisStore(redis)` and
 * `redisTransport(redis)` in production.
 */
import { type AppOptions, Controller, createApp, Delete, Get, Injectable, type Input, inject } from 'hinojs'
import { createEvent, EventBus, type EventTransport, events, OnEvent } from 'hinojs/events'
import { type HeldLock, type LockStore, locks } from 'hinojs/lock'
import { Cron, type LockAdapter, schedule } from 'hinojs/schedule'
import { z } from 'zod'

export const PriceChanged = createEvent<{ sku: string }>('price.changed')

/** Each instance keeps its own copy of the prices it has read. */
@Injectable()
export class PriceCache {
  private prices = new Map<string, number>()
  reads = 0

  get(sku: string): number {
    let price = this.prices.get(sku)
    if (price === undefined) {
      this.reads += 1 // stands for a query
      price = 100
      this.prices.set(sku, price)
    }
    return price
  }

  // Runs on every instance, so each one drops its own copy.
  @OnEvent(PriceChanged)
  forget(change: { sku: string }) {
    this.prices.delete(change.sku)
  }
}

@Injectable()
export class Reports {
  readonly sent: string[] = []

  // With a lock, one instance sends the report. Without it, each instance would.
  @Cron('0 7 * * *', { lock: true })
  async sendDaily() {
    this.sent.push('daily report')
  }
}

@Injectable()
export class StockImport {
  pages = 0

  // It may take longer than the five minutes to the next one. `'exclusive'` holds a lock while it
  // runs, so that the next tick is skipped on every instance and not on this one alone.
  @Cron('*/5 * * * *', { lock: 'exclusive', name: 'stock-import' })
  async run({ signal }: HeldLock) {
    for (let page = 0; page < 3; page++) {
      signal.throwIfAborted() // the lock was lost: another instance may have begun
      await this.importPage(page)
    }
  }

  protected async importPage(_page: number) {
    this.pages += 1 // stands for a slow request
  }
}

const bySku = { params: z.object({ sku: z.string() }) }

@Controller('prices')
export class PriceController {
  private cache = inject(PriceCache)
  private bus = inject(EventBus)

  @Get(':sku', bySku)
  get({ params }: Input<typeof bySku>) {
    return { sku: params.sku, price: this.cache.get(params.sku) }
  }

  /** The price changed in the database: every instance must read it again. */
  @Delete(':sku/cache', bySku)
  async changed({ params }: Input<typeof bySku>) {
    await this.bus.broadcast(PriceChanged, { sku: params.sku })
  }
}

/** What the instances share. Leave all of it out for an app that runs as one process. */
export interface Shared {
  lock?: LockAdapter
  store?: LockStore
  transport?: EventTransport
}

export const options = (shared: Shared = {}) =>
  ({
    controllers: [PriceController],
    plugins: [
      schedule(shared.lock ? { lock: shared.lock } : {}),
      locks(shared.store ? { store: shared.store } : {}),
      events({ ...(shared.transport && { transport: shared.transport }) }),
    ],
    providers: [Reports, StockImport],
  }) satisfies AppOptions

export const buildApp = (shared?: Shared) => createApp(options(shared))
```

## examples/instances/main.ts

```ts
import { createApp } from 'hinojs'
import { redisTransport } from 'hinojs/events'
import { redisStore } from 'hinojs/lock'
import { listen } from 'hinojs/node'
import { redisLock } from 'hinojs/schedule'
import { Redis } from 'ioredis'
import { options } from './app.js'

// One connection for all of them. Without REDIS_URL the app runs as one process and shares nothing.
const url = process.env.REDIS_URL
const redis = url ? new Redis(url) : undefined
const base = options(
  redis ? { lock: redisLock(redis), store: redisStore(redis), transport: redisTransport(redis) } : {},
)

const app = await createApp({
  ...base,
  // First in the list, so it stops last: the plugins after it use the connection until then.
  plugins: [{ name: 'redis', stop: async () => void (await redis?.quit()) }, ...base.plugins],
})

// Start it twice to see it: PORT=3000 and PORT=3001, with the same REDIS_URL.
await listen(app, { port: Number(process.env.PORT ?? 3000) })
```

## examples/instances/app.test.ts

```ts
import { memoryTransport } from 'hinojs/events'
import { memoryStore } from 'hinojs/lock'
import { memoryLock, Scheduler } from 'hinojs/schedule'
import { createTestApp } from 'hinojs/testing'
import { afterEach, expect, test, vi } from 'vitest'
import { options, PriceCache, Reports, StockImport } from './app.js'

afterEach(() => {
  vi.useRealTimers()
})

test('an event that is broadcast reaches every instance', async () => {
  // Two apps in one test stand for two instances: they share the transport.
  const transport = memoryTransport()
  const a = await createTestApp(options({ transport }))
  const b = await createTestApp(options({ transport }))

  await a.request('/prices/tea')
  await b.request('/prices/tea')
  await b.request('/prices/tea')
  expect([a.get(PriceCache).reads, b.get(PriceCache).reads]).toEqual([1, 1])

  // One instance is told about the change, and both forget the price.
  expect((await a.request('/prices/tea/cache', { method: 'DELETE' })).status).toBe(204)
  await a.request('/prices/tea')
  await b.request('/prices/tea')
  expect([a.get(PriceCache).reads, b.get(PriceCache).reads]).toEqual([2, 2])

  await a.close()
  await b.close()
})

test('a cron job with a lock runs on one instance', async () => {
  // Half a second before seven in the morning, by the clock of this machine.
  vi.useFakeTimers({ now: new Date(2026, 0, 1, 6, 59, 59, 500) })
  const lock = memoryLock()
  const a = await createTestApp(options({ lock }))
  const b = await createTestApp(options({ lock }))

  await vi.advanceTimersByTimeAsync(1000)
  expect([...a.get(Reports).sent, ...b.get(Reports).sent]).toEqual(['daily report'])
  // The other instance asked for the lock too, and left the tick alone.
  const [first, second] = [a, b].map((app) => app.get(Scheduler).jobs()[0]!)
  expect([first!.runs + second!.runs, first!.elsewhere + second!.elsewhere]).toEqual([1, 1])

  await a.close()
  await b.close()
})

test('a slow job is skipped while another instance still runs it', async () => {
  vi.useFakeTimers({ now: new Date(2026, 0, 1, 12, 4, 59, 500) })
  let finish!: () => void
  class SlowImport extends StockImport {
    protected override importPage(page: number) {
      if (page > 0) return super.importPage(page)
      return new Promise<void>((resolve) => (finish = resolve))
    }
  }
  const shared = { lock: memoryLock(), store: memoryStore() }
  const overrides = [{ provide: StockImport, useClass: SlowImport }]
  const a = await createTestApp({ ...options(shared), overrides })
  const b = await createTestApp({ ...options(shared), overrides })
  const jobs = () =>
    [a, b].map(
      (app) =>
        app
          .get(Scheduler)
          .jobs()
          .find((job) => job.name === 'stock-import')!,
    )

  // At 12:05 one instance begins, and at 12:10 it still runs.
  await vi.advanceTimersByTimeAsync(5 * 60_000 + 1000)
  expect(jobs().filter((job) => job.running)).toHaveLength(1)
  expect(jobs()[0]!.runs + jobs()[1]!.runs).toBe(0)

  finish()
  await a.close()
  await b.close()
  expect(jobs()[0]!.runs + jobs()[1]!.runs).toBe(1)
})
```
