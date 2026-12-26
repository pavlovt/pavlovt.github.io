# Example: outbox

The outbox: store a job and an event in the same transaction as the data and send them after the commit, so a crash loses nothing, and do a message once though it comes twice.

## examples/outbox/app.ts

```ts
/**
 * The outbox: store a job and an event in the same transaction as the data and send them after
 * the commit, so a crash loses nothing, and do a message once though it comes twice.
 *
 * Guide: docs/outbox.md. The queue alone: examples/queues. The repositories: examples/repository.
 *
 * Not like Nest: no library and no `@OutboxEvent()` entity to write. `inject(Outbox).add()` is
 * `queues.add()` for use inside `transaction()`, and the plugin sends what was committed.
 */
import {
  type AppOptions,
  Controller,
  createApp,
  HttpCode,
  Injectable,
  type Input,
  inject,
  Post,
} from 'hinojs'
import { createEvent, events, OnEvent } from 'hinojs/events'
import { Outbox, outbox } from 'hinojs/outbox'
import { Consume, createQueue, type JobContext, type QueueAdapter, queues } from 'hinojs/queue'
import { z } from 'zod'
import { Database, Repository } from './database.js'
import { handledMessages, outboxMessages } from './schema.js'

export const Receipts = createQueue('receipts', z.object({ orderId: z.number() }), { attempts: 5 })
export const OrderPlaced = createEvent<{ orderId: number; sku: string }>('order.placed')

const place = { body: z.object({ email: z.email(), sku: z.string().min(1) }) }

@Injectable()
export class OrderService extends Repository('orders') {
  private outbox = inject(Outbox)

  place(input: { email: string; sku: string }) {
    return this.transaction(async () => {
      const order = await this.insert(input)
      // Rows in the same transaction: with the order, or not at all.
      await this.outbox.add(Receipts, { orderId: order.id })
      await this.outbox.emit(OrderPlaced, { orderId: order.id, sku: order.sku })
      return order
    })
  }
}

@Injectable()
export class ReceiptService extends Repository('receipts', { key: 'orderId' }) {
  private orders = inject(OrderService)

  @Consume(Receipts)
  write({ orderId }: { orderId: number }, job: JobContext) {
    return this.transaction(async () => {
      // The id is the same each time this message comes. The insert is part of the transaction:
      // if the work fails, the message counts as not done.
      const first = await this.db
        .insert(handledMessages)
        .values({ id: job.id })
        .onConflictDoNothing()
        .returning()
      if (first.length === 0) return
      const order = await this.orders.getById(orderId)
      await this.insert({ orderId, text: `${order.sku} for ${order.email}` })
    })
  }
}

@Injectable()
export class Bestsellers {
  readonly sold = new Map<string, number>()

  // Counts in memory, so a second count after a crash does no harm.
  @OnEvent(OrderPlaced)
  count({ sku }: { sku: string }) {
    this.sold.set(sku, (this.sold.get(sku) ?? 0) + 1)
  }
}

@Controller('orders')
export class OrderController {
  private orders = inject(OrderService)

  @Post('', place)
  @HttpCode(202)
  place({ body }: Input<typeof place>) {
    return this.orders.place(body)
  }
}

/** Without an adapter the jobs are in memory: once sent, a restart loses them. */
export const options = (adapter?: QueueAdapter) =>
  ({
    controllers: [OrderController],
    providers: [ReceiptService, Bestsellers],
    plugins: [
      queues(adapter ? { adapter } : {}),
      events(),
      outbox({ database: Database, table: outboxMessages }),
    ],
    health: true,
  }) satisfies AppOptions

export const buildApp = (adapter?: QueueAdapter) => createApp(options(adapter))
```

## examples/outbox/main.ts

```ts
import { listen } from 'hinojs/node'
import { bullmq } from 'hinojs/queue/bullmq'
import { buildApp } from './app.js'

// DATABASE_URL must be set, and `drizzle-kit migrate` must have run: see README.md.
// Without REDIS_URL the queue is in this process alone.
const url = process.env.REDIS_URL ? new URL(process.env.REDIS_URL) : undefined
const adapter = url && bullmq({ connection: { host: url.hostname, port: Number(url.port || 6379) } })

await listen(await buildApp(adapter), { port: Number(process.env.PORT ?? 3000) })
```

## examples/outbox/app.test.ts

