# Example: orders

Orders: the database, the outbox, a queue, a cache and a rate limit in one small API. A list with filters and a cursor, an order with its lines in one query, an order that is placed in a transaction with its job, and a product that is read from the cache.

## examples/orders/app.ts

```ts
/**
 * Orders: the database, the outbox, a queue, a cache and a rate limit in one small API. A list
 * with filters and a cursor, an order with its lines in one query, an order that is placed in a
 * transaction with its job, and a product that is read from the cache.
 *
 * Guides: docs/repositories.md, docs/outbox.md, docs/cache.md, docs/rate-limiting.md. A larger
 * project with stock and payment: examples/shop.
 *
 * Not like Nest: no module, no `@InjectRepository(Order)` and no `CacheInterceptor`. A service
 * extends `Repository('orders')`, and the cache is called where the key is known.
 */
import { createSelectSchema } from 'drizzle-orm/zod'
import {
  type AppOptions,
  BadRequestException,
  Controller,
  createApp,
  createConfig,
  Get,
  Injectable,
  type Input,
  inject,
  Post,
  type Provider,
  Public,
  UnauthorizedException,
} from 'hinojs'
import { callerKey, SignedIn } from 'hinojs/auth'
import { jwtAuth } from 'hinojs/auth/jwt'
import { Cache, cache, redisStore as cacheStore } from 'hinojs/cache'
import { databaseErrors } from 'hinojs/drizzle'
import { pageOf, pageQuery } from 'hinojs/drizzle/zod'
import { Outbox, outbox } from 'hinojs/outbox'
import { Consume, createQueue, type QueueAdapter, queues } from 'hinojs/queue'
import { redisStore as limitStore, rateLimit } from 'hinojs/rate-limit'
import type { Context } from 'hono'
import type { Redis } from 'ioredis'
import { z } from 'zod'
import { Database, Repository } from './database.js'
import { orderLines, orders, outboxMessages, products } from './schema.js'

export const AuthEnv = createConfig(z.object({ JWT_SECRET: z.string().min(32) }), { name: 'environment' })

interface Claims {
  sub: string // the id of the customer
  exp: number
}
export const Caller = callerKey<Claims>()
// From the signed token, never from the request.
const customerOf = (c: Context) => Number(Caller.get(c).sub)

export const ConfirmOrder = createQueue('confirm-order', z.object({ orderId: z.number() }), { attempts: 5 })

const Order = createSelectSchema(orders)
const Product = createSelectSchema(products)
const byId = z.object({ id: z.coerce.number().int().positive().max(2_147_483_647) })

const showProduct = { params: byId, response: Product }
const listOrders = {
  query: pageQuery({ default: 20, max: 100 }).extend({
    status: Order.shape.status.optional(),
    since: z.coerce.date().optional(),
    until: z.coerce.date().optional(),
  }),
  response: pageOf(Order),
}
const showOrder = {
  params: byId,
  response: Order.extend({
    customer: z.object({ name: z.string(), email: z.string() }),
    lines: z.array(
      createSelectSchema(orderLines)
        .omit({ orderId: true })
        .extend({ product: Product.pick({ sku: true, name: true }) }),
    ),
  }),
}
const placeOrder = {
  body: z.object({
    lines: z
      .array(
        z.object({ productId: z.number().int().positive(), quantity: z.number().int().min(1).max(1000) }),
      )
      .min(1)
      .max(50)
      .refine((lines) => new Set(lines.map((line) => line.productId)).size === lines.length, {
        error: 'A product may be in an order once',
      }),
  }),
  response: Order,
}

type ListQuery = Input<typeof listOrders>['query']
type NewLine = Input<typeof placeOrder>['body']['lines'][number]

@Injectable()
export class ProductService extends Repository('products') {
  private cache = inject(Cache)

  // `getById` throws for a product that is not there, and then nothing is kept. A changed price
  // shows after a minute at the latest; an order reads the price from the table.
  show(id: number) {
    return this.cache.getOrSet(`product:${id}`, () => this.getById(id), { ttl: 60_000 })
  }
}

@Injectable()
export class OrderService extends Repository('orders') {
  private products = inject(ProductService)
  private outbox = inject(Outbox)

  list(customerId: number, { status, since, until, ...page }: ListQuery) {
    return this.paginate({
      ...page,
      // A filter that was not asked for is left out: `undefined` in a `where` throws.
      where: {
        customerId,
        ...(status && { status }),
        ...((since || until) && { createdAt: { ...(since && { gte: since }), ...(until && { lt: until }) } }),
      },
      orderBy: 'createdAt',
      direction: 'desc',
    })
  }

  // The customer is in the `where`, so the order of somebody else is a 404.
  show(customerId: number, id: number) {
    return this.findOrThrow({
      where: { id, customerId },
      with: {
        customer: { columns: { name: true, email: true } },
        lines: {
          columns: { orderId: false },
          orderBy: { productId: 'asc' },
          with: { product: { columns: { sku: true, name: true } } },
        },
      },
    })
  }

  place(customerId: number, lines: NewLine[]) {
    return this.transaction(async () => {
      const found = await this.products.findMany({
        where: { id: { in: lines.map((line) => line.productId) } },
      })
      const prices = new Map(found.map(({ id, price }) => [id, price]))
      const priced = lines.map((line) => {
        const price = prices.get(line.productId)
        if (price === undefined) throw new BadRequestException(`There is no product ${line.productId}`)
        return { ...line, price }
      })
      const total = priced.reduce((sum, { price, quantity }) => sum + price * quantity, 0)
      const order = await this.insert({ customerId, total })
      await this.db.insert(orderLines).values(priced.map((line) => ({ ...line, orderId: order.id })))
      // A row in the same transaction: the job is there with the order, or not at all.
      await this.outbox.add(ConfirmOrder, { orderId: order.id })
      return order
    })
  }

  // In a real shop this is where the warehouse or the mail is told. A job can come twice, and the
  // second time there is no placed order to change.
  @Consume(ConfirmOrder, { concurrency: 5 })
  confirm({ orderId }: { orderId: number }) {
    return this.updateMany({ id: orderId, status: 'placed' }, { status: 'confirmed' })
  }
}

@Controller('products')
export class ProductController {
  private products = inject(ProductService)

  @Public()
  @Get(':id', showProduct)
  show({ params }: Input<typeof showProduct>) {
    return this.products.show(params.id)
  }
}

@Controller('orders')
export class OrderController {
  private orders = inject(OrderService)

  @Get('', listOrders)
  list({ query }: Input<typeof listOrders>, c: Context) {
    return this.orders.list(customerOf(c), query)
  }

  @Get(':id', showOrder)
  show({ params }: Input<typeof showOrder>, c: Context) {
    return this.orders.show(customerOf(c), params.id)
  }

  @Post('', placeOrder)
  place({ body }: Input<typeof placeOrder>, c: Context) {
    return this.orders.place(customerOf(c), body.lines)
  }
}

/** What differs between a test, one process and several. Without Redis all of it is in memory. */
export interface Adapters {
  redis?: Redis | undefined
  queue?: QueueAdapter | undefined
  providers?: Provider[]
  /** Requests of one customer in a minute, or of one address on a public route. */
  limit?: number
  /** What the keys in Redis begin with. Two applications on one Redis need two. */
  prefix?: string
}

export const options = ({ redis, queue, providers = [], limit = 300, prefix = 'orders' }: Adapters = {}) =>
  ({
    controllers: [ProductController, OrderController],
    providers,
    plugins: [
      // The first plugin stops last: the others still need the connection when they stop.
      { name: 'redis', stop: async () => void (await redis?.quit()) },
      jwtAuth<Claims>({ secret: () => inject(AuthEnv).JWT_SECRET, alg: 'HS256' }),
      rateLimit({
        limit,
        window: 60_000,
        key: (c) => Caller.find(c)?.sub,
        ...(redis && { store: limitStore(redis, { prefix: `${prefix}:rate-limit:` }) }),
      }),
      cache(redis ? { store: cacheStore(redis, { prefix: `${prefix}:cache:` }) } : {}),
      queues(queue ? { adapter: queue } : {}),
      outbox({ database: Database, table: outboxMessages }),
    ],
    guards: [SignedIn],
    requireGuards: true,
    health: true,
    mapError: databaseErrors({
      // A token of a customer who was deleted since.
      orders_customer_id_customers_id_fkey: () => new UnauthorizedException('No such customer'),
    }),
  }) satisfies AppOptions

export const buildApp = (adapters?: Adapters) => createApp(options(adapters))
```

