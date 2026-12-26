# Example: cache

Caching: keep what is costly to load for a minute with getOrSet, in memory or Redis, and drop it by tag when a write makes it old.

## examples/cache/app.ts

```ts
/**
 * Caching: keep what is costly to load for a minute with getOrSet, in memory or Redis, and
 * drop it by tag when a write makes it old.
 *
 * Guide: docs/cache.md
 *
 * Not like Nest: no `@nestjs/cache-manager`, no `CacheInterceptor` and no `@CacheTTL()`. The
 * service asks `inject(Cache)` itself, with a lifetime in milliseconds for each entry, and
 * says with tags what a write drops. No route's response is cached.
 */
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Put,
} from 'hinojs'
import { Cache, type CacheStore, cache } from 'hinojs/cache'
import { z } from 'zod'

export interface Product {
  id: number
  name: string
  price: number
}

/** Stands for a database. `reads` counts what reached it. */
@Injectable()
export class ProductTable {
  reads = 0
  readonly #rows = new Map<number, Product>([
    [1, { id: 1, name: 'tea', price: 4 }],
    [2, { id: 2, name: 'coffee', price: 9 }],
  ])

  async find(id: number): Promise<Product | undefined> {
    this.reads++
    return this.#rows.get(id)
  }

  async cheaperThan(price: number): Promise<Product[]> {
    this.reads++
    return [...this.#rows.values()].filter((product) => product.price < price)
  }

  async setPrice(id: number, price: number): Promise<boolean> {
    const row = this.#rows.get(id)
    if (row) this.#rows.set(id, { ...row, price })
    return row !== undefined
  }
}

@Injectable()
export class ProductService {
  private table = inject(ProductTable)
  private cache = inject(Cache)

  async find(id: number) {
    // `null` remembers that there is no such product. `undefined` is not stored.
    const product = await this.cache.getOrSet(
      `product:${id}`,
      async () => (await this.table.find(id)) ?? null,
      { ttl: 60_000 },
    )
    if (!product) throw new NotFoundException(`No product ${id}`)
    return product
  }

  cheaperThan(price: number) {
    // The key holds everything the answer depends on. The tag drops all searches at once.
    return this.cache.getOrSet(`products:under:${price}`, () => this.table.cheaperThan(price), {
      ttl: 60_000,
      tags: ['searches'],
    })
  }

  async reprice(id: number, price: number) {
    if (!(await this.table.setPrice(id, price))) throw new NotFoundException(`No product ${id}`)
    // After the write: what is dropped before it can be loaded again with the old price.
    await this.cache.delete(`product:${id}`)
    await this.cache.deleteTags('searches')
  }
}

const byId = { params: z.object({ id: z.coerce.number().int() }) }
const search = { query: z.object({ under: z.coerce.number().positive() }) }
const reprice = { ...byId, body: z.object({ price: z.number().positive() }) }

@Controller('products')
export class ProductController {
  private products = inject(ProductService)

  @Get('', search)
  search({ query }: Input<typeof search>) {
    return this.products.cheaperThan(query.under)
  }

  @Get(':id', byId)
  get({ params }: Input<typeof byId>) {
    return this.products.find(params.id)
  }

  @Put(':id', reprice)
  async reprice({ params, body }: Input<typeof reprice>) {
    await this.products.reprice(params.id, body.price)
  }
}

export const options = ({ store }: { store?: CacheStore } = {}) =>
  ({
    controllers: [ProductController],
    plugins: [cache(store ? { store } : {})],
  }) satisfies AppOptions

export const buildApp = () => createApp(options())
```

## examples/cache/main.ts

```ts
import { createApp } from 'hinojs'
import { redisStore } from 'hinojs/cache'
import { listen } from 'hinojs/node'
import { Redis } from 'ioredis'
import { options } from './app.js'

// Without REDIS_URL the app keeps its entries in its own memory, which is right for one process.
const url = process.env.REDIS_URL
const redis = url ? new Redis(url) : undefined
const base = options(redis ? { store: redisStore(redis) } : {})

const app = await createApp({
  ...base,
  plugins: [{ name: 'redis', stop: async () => void (await redis?.quit()) }, ...base.plugins],
})

await listen(app, { port: Number(process.env.PORT ?? 3000) })
```

## examples/cache/app.test.ts

```ts
import { cache, memoryStore } from 'hinojs/cache'
import { events, memoryTransport } from 'hinojs/events'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options, ProductTable } from './app.js'

const put = (price: number) => ({
  method: 'PUT',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ price }),
})

test('a product is read once, also by many callers at the same time', async () => {
  const app = await createTestApp(options())
  const responses = await Promise.all(Array.from({ length: 10 }, () => app.request('/products/1')))
  expect(await responses[9]!.json()).toEqual({ id: 1, name: 'tea', price: 4 })
  await app.request('/products/1')
  expect(app.get(ProductTable).reads).toBe(1)
})

test('a product that is not there is remembered too', async () => {
  const app = await createTestApp(options())
  expect((await app.request('/products/9')).status).toBe(404)
  expect((await app.request('/products/9')).status).toBe(404)
  expect(app.get(ProductTable).reads).toBe(1)
})

test('a new price drops the product and the searches', async () => {
  const app = await createTestApp(options())
  const cheap = async () => ((await (await app.request('/products?under=5')).json()) as unknown[]).length
  await app.request('/products/2')
  expect(await cheap()).toBe(1)

  expect((await app.request('/products/2', put(3))).status).toBe(204)
  expect(await (await app.request('/products/2')).json()).toEqual({ id: 2, name: 'coffee', price: 3 })
  expect(await cheap()).toBe(2)
})

test('with events, the other instance drops what one has changed', async () => {
  const transport = memoryTransport()
  const table = new ProductTable()
  // Two instances of the app, each with its own memory, in front of one database.
  const instance = () =>
    createTestApp({
      ...options(),
      plugins: [events({ transport }), cache({ store: memoryStore() })],
      providers: [{ provide: ProductTable, useValue: table }],
    })
  const [a, b] = await Promise.all([instance(), instance()])
  await b.request('/products/1')
  await a.request('/products/1', put(5))
  expect(await (await b.request('/products/1')).json()).toEqual({ id: 1, name: 'tea', price: 5 })
})
```