```ts
import { fileURLToPath } from 'node:url'
import type { App } from 'hinojs'
import { memoryDatabase } from 'hinojs/drizzle'
import { Outbox, testOutbox } from 'hinojs/outbox'
import { memoryQueue, Queues } from 'hinojs/queue'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Bestsellers, OrderService, options, ReceiptService, Receipts } from './app.js'
import { Database } from './database.js'

const migrations = fileURLToPath(new URL('./migrations', import.meta.url))
// `testOutbox()` writes the messages and does not send them until `flush()`.
async function testApp() {
  const queue = memoryQueue()
  const app = await createTestApp({
    ...options(queue),
    overrides: [await memoryDatabase(Database, { migrations }), testOutbox()],
  })
  return { app, queue }
}
const place = (app: App, body: unknown) =>
  app.request('/orders', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  })

test('an order is stored with its messages, which are sent afterwards', async () => {
  const { app, queue } = await testApp()
  expect((await place(app, { email: 'ada@example.com', sku: 'tea' })).status).toBe(202)

  const box = app.get(Outbox)
  expect(await box.messages()).toMatchObject([
    { kind: 'job', name: 'receipts', payload: { orderId: 1 } },
    { kind: 'emit', name: 'order.placed', payload: { orderId: 1, sku: 'tea' } },
  ])
  expect(await app.get(ReceiptService).count()).toBe(0)

  await box.flush()
  await queue.idle()
  expect(await box.messages()).toEqual([])
  expect(await app.get(ReceiptService).getById(1)).toMatchObject({ text: 'tea for ada@example.com' })
  expect(app.get(Bestsellers).sold.get('tea')).toBe(1)
  await app.close()
})

test('a transaction that is rolled back sends nothing', async () => {
  const { app } = await testApp()
  const orders = app.get(OrderService)
  await expect(
    orders.transaction(async () => {
      await orders.place({ email: 'ada@example.com', sku: 'tea' })
      throw new Error('The card was refused')
    }),
  ).rejects.toThrow('The card was refused')
  expect(await orders.count()).toBe(0)
  expect(await app.get(Outbox).messages()).toEqual([])
  await app.close()
})

test('a message that comes twice is done once', async () => {
  const { app, queue } = await testApp()
  await place(app, { email: 'ada@example.com', sku: 'tea' })
  const [job] = await app.get(Outbox).messages()
  await app.get(Outbox).flush()
  await queue.idle()

  // As after a crash between the sending and the note that it was sent.
  await app.get(Queues).add(Receipts, { orderId: 1 }, { id: job!.id })
  await queue.idle()
  expect(queue.failed).toEqual([])
  expect(await app.get(ReceiptService).count()).toBe(1)
  await app.close()
})
```

## examples/outbox/database.ts

```ts
import { drizzle } from 'drizzle-orm/node-postgres'
import { createConfig, inject } from 'hinojs'
import { defineDatabase } from 'hinojs/drizzle'
import { z } from 'zod'
import { relations } from './schema.js'

export const Env = createConfig(z.object({ DATABASE_URL: z.url() }), { name: 'environment' })

export const { Database, Repository } = defineDatabase(relations, () =>
  drizzle(inject(Env).DATABASE_URL, { relations }),
)
```

## examples/outbox/drizzle.config.ts

```ts
// Read by Drizzle Kit only (`drizzle-kit generate`, `migrate`, `check`, `studio`), never by
// the application. Run Drizzle Kit from this folder.
import { defineConfig } from 'drizzle-kit'

export default defineConfig({
  dialect: 'postgresql',
  schema: './schema.ts',
  out: './migrations',
  dbCredentials: { url: process.env.DATABASE_URL! },
})
```

## examples/outbox/schema.ts

```ts
// The tables, and nothing else from the application. Drizzle Kit loads this file by itself to
// write migrations, without the application's tsconfig.json, so it imports no service and no path
// alias. `hinojs/outbox` is an installed package for it, like `drizzle-orm`.
import { defineRelations } from 'drizzle-orm'
import { integer, pgTable, text, timestamp } from 'drizzle-orm/pg-core'
import { outboxTable } from 'hinojs/outbox'

export const orders = pgTable('orders', {
  id: integer().primaryKey().generatedAlwaysAsIdentity(),
  email: text().notNull(),
  sku: text().notNull(),
})

export const receipts = pgTable('receipts', {
  orderId: integer('order_id')
    .primaryKey()
    .references(() => orders.id),
  text: text().notNull(),
})

// The messages that are not sent yet. The columns are Hino's; the migration is this app's.
export const outboxMessages = outboxTable()

// The messages that a consumer has done, so that it knows one that comes a second time.
export const handledMessages = pgTable('handled_messages', {
  id: text().primaryKey(),
  handledAt: timestamp('handled_at', { withTimezone: true }).notNull().defaultNow(),
})

export const relations = defineRelations({ orders, receipts, outboxMessages, handledMessages })
```