## examples/orders/main.ts

```ts
import { memoryDatabase } from 'hinojs/drizzle'
import { listen } from 'hinojs/node'
import { bullmq } from 'hinojs/queue/bullmq'
import { sign } from 'hono/jwt'
import { Redis } from 'ioredis'
import { AuthEnv, buildApp } from './app.js'
import { Database, migrations } from './database.js'
import { customers, products } from './schema.js'

// JWT_SECRET must be set. Without DATABASE_URL and REDIS_URL everything is in this process.
const { DATABASE_URL, REDIS_URL, PORT = '3000' } = process.env

const app = await buildApp({
  redis: REDIS_URL ? new Redis(REDIS_URL) : undefined,
  queue: REDIS_URL ? bullmq({ connection: { url: REDIS_URL }, prefix: 'orders' }) : undefined,
  providers: DATABASE_URL ? [] : [await memoryDatabase(Database, { migrations })],
})

if (!DATABASE_URL) {
  // The database is new and in memory, so there is something to order, and somebody to do it.
  const { db } = app.get(Database)
  await db.insert(customers).values({ name: 'Ada', email: 'ada@example.com' })
  await db.insert(products).values([
    { sku: 'tea', name: 'Tea', price: 450 },
    { sku: 'cup', name: 'Cup', price: 1200 },
  ])
  const exp = Math.floor(Date.now() / 1000) + 3600
  console.log(`Authorization: Bearer ${await sign({ sub: '1', exp }, app.get(AuthEnv).JWT_SECRET, 'HS256')}`)
}

await listen(app, { port: Number(PORT) })
```

## examples/orders/app.test.ts

```ts
import { PGlite } from '@electric-sql/pglite'
import { drizzle } from 'drizzle-orm/pglite'
import { migrate } from 'drizzle-orm/pglite/migrator'
import type { App } from 'hinojs'
import { defineDatabase, memoryDatabase } from 'hinojs/drizzle'
import { Outbox, testOutbox } from 'hinojs/outbox'
import { memoryQueue, Queues } from 'hinojs/queue'
import { createTestApp } from 'hinojs/testing'
import { sign } from 'hono/jwt'
import { expect, test } from 'vitest'
import { AuthEnv, ConfirmOrder, OrderService, options, ProductService } from './app.js'
import { Database, migrations } from './database.js'
import { customers, orders, products, relations } from './schema.js'

const JWT_SECRET = 'a-secret-of-32-characters-for-tests'

/** Ada is customer 1 and Bob is 2. Tea is product 1 and costs 4.50, a cup is 2 and costs 12.00. */
async function testApp(limit?: number) {
  const queue = memoryQueue()
  const app = await createTestApp({
    ...options({ queue, ...(limit && { limit }) }),
    // `testOutbox()` writes the messages and does not send them until `flush()`.
    overrides: [
      await memoryDatabase(Database, { migrations }),
      { provide: AuthEnv, useValue: { JWT_SECRET } },
      testOutbox(),
    ],
  })
  const { db } = app.get(Database)
  await db.insert(customers).values([
    { name: 'Ada', email: 'ada@example.com' },
    { name: 'Bob', email: 'bob@example.com' },
  ])
  await db.insert(products).values([
    { sku: 'tea', name: 'Tea', price: 450 },
    { sku: 'cup', name: 'Cup', price: 1200 },
  ])
  return { app, db, queue }
}

async function as(app: App, customer: number, path: string, body?: unknown) {
  const exp = Math.floor(Date.now() / 1000) + 60
  const authorization = `Bearer ${await sign({ sub: String(customer), exp }, JWT_SECRET, 'HS256')}`
  if (body === undefined) return app.request(path, { headers: { authorization } })
  return app.request(path, {
    method: 'POST',
    headers: { authorization, 'content-type': 'application/json' },
    body: JSON.stringify(body),
  })
}

const teaAndCup = {
  lines: [
    { productId: 2, quantity: 1 },
    { productId: 1, quantity: 2 },
  ],
}

test('an order is placed, confirmed by its job, and shown with its lines', async () => {
  const { app, queue } = await testApp()
  const placed = await as(app, 1, '/orders', teaAndCup)
  expect(placed.status).toBe(201)
  expect(await placed.json()).toMatchObject({ id: 1, customerId: 1, status: 'placed', total: 2100 })

  await app.get(Outbox).flush()
  await queue.idle()
  const shown = await as(app, 1, '/orders/1')
  expect(shown.status).toBe(200)
  expect(await shown.json()).toEqual({
    id: 1,
    customerId: 1,
    status: 'confirmed',
    total: 2100,
    createdAt: expect.any(String),
    customer: { name: 'Ada', email: 'ada@example.com' },
    lines: [
      { productId: 1, quantity: 2, price: 450, product: { sku: 'tea', name: 'Tea' } },
      { productId: 2, quantity: 1, price: 1200, product: { sku: 'cup', name: 'Cup' } },
    ],
  })
  await app.close()
})

test('a refused order leaves no row and no message', async () => {
  const { app } = await testApp()
  const response = await as(app, 1, '/orders', {
    lines: [
      { productId: 1, quantity: 1 },
      { productId: 99, quantity: 1 },
    ],
  })
  expect(response.status).toBe(400)
  const [line] = teaAndCup.lines
  expect((await as(app, 1, '/orders', { lines: [line, line] })).status).toBe(400)
  // The token is valid, and its customer is not there.
  expect((await as(app, 77, '/orders', teaAndCup)).status).toBe(401)
  expect(await app.get(OrderService).count()).toBe(0)
  expect(await app.get(Outbox).messages()).toEqual([])
  await app.close()
})

test('a job that comes twice does not change an order that has moved on', async () => {
  const { app, queue } = await testApp()
  await as(app, 1, '/orders', teaAndCup)
  await app.get(OrderService).update(1, { status: 'shipped' })
  await app.get(Queues).add(ConfirmOrder, { orderId: 1 })
  await queue.idle()
  expect(await app.get(OrderService).getById(1)).toMatchObject({ status: 'shipped' })
  await app.close()
})

test('the list has the newest first, page by page, with filters', async () => {
  const { app, db } = await testApp()
  // Two of them at the same moment: the id decides, and none is lost between two pages.
  await db.insert(orders).values(
    ['01', '02', '02', '03', '04'].map((day, i) => ({
      customerId: 1,
      total: 100,
      status: i % 2 ? ('shipped' as const) : ('confirmed' as const),
      createdAt: new Date(`2026-01-${day}T12:00:00Z`),
    })),
  )
  await db.insert(orders).values({ customerId: 2, total: 100 })

  const list = async (query: string) => {
    const response = await as(app, 1, `/orders?${query}`)
    expect(response.status).toBe(200)
    const page = (await response.json()) as { items: { id: number }[]; nextCursor: string | null }
    return { ids: page.items.map(({ id }) => id), next: page.nextCursor }
  }
  const first = await list('limit=3')
  expect(first.ids).toEqual([5, 4, 3])
  expect(await list(`limit=3&cursor=${first.next}`)).toEqual({ ids: [2, 1], next: null })
  expect((await list('status=shipped')).ids).toEqual([4, 2])
  expect((await list('since=2026-01-02&until=2026-01-04')).ids).toEqual([4, 3, 2])
  expect((await as(app, 1, '/orders?status=lost')).status).toBe(400)
  await app.close()
})

test('an order is for its customer only', async () => {
  const { app } = await testApp()
  await as(app, 1, '/orders', teaAndCup)
  expect((await as(app, 2, '/orders/1')).status).toBe(404)
  expect(await (await as(app, 2, '/orders')).json()).toMatchObject({ items: [] })
  expect((await app.request('/orders')).status).toBe(401)
  await app.close()
})

test('a product comes from the cache, and an order has the price of the table', async () => {
  const { app } = await testApp()
  const price = async () => ((await (await app.request('/products/1')).json()) as { price: number }).price
  expect(await price()).toBe(450)
  await app.get(ProductService).update(1, { price: 500 })
  expect(await price()).toBe(450)
  const placed = await as(app, 1, '/orders', { lines: [{ productId: 1, quantity: 1 }] })
  expect(await placed.json()).toMatchObject({ total: 500 })
  expect((await app.request('/products/99')).status).toBe(404)
  await app.close()
})

// Counted and not timed: these numbers are the same on every machine. PGlite's driver sends `begin` and
// `commit` past the logger, so on a server an order that is placed has two more.
test('no request sends more statements than it needs', async () => {
  let sent = 0
  const db = drizzle({ client: new PGlite(), relations, logger: { logQuery: () => void sent++ } })
  await migrate(db, { migrationsFolder: migrations })
  const { Database: Counted } = defineDatabase(relations, () => db)
  const app = await createTestApp({
    ...options({ queue: memoryQueue() }),
    overrides: [
      { provide: Database, useClass: Counted },
      { provide: AuthEnv, useValue: { JWT_SECRET } },
      testOutbox(),
    ],
  })
  await db.insert(customers).values({ name: 'Ada', email: 'ada@example.com' })
  await db.insert(products).values([
    { sku: 'tea', name: 'Tea', price: 450 },
    { sku: 'cup', name: 'Cup', price: 1200 },
  ])
  const statements = async (path: string, body?: unknown) => {
    sent = 0
    expect((await as(app, 1, path, body)).ok).toBe(true)
    return sent
  }

  // The products of the lines, the order, its lines and the message of its job, however many lines.
  expect(await statements('/orders', teaAndCup)).toBe(4)
  expect(await statements('/orders')).toBe(1)
  expect(await statements('/orders?status=placed&limit=1')).toBe(1)
  expect(await statements('/orders/1')).toBe(1)
  expect(await statements('/products/1')).toBe(1)
  expect(await statements('/products/1')).toBe(0) // from the cache
  await app.close()
})

test('a customer has a limit of requests, and another one has their own', async () => {
  const { app } = await testApp(2)
  expect((await as(app, 1, '/orders')).status).toBe(200)
  expect((await as(app, 1, '/orders')).status).toBe(200)
  expect((await as(app, 1, '/orders')).status).toBe(429)
  expect((await as(app, 2, '/orders')).status).toBe(200)
  await app.close()
})
```

## examples/orders/database.ts

```ts
import { fileURLToPath } from 'node:url'
import { drizzle } from 'drizzle-orm/node-postgres'
import { createConfig, inject } from 'hinojs'
import { defineDatabase } from 'hinojs/drizzle'
import { z } from 'zod'
import { relations } from './schema.js'

export const migrations = fileURLToPath(new URL('./migrations', import.meta.url))

export const DatabaseEnv = createConfig(z.object({ DATABASE_URL: z.url() }), { name: 'environment' })

export const { Database, Repository } = defineDatabase(relations, () =>
  drizzle(inject(DatabaseEnv).DATABASE_URL, { relations }),
)
```

## examples/orders/drizzle.config.ts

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

## examples/orders/schema.ts

```ts
// The tables, and nothing else from the application. Drizzle Kit loads this file by itself to
// write migrations, so it imports no service. `hinojs/outbox` is an installed package for it.
import { defineRelations } from 'drizzle-orm'
import { index, integer, pgTable, primaryKey, text, timestamp } from 'drizzle-orm/pg-core'
import { outboxTable } from 'hinojs/outbox'

export const customers = pgTable('customers', {
  id: integer().primaryKey().generatedAlwaysAsIdentity(),
  name: text().notNull(),
  email: text().notNull().unique('customers_email_unique'),
})

export const products = pgTable('products', {
  id: integer().primaryKey().generatedAlwaysAsIdentity(),
  sku: text().notNull().unique('products_sku_unique'),
  name: text().notNull(),
  price: integer().notNull(), // in cents: a float cannot hold 0.10
})

export const orders = pgTable(
  'orders',
  {
    id: integer().primaryKey().generatedAlwaysAsIdentity(),
    customerId: integer('customer_id')
      .notNull()
      .references(() => customers.id),
    status: text({ enum: ['placed', 'confirmed', 'shipped', 'cancelled'] })
      .notNull()
      .default('placed'),
    total: integer().notNull(),
    createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  },
  // The list, without and with a status. Each index has the filter first and then the order of the
  // list, so a page is read from the index and nothing is sorted.
  (t) => [
    index('orders_customer').on(t.customerId, t.createdAt, t.id),
    index('orders_customer_status').on(t.customerId, t.status, t.createdAt, t.id),
  ],
)

// The price as it was when it was sold: the product may cost more tomorrow.
export const orderLines = pgTable(
  'order_lines',
  {
    orderId: integer('order_id')
      .notNull()
      .references(() => orders.id, { onDelete: 'cascade' }),
    productId: integer('product_id')
      .notNull()
      .references(() => products.id),
    quantity: integer().notNull(),
    price: integer().notNull(),
  },
  // A product is once in an order. The key begins with the order, so it finds the lines too.
  (t) => [primaryKey({ columns: [t.orderId, t.productId] })],
)

// The messages that are not sent yet: see docs/outbox.md.
export const outboxMessages = outboxTable()

export const relations = defineRelations(
  { customers, products, orders, orderLines, outboxMessages },
  (r) => ({
    orders: {
      customer: r.one.customers({ from: r.orders.customerId, to: r.customers.id, optional: false }),
      lines: r.many.orderLines({ from: r.orders.id, to: r.orderLines.orderId }),
    },
    orderLines: {
      product: r.one.products({ from: r.orderLines.productId, to: r.products.id, optional: false }),
    },
  }),
)
```
