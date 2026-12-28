# Example: shop

A shop as a small project: products, orders and payment, with the features together as an application needs them. Stock that stays right under concurrent orders, one transaction over several services (Drizzle), sign-in by token, permissions for each order, idempotent payment, a signed webhook, mail through the outbox, a cache and files. README.md has the map of the files and "how do I add a ...".

## examples/shop/app.ts

```ts
/**
 * A shop as a small project: products, orders and payment, with the features together as an
 * application needs them. Stock that stays right under concurrent orders, one transaction over several
 * services (Drizzle), sign-in by token, permissions for each order, idempotent payment, a signed
 * webhook, mail through the outbox, a cache and files. README.md has the map of the files and "how do I
 * add a ...".
 *
 * Guides: docs/repositories.md, docs/permissions.md, docs/idempotency.md, docs/outbox.md,
 * docs/webhooks.md, docs/cache.md.
 *
 * Not like Nest: there is no module for products or orders. A folder is only a folder, a
 * controller is listed below, and a service is found because something injects it.
 */
import { type AppOptions, createApp } from 'hinojs'
import { SignedIn } from 'hinojs/auth'
import { jwtAuth } from 'hinojs/auth/jwt'
import { cache, redisStore as cacheStore } from 'hinojs/cache'
import { databaseErrors } from 'hinojs/drizzle'
import { idempotency, redisStore as idempotencyStore } from 'hinojs/idempotency'
import { mail } from 'hinojs/mail'
import { openapi } from 'hinojs/openapi'
import { outbox } from 'hinojs/outbox'
import { queues } from 'hinojs/queue'
import { redisStore as limitStore, rateLimit } from 'hinojs/rate-limit'
import { schedule } from 'hinojs/schedule'
import { storage } from 'hinojs/storage'
import { requestId } from 'hono/request-id'
import { secureHeaders } from 'hono/secure-headers'
import { Caller, type Claims, permits } from './access.js'
import { AccountController } from './accounts/accounts.controller.js'
import type { Adapters } from './adapters.js'
import { Env } from './config.js'
import { Database } from './database.js'
import { AbandonedOrders } from './orders/abandoned.js'
import { OrderController } from './orders/orders.controller.js'
import { PaymentController } from './payments/payments.controller.js'
import { PhotoController } from './products/photos.controller.js'
import { ProductController } from './products/products.controller.js'
import { outboxMessages } from './schema.js'

/** Everything that differs between a laptop, a test and production comes in as `adapters`. */
export const options = ({ env, redis, queue, transport, files, providers }: Adapters) =>
  ({
    controllers: [AccountController, ProductController, PhotoController, OrderController, PaymentController],
    providers: [{ provide: Env, useValue: env }, AbandonedOrders, ...providers],
    plugins: [
      // The first plugin stops last: the others still need the connection when they stop.
      { name: 'redis', stop: async () => void (await redis?.quit()) },
      jwtAuth<Claims>({ secret: () => env.JWT_SECRET, alg: 'HS256', permissions: () => permits }),
      rateLimit({
        limit: 300,
        window: 60_000,
        key: (c) => Caller.find(c)?.sub,
        ...(redis && { store: limitStore(redis, { prefix: 'shop:rate-limit:' }) }),
      }),
      idempotency({
        caller: (c) => Caller.find(c)?.sub,
        ...(redis && { store: idempotencyStore(redis, { prefix: 'shop:idempotency:' }) }),
      }),
      cache(redis ? { store: cacheStore(redis, { prefix: 'shop:cache:' }) } : {}),
      storage({ adapter: files }),
      queues(queue ? { adapter: queue } : {}),
      mail({ transport, from: { name: 'Shop', address: env.MAIL_FROM } }),
      outbox({ database: Database, table: outboxMessages }),
      schedule(),
      openapi({
        info: { title: 'Shop', version: '1.0.0' },
        ui: 'docs',
        // For everybody: a browser that opens the page has no token for the guard below.
        public: true,
        securitySchemes: { bearer: { type: 'http', scheme: 'bearer', bearerFormat: 'JWT' } },
        security: [{ bearer: [] }],
      }),
    ],
    // Every route needs a token unless it says @Public(), so a forgotten decorator closes a route.
    guards: [SignedIn],
    requireGuards: true,
    // The photos of the products are for the pages of a front end, which has another origin.
    middleware: [requestId(), secureHeaders({ crossOriginResourcePolicy: 'cross-origin' })],
    ...(env.TRUST_PROXY && { trustProxy: env.TRUST_PROXY }),
    // The path, the status and the time of each request. No query, no body and no address.
    accessLog: { skip: (c) => c.req.path.startsWith('/health') },
    health: { live: true, ready: true },
    mapError: databaseErrors({
      users_email_unique: 'That email is already registered',
      products_sku_unique: 'A product with that SKU is already there',
    }),
  }) satisfies AppOptions

export const buildApp = (adapters: Adapters) => createApp(options(adapters))
```

## examples/shop/main.ts

```ts
import { randomBytes } from 'node:crypto'
import { listen } from 'hinojs/node'
import { AccountService } from './accounts/accounts.service.js'
import { fromEnvironment } from './adapters.js'
import { buildApp } from './app.js'
import { ProductService } from './products/products.service.js'
import { seedProducts } from './seed.js'

const adapters = await fromEnvironment()
const { env } = adapters
const app = await buildApp(adapters)

if (!env.DATABASE_URL) {
  // The database is new and in memory, so there is something to look at, and somebody to do it.
  await seedProducts(app.get(ProductService))
  const password = randomBytes(12).toString('base64url')
  await app.get(AccountService).register('admin@shop.example', password, 'admin')
  console.log(`Try it: http://localhost:${env.PORT}/docs, as admin@shop.example with ${password}`)
}

await listen(app, {
  port: env.PORT,
  // In development for this machine alone: the payments are not real, and the mail is on the screen.
  hostname: env.NODE_ENV === 'production' ? '0.0.0.0' : '127.0.0.1',
  // Time for the load balancer to see that /health/ready says no, before connections are refused.
  shutdownDelay: env.NODE_ENV === 'production' ? 5_000 : 0,
})
```

## examples/shop/app.test.ts

```ts
// The whole way of an order, and who may see what. The tests of one domain are in its folder.
import { parseConfig } from 'hinojs'
import { Outbox } from 'hinojs/outbox'
import { runCommand } from 'hinojs/tasks'
import { expect, test, vi } from 'vitest'
import { type Claims, permits } from './access.js'
import { fromEnvironment } from './adapters.js'
import { commands } from './commands.js'
import { environment } from './config.js'
import { clientOf, once, testShop } from './testing.js'

test('from the registration to the mail that says it is paid', async () => {
  const shop = await testShop()
  const tea = await shop.product({ price: 850, stock: 5 })
  const guest = clientOf(shop.app)
  const account = { email: 'Ada@Example.com', password: 'a long password' }
  await guest.accounts.register({ body: account })
  const { token } = await guest.accounts.signIn({ body: account })
  const ada = clientOf(shop.app, token)

  const order = await ada.orders.place({ body: { items: [{ productId: tea.id, quantity: 2 }] } }, once())
  expect(order).toMatchObject({ status: 'pending', total: 1700, items: [{ price: 850, quantity: 2 }] })
  const payment = await ada.payments.pay({ params: { id: order.id } }, once())
  expect(payment.url).toContain(payment.id)

  expect((await shop.webhook('payment.succeeded', payment)).status).toBe(204)
  expect((await ada.orders.show({ params: { id: order.id } })).status).toBe('paid')
  await shop.app.get(Outbox).flush()
  await shop.queue.idle()
  expect(shop.sent).toHaveLength(1)
  expect(shop.sent[0]).toMatchObject({ to: [{ address: 'ada@example.com' }] })
  expect(shop.sent[0]?.text).toContain('17.00 EUR')
  await shop.app.close()
})

test('no route with an :id gives an order to a stranger, or a product to a customer', async () => {
  const shop = await testShop()
  const tea = await shop.product()
  const [ada, stranger] = [await shop.user(), await shop.user()]
  const body = { items: [{ productId: tea.id, quantity: 1 }] }
  const order = await ada.client.orders.place({ body }, once())

  // A new route is in this list by itself. One that needs a body needs a valid one here, for a 400
  // would say nothing about who may.
  const bodies: Record<string, object> = {
    'PATCH /products/:id': { name: 'Mine' },
    'POST /products/:id/restock': { quantity: 1 },
  }
  const routes = shop.app.routes().filter((route) => route.path.includes(':id') && !route.public)
  expect(routes).toHaveLength(6)
  for (const { method, path } of routes) {
    const name = `${method} ${path}`
    const status = async (headers: Record<string, string>) => {
      const response = await shop.app.request(path.replace(':id', String(order.id)), {
        method,
        headers: { ...headers, ...once().headers, 'content-type': 'application/json' },
        ...(bodies[name] && { body: JSON.stringify(bodies[name]) }),
      })
      return response.status
    }
    expect(await status(stranger.headers), name).toBe(path.startsWith('/orders') ? 404 : 403)
    expect(await status({}), `${name} without a token`).toBe(401)
  }
  expect((await stranger.client.orders.list({ query: {} })).items).toEqual([])
  expect((await ada.client.orders.show({ params: { id: order.id } })).status).toBe('pending')

  // The staff reads every order, and pays for nobody.
  const admin = await shop.user('admin')
  expect((await admin.client.orders.show({ params: { id: order.id } })).id).toBe(order.id)
  await expect(admin.client.payments.pay({ params: { id: order.id } }, once())).rejects.toMatchObject({
    status: 404,
  })
  await shop.app.close()
})

test('production does not start with a default', () => {
  const start = (env: Record<string, string>) => () => parseConfig(environment, { source: () => env })
  expect(start({ NODE_ENV: 'production' })).toThrow(/DATABASE_URL[\s\S]*JWT_SECRET/)
  const all = {
    NODE_ENV: 'production',
    DATABASE_URL: 'postgres://db/shop',
    REDIS_URL: 'redis://redis',
    SMTP_URL: 'smtp://mail',
    FILES_DIR: '/files',
    JWT_SECRET: 'x'.repeat(32),
    PAYMENT_WEBHOOK_SECRET: 'whsec_eA==',
  }
  // How many proxies there are has to be said, and "none" is an answer.
  expect(start(all)).toThrow(/TRUST_PROXY/)
  expect(start({ ...all, TRUST_PROXY: '0' })().TRUST_PROXY).toBe(0)
  // Without NODE_ENV the secrets are random, and so not in this repository.
  expect(start({})().JWT_SECRET).not.toBe(start({})().JWT_SECRET)
})

test('the document has every route, and the commands do their work', async () => {
  const shop = await testShop()
  const document = (await (await shop.app.request('/openapi.json')).json()) as { paths: object }
  expect(Object.keys(document.paths)).toContain('/orders/{id}/payments')
  expect((await shop.app.request('/health/ready')).status).toBe(200)

  await runCommand(shop.app, commands.seed, [])
  await runCommand(shop.app, commands.seed, [])
  expect((await clientOf(shop.app).products.list({ query: {} })).items).toHaveLength(3)
  const ada = await shop.user()
  await runCommand(shop.app, commands['make-admin'], [ada.email])
  expect((await ada.client.accounts.me()).role).toBe('admin')
  await shop.app.close()
})

test('payments that take no money are not used with a real database, unless asked for by name', async () => {
  vi.stubEnv('NODE_ENV', 'development')
  vi.stubEnv('DATABASE_URL', 'postgres://localhost/shop')
  await expect(fromEnvironment()).rejects.toThrow('PAYMENTS=fake')
  vi.stubEnv('PAYMENTS', 'fake')
  await expect(fromEnvironment()).resolves.toBeDefined()
  vi.stubEnv('NODE_ENV', 'production')
  await expect(fromEnvironment()).rejects.toThrow()
  vi.unstubAllEnvs()
})

test('what a customer may do is a list, and nothing else', () => {
  const may = (role: Claims['role'], need: object) =>
    permits({ sub: 'ada', role, exp: 0 })(need as Parameters<ReturnType<typeof permits>>[0])
  const mine = { userId: 'ada' }
  for (const action of ['place', 'read', 'pay', 'cancel']) {
    expect(may('customer', { resource: 'order', action, subject: mine })).toBe(true)
    expect(may('customer', { resource: 'order', action, subject: { userId: 'bob' } })).toBe(false)
  }
  expect(may('admin', { resource: 'order', action: 'pay', subject: { userId: 'bob' } })).toBe(false)
  expect(may('customer', { resource: 'product', action: 'manage' })).toBe(false)
  // What somebody adds, and forgets here, does not compile. If it runs all the same, it is no `true`.
  for (const role of ['customer', 'admin'] as const) {
    expect(may(role, { resource: 'order', action: 'refund', subject: mine })).not.toBe(true)
    expect(may(role, { resource: 'coupon', action: 'manage' })).not.toBe(true)
  }
})
```

## examples/shop/access.ts

```ts
// Who the caller is, and what they may do. The one place to read when you ask "who can ...?".
import { callerKey, definePermissions } from 'hinojs/auth'

/** What a token says. The role is as old as the token, one hour at most. */
export type Claims = { sub: string; role: 'customer' | 'admin'; exp: number }
export const Caller = callerKey<Claims>()

type Can = {
  product: { actions: 'manage' }
  order: { actions: 'place' | 'read' | 'pay' | 'cancel'; subject: { userId: string } }
}
export type OrderAction = Can['order']['actions']
export const { Permission, Access, decide } = definePermissions<Can>()

/**
 * What is allowed, by name. Nobody else gets anything: a new resource or action in `Can` does not
 * compile until it has its line here.
 */
export const permits = (caller: Claims) =>
  decide((need) => {
    const admin = caller.role === 'admin'
    switch (need.resource) {
      case 'product':
        switch (need.action) {
          case 'manage':
            return admin
        }
        break
      case 'order': {
        // Without a subject the question is about some order: whoever is signed in may have one.
        const own = need.subject === undefined || need.subject.userId === caller.sub
        switch (need.action) {
          case 'place':
          case 'pay': // the staff pays for nobody
            return own
          case 'read':
          case 'cancel':
            return own || admin
        }
      }
    }
    return need satisfies never
  })
```

## examples/shop/accounts/accounts.controller.ts

```ts
import { Controller, Get, HttpCode, type Input, inject, Post, Public } from 'hinojs'
import { RateLimit } from 'hinojs/rate-limit'
import type { Context } from 'hono'
import { z } from 'zod'
import { Caller } from '../access.js'
import { AccountService } from './accounts.service.js'

const Account = z.object({ id: z.uuid(), email: z.string(), role: z.enum(['customer', 'admin']) })
const email = z.string().trim().toLowerCase().pipe(z.email().max(254))

const register = {
  // No `role` here: a body that has one is not an admin. The upper limit is for the hash.
  body: z.object({ email, password: z.string().min(12).max(200) }),
  response: Account,
}
const signIn = {
  body: z.object({ email, password: z.string().max(200) }),
  response: z.object({ token: z.string() }),
}
const me = { response: Account }

@Controller()
export class AccountController {
  private accounts = inject(AccountService)

  @Public()
  @Post('accounts', register)
  @RateLimit({ name: 'register', limit: 10, window: 3_600_000, key: 'address' })
  register({ body }: Input<typeof register>): Promise<z.infer<typeof Account>> {
    return this.accounts.register(body.email, body.password)
  }

  // By address, and not by caller: whoever guesses passwords is nobody yet.
  @Public()
  @Post('sign-in', signIn)
  @HttpCode(200)
  @RateLimit({ name: 'sign-in', limit: 10, window: 60_000, key: 'address' })
  async signIn({ body }: Input<typeof signIn>) {
    return { token: await this.accounts.signIn(body.email, body.password) }
  }

  @Get('me', me)
  me(_input: Input<typeof me>, c: Context): Promise<z.infer<typeof Account>> {
    return this.accounts.getById(Caller.get(c).sub)
  }
}
```

## examples/shop/accounts/accounts.service.ts

```ts
import { Injectable, inject, UnauthorizedException } from 'hinojs'
import { sign } from 'hono/jwt'
import type { Claims } from '../access.js'
import { Env } from '../config.js'
import { Repository } from '../database.js'
import { checkPassword, hashPassword } from './password.js'

const HOUR = 3600

@Injectable()
export class AccountService extends Repository('users') {
  private env = inject(Env)

  async register(email: string, password: string, role: Claims['role'] = 'customer') {
    return this.insert({ email, passwordHash: await hashPassword(password), role })
  }

  async signIn(email: string, password: string) {
    const user = await this.findFirst({ where: { email } })
    // One answer for both, so that it does not say which of the two was wrong.
    if (!(await checkPassword(password, user?.passwordHash)) || !user) {
      throw new UnauthorizedException('Wrong email or password')
    }
    return this.tokenFor(user)
  }

  tokenFor(user: { id: string; role: Claims['role'] }) {
    const claims: Claims = { sub: user.id, role: user.role, exp: Math.floor(Date.now() / 1000) + HOUR }
    return sign(claims, this.env.JWT_SECRET, 'HS256')
  }
}
```

## examples/shop/accounts/accounts.test.ts

```ts
import { expect, test } from 'vitest'
import { clientOf, testShop } from '../testing.js'

const account = { email: 'ada@example.com', password: 'a long password' }

test('nobody registers as an admin, or twice', async () => {
  const { app } = await testShop()
  const guest = clientOf(app)
  const sent = { ...account, role: 'admin' }
  expect(await guest.accounts.register({ body: sent })).toMatchObject({ role: 'customer' })
  await expect(guest.accounts.register({ body: account })).rejects.toMatchObject({ status: 409 })
  await app.close()
})

test('a wrong password and an unknown email get the same answer, and the guesses end', async () => {
  const { app } = await testShop()
  const signIn = (body: typeof account) =>
    app.request('/sign-in', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify(body),
    })
  await clientOf(app).accounts.register({ body: account })
  const wrong = await signIn({ ...account, password: 'another password' })
  const unknown = await signIn({ ...account, email: 'bob@example.com' })
  expect([wrong.status, unknown.status]).toEqual([401, 401])
  expect(await wrong.json()).toEqual(await unknown.json())

  for (let n = 3; n <= 10; n++) await signIn({ email: 'bob@example.com', password: 'x' })
  expect((await signIn(account)).status).toBe(429)
  await app.close()
})
```

## examples/shop/accounts/password.ts

```ts
import { randomBytes, type ScryptOptions, scrypt, timingSafeEqual } from 'node:crypto'

// The cost that OWASP names for scrypt with 32 MiB. It runs in Node's thread pool, not in the event loop.
const cost: ScryptOptions = { N: 2 ** 15, r: 8, p: 3, maxmem: 64 * 1024 * 1024 }
const derive = (password: string, salt: Buffer) =>
  new Promise<Buffer>((resolve, reject) =>
    scrypt(password, salt, 32, cost, (error, key) => (error ? reject(error) : resolve(key))),
  )

export async function hashPassword(password: string): Promise<string> {
  const salt = randomBytes(16)
  return `${salt.toString('hex')}:${(await derive(password, salt)).toString('hex')}`
}

const nobody = `${'0'.repeat(32)}:${'0'.repeat(64)}`

/** Takes as long without a hash as with one, so the time does not tell which emails have an account. */
export async function checkPassword(password: string, hash: string | undefined): Promise<boolean> {
  const [salt = '', key = ''] = (hash ?? nobody).split(':')
  const same = timingSafeEqual(await derive(password, Buffer.from(salt, 'hex')), Buffer.from(key, 'hex'))
  return same && hash !== undefined
}
```

## examples/shop/adapters.ts

```ts
// What the app talks to. Without a variable it is in this process, so `npx tsx main.ts` needs no
// server; with DATABASE_URL, REDIS_URL, SMTP_URL and FILES_DIR it is the real thing.
import { type Provider, parseConfig } from 'hinojs'
import { memoryDatabase } from 'hinojs/drizzle'
import type { MailTransport } from 'hinojs/mail'
import { smtp } from 'hinojs/mail/smtp'
import type { QueueAdapter } from 'hinojs/queue'
import { bullmq } from 'hinojs/queue/bullmq'
import { diskStorage, memoryStorage, type StorageAdapter } from 'hinojs/storage'
import { Redis } from 'ioredis'
import { type Environment, environment } from './config.js'
import { Database, migrations } from './database.js'
import { FakePayments } from './payments/fake-provider.js'
import { PaymentProvider } from './payments/provider.js'

export interface Adapters {
  env: Environment
  redis?: Redis
  queue?: QueueAdapter
  transport: MailTransport
  files: StorageAdapter
  providers: Provider[]
}

/** A mail server on this machine, such as Mailpit, has no TLS. Any other has to. */
const LOCAL = /^smtp:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/

/** Development only: it prints the address and the text. */
const terminalMail: MailTransport = {
  async send({ to, subject, text }) {
    console.log(`\nMail to ${to.map(({ address }) => address).join(', ')}: ${subject}\n${text}\n`)
    return undefined
  },
}

export async function fromEnvironment(): Promise<Adapters> {
  const env = parseConfig(environment, { name: 'environment' })
  // A real database without NODE_ENV=production is a server where somebody forgot it, or a trial.
  if (env.NODE_ENV === 'production' || (env.DATABASE_URL && env.PAYMENTS !== 'fake')) {
    throw new Error(
      'FakePayments takes no money: write a PaymentProvider for yours and name it here instead. ' +
        'To try the shop on a real database, set PAYMENTS=fake.',
    )
  }
  const redis = env.REDIS_URL ? new Redis(env.REDIS_URL) : undefined
  return {
    env,
    ...(redis && { redis, queue: bullmq({ connection: { url: env.REDIS_URL! }, prefix: 'shop' }) }),
    transport: env.SMTP_URL ? smtp({ url: env.SMTP_URL, plaintext: LOCAL.test(env.SMTP_URL) }) : terminalMail,
    files: env.FILES_DIR ? diskStorage(env.FILES_DIR) : memoryStorage(),
    providers: [
      { provide: PaymentProvider, useClass: FakePayments },
      // PostgreSQL inside this process (PGlite), with the same migrations, and empty at each start.
      ...(env.DATABASE_URL ? [] : [await memoryDatabase(Database, { migrations })]),
    ],
  }
}
```

## examples/shop/client.ts

```ts
// The typed client, for a front end in the same repository, a script or a test. See docs/client.md
// for a front end that is built apart: it takes the types from here and the manifest as a file.
import type { App } from 'hinojs'
import { type ClientOptions, createClient } from 'hinojs/client'
import { createClientManifest } from 'hinojs/client/manifest'
import { AccountController } from './accounts/accounts.controller.js'
import { OrderController } from './orders/orders.controller.js'
import { PaymentController } from './payments/payments.controller.js'
import { ProductController } from './products/products.controller.js'

export const api = {
  accounts: AccountController,
  products: ProductController,
  orders: OrderController,
  payments: PaymentController,
}

export const clientFor = (app: App, options: ClientOptions) =>
  createClient<typeof api>(createClientManifest(app, api), options)
```

## examples/shop/commands.ts

```ts
import { inject, NotFoundException } from 'hinojs'
import { command, consoleCommand } from 'hinojs/tasks'
import { z } from 'zod'
import { AccountService } from './accounts/accounts.service.js'
import { ProductService } from './products/products.service.js'
import { seedProducts } from './seed.js'

export const commands = {
  seed: command({
    description: 'Adds a few products to try the shop with',
    async run() {
      console.log(`${await seedProducts(inject(ProductService))} products`)
    },
  }),
  // The first admin. There is no route that makes one.
  'make-admin': command({
    description: 'Gives an account the role admin, from its next sign-in on',
    positionals: ['email'],
    args: z.object({ email: z.string().toLowerCase() }),
    async run({ email }) {
      const changed = await inject(AccountService).updateMany({ email }, { role: 'admin' })
      if (changed === 0) throw new NotFoundException('No account with this email')
    },
  }),
  console: consoleCommand,
}
```

## examples/shop/config.ts

```ts
// The environment, checked at boot. In development nothing has to be set. In production what is
// missing stops the start, so that nobody sells with a queue in memory or a made-up secret.
import { randomBytes } from 'node:crypto'
import { createConfig } from 'hinojs'
import { z } from 'zod'

const NEEDED_IN_PRODUCTION = [
  'DATABASE_URL',
  'REDIS_URL',
  'SMTP_URL',
  'FILES_DIR',
  'JWT_SECRET',
  'PAYMENT_WEBHOOK_SECRET',
  'TRUST_PROXY',
] as const

export const environment = z
  .object({
    NODE_ENV: z.enum(['development', 'test', 'production']).default('development'),
    PORT: z.coerce.number().int().default(3000),
    /**
     * How many proxies are in front of the app, 0 for none: see docs/rate-limiting.md. With a wrong 0 all
     * people have the address of the proxy, and one who tries passwords locks everybody out.
     */
    TRUST_PROXY: z.coerce.number().int().min(0).optional(),
    DATABASE_URL: z.url().optional(),
    REDIS_URL: z.url().optional(),
    SMTP_URL: z.url().optional(),
    MAIL_FROM: z.email().default('no-reply@shop.example'),
    FILES_DIR: z.string().min(1).optional(),
    JWT_SECRET: z.string().min(32).optional(),
    PAYMENT_WEBHOOK_SECRET: z.string().startsWith('whsec_').optional(),
    /** `fake`: with a real database too, every order is paid without money. Never in production. */
    PAYMENTS: z.enum(['fake']).optional(),
  })
  .superRefine((env, ctx) => {
    if (env.NODE_ENV !== 'production') return
    for (const name of NEEDED_IN_PRODUCTION) {
      if (env[name] === undefined)
        ctx.addIssue({ code: 'custom', path: [name], message: 'Required in production' })
    }
  })
  // Random, and not a text in this file: if NODE_ENV is forgotten on a server, tokens end with
  // the process, but nobody can sign one with a secret that is on GitHub.
  .transform((env) => ({
    ...env,
    JWT_SECRET: env.JWT_SECRET ?? randomBytes(32).toString('hex'),
    PAYMENT_WEBHOOK_SECRET: env.PAYMENT_WEBHOOK_SECRET ?? `whsec_${randomBytes(32).toString('base64')}`,
  }))

export type Environment = z.output<typeof environment>
export const Env = createConfig(environment, { name: 'environment' })
```

## examples/shop/database.ts

```ts
import { fileURLToPath } from 'node:url'
import { drizzle } from 'drizzle-orm/node-postgres'
import { inject } from 'hinojs'
import { defineDatabase } from 'hinojs/drizzle'
import { Env } from './config.js'
import { relations } from './schema.js'

export const migrations = fileURLToPath(new URL('./migrations', import.meta.url))

export const { Database, Repository } = defineDatabase(relations, () =>
  drizzle({
    connection: {
      connectionString: inject(Env).DATABASE_URL!,
      // A query that hangs must not keep one of the few connections. In milliseconds.
      statement_timeout: 10_000,
      lock_timeout: 5_000,
      idle_in_transaction_session_timeout: 30_000,
    },
    relations,
  }),
)
```

## examples/shop/drizzle.config.ts

```ts
// Read by Drizzle Kit only (`drizzle-kit generate`, `migrate`, `check`), never by the
// application. Run Drizzle Kit from this folder.
import { defineConfig } from 'drizzle-kit'

export default defineConfig({
  dialect: 'postgresql',
  schema: './schema.ts',
  out: './migrations',
  dbCredentials: { url: process.env.DATABASE_URL! },
})
```

## examples/shop/orders/abandoned.ts

```ts
import { HttpException, Injectable, inject, Logger } from 'hinojs'
import { Cron } from 'hinojs/schedule'
import { PaymentService } from '../payments/payments.service.js'
import { OrderService } from './orders.service.js'

const HOUR = 3_600_000

/**
 * An order holds its products from the moment it is placed. This gives back those that nobody paid
 * for. It needs no lock over the instances: `cancel()` locks each order, and a second time does nothing.
 */
@Injectable()
export class AbandonedOrders {
  private orders = inject(OrderService)
  private payments = inject(PaymentService)
  private log = inject(Logger)

  @Cron('*/5 * * * *')
  async cancel() {
    const limit = new Date(Date.now() - HOUR)
    await this.payments.endOld(limit)
    const abandoned = await this.orders.findMany({
      columns: { id: true },
      where: {
        status: 'pending',
        createdAt: { lt: limit },
        NOT: { payments: { status: 'open' } },
      },
      limit: 500,
    })
    for (const { id } of abandoned) {
      try {
        await this.orders.cancel(id)
      } catch (error) {
        // A 409: paid, or a payment has begun, since the query above.
        if (!(error instanceof HttpException)) throw error
      }
    }
    if (abandoned.length > 0) this.log.info('Abandoned orders cancelled', { count: abandoned.length })
  }
}
```

## examples/shop/orders/order-access.ts

```ts
import { Injectable, inject, NotFoundException } from 'hinojs'
import type { Context } from 'hono'
import { Access, type OrderAction } from '../access.js'
import { OrderService } from './orders.service.js'

/** The one way from the `:id` of a request to an order: loaded and asked about, so no route forgets. */
@Injectable()
export class OrderAccess {
  private orders = inject(OrderService)
  private access = inject(Access)

  async find(c: Context, id: number, action: OrderAction) {
    const order = await this.orders.whole(id)
    const may = await this.access.of(c)
    // The same 404 for "not yours" as for "not there": a 403 would tell how many orders the shop has.
    if (!order || !may.can('order', action, order)) throw new NotFoundException('No such order')
    return order
  }
}
```

## examples/shop/orders/orders.controller.ts

```ts
import { Controller, Get, HttpCode, type Input, inject, Post } from 'hinojs'
import { pageOf, pageQuery } from 'hinojs/drizzle/zod'
import { Idempotent } from 'hinojs/idempotency'
import type { Context } from 'hono'
import { z } from 'zod'
import { Caller, Permission } from '../access.js'
import { byId, CURRENCY } from '../validation.js'
import { OrderAccess } from './order-access.js'
import { OrderService } from './orders.service.js'

const Item = z.object({
  productId: z.number(),
  name: z.string(),
  price: z.number(),
  quantity: z.number(),
})
const Summary = z.object({
  id: z.number(),
  status: z.enum(['pending', 'paid', 'cancelled']),
  total: z.number().describe('In cents'),
  currency: z.literal(CURRENCY),
  createdAt: z.iso.datetime(),
})
const Order = Summary.extend({ items: z.array(Item) })

const place = {
  // No price: a client that sends one is not asked. The numbers keep the total inside an integer.
  body: z.object({
    items: z
      .array(
        z.object({
          productId: byId.params.shape.id.pipe(z.number()),
          quantity: z.number().int().min(1).max(20),
        }),
      )
      .min(1)
      .max(50)
      .refine(
        (items) => new Set(items.map((item) => item.productId)).size === items.length,
        'Name each product once',
      ),
  }),
  response: Order,
}
const list = { query: pageQuery({ default: 20, max: 100 }), response: pageOf(Summary) }
const one = { ...byId, response: Order }

const dated = <T extends { createdAt: Date }>(order: T) => ({
  ...order,
  currency: CURRENCY as typeof CURRENCY,
  createdAt: order.createdAt.toISOString(),
})

@Controller('orders')
export class OrderController {
  private orders = inject(OrderService)
  private access = inject(OrderAccess)

  // Sent again after a lost answer, it is the same order and not a second one.
  @Permission('order', 'place')
  @Post('', place)
  @Idempotent()
  async place({ body }: Input<typeof place>, c: Context): Promise<z.infer<typeof Order>> {
    return dated(await this.orders.place(Caller.get(c).sub, body.items))
  }

  // The rule is in the query. To ask about each row would read everybody's.
  @Permission('order', 'read')
  @Get('', list)
  async list({ query }: Input<typeof list>, c: Context) {
    const page = await this.orders.paginate({
      ...query,
      where: { userId: Caller.get(c).sub },
      direction: 'desc',
    })
    return { ...page, items: page.items.map(dated) }
  }

  @Permission('order', 'read')
  @Get(':id', one)
  async show({ params }: Input<typeof one>, c: Context): Promise<z.infer<typeof Order>> {
    return dated(await this.access.find(c, params.id, 'read'))
  }

  @Permission('order', 'cancel')
  @Post(':id/cancel', one)
  @HttpCode(200)
  async cancel({ params }: Input<typeof one>, c: Context): Promise<z.infer<typeof Order>> {
    await this.access.find(c, params.id, 'cancel')
    return dated(await this.orders.cancel(params.id))
  }
}
```

## examples/shop/orders/orders.service.ts

```ts
import { ConflictException, Injectable, inject } from 'hinojs'
import { Mailer } from 'hinojs/mail'
import { Outbox } from 'hinojs/outbox'
import { Repository } from '../database.js'
import { ProductService } from '../products/products.service.js'
import { CURRENCY } from '../validation.js'

@Injectable()
class OrderItems extends Repository('orderItems') {}

const byProduct = (a: { productId: number }, b: { productId: number }) => a.productId - b.productId

/**
 * The row of an order is the one lock for all that happens to it: paying, cancelling, and the
 * news of the payment provider each take it first, and then look at the order.
 */
@Injectable()
export class OrderService extends Repository('orders') {
  private items = inject(OrderItems)
  private products = inject(ProductService)
  private mailer = inject(Mailer)
  private outbox = inject(Outbox)

  /** The order with its items, or `undefined`. */
  whole(id: number) {
    return this.findFirst({ where: { id }, with: { items: true } })
  }

  /** One transaction over three services. If one product is short, nothing was taken. */
  place(userId: string, wanted: { productId: number; quantity: number }[]) {
    return this.transaction(async () => {
      const sold: { productId: number; name: string; price: number; quantity: number }[] = []
      // Always in the order of the ids: two orders with the same products cannot wait for each other.
      for (const { productId, quantity } of [...wanted].sort(byProduct)) {
        // The price is the one of the row. What the client believes it to be is not asked for.
        const { name, price } = await this.products.take(productId, quantity)
        sold.push({ productId, name, price, quantity })
      }
      const total = sold.reduce((sum, item) => sum + item.price * item.quantity, 0)
      const order = await this.insert({ userId, total })
      return {
        ...order,
        items: await this.items.insertMany(sold.map((item) => ({ ...item, orderId: order.id }))),
      }
    })
  }

  /** Cancels an order that is not paid and puts its products back. Twice is the same as once. */
  cancel(id: number) {
    return this.transaction(async () => {
      await this.getById(id, { lock: 'update' })
      const order = await this.findOrThrow({
        where: { id },
        with: { items: true, payments: { where: { status: 'open' } } },
      })
      if (order.status === 'cancelled') return order
      if (order.status === 'paid') throw new ConflictException('The order is paid')
      // The customer may be typing the card number right now.
      if (order.payments.length > 0) throw new ConflictException('A payment for the order is under way')
      for (const { productId, quantity } of [...order.items].sort(byProduct)) {
        await this.products.restock(productId, quantity)
      }
      await this.update(id, { status: 'cancelled' })
      return { ...order, status: 'cancelled' as const }
    })
  }

  /** Call it in a transaction that holds the lock of the order. */
  async markPaid(id: number) {
    await this.update(id, { status: 'paid' })
    const { user, total } = await this.findOrThrow({ where: { id }, with: { user: true } })
    // Not sent here: stored with the payment, then outbox, queue and mail server. A mail server that is
    // down delays the mail, and a transaction that is rolled back has never sent one.
    await this.mailer.send(
      {
        to: user.email,
        subject: `Your order ${id} is paid`,
        text: `Thank you. We received ${(total / 100).toFixed(2)} ${CURRENCY} for your order ${id}.`,
      },
      { outbox: this.outbox },
    )
  }
}
```

## examples/shop/orders/orders.test.ts

```ts
import { eq } from 'drizzle-orm'
import { Scheduler } from 'hinojs/schedule'
import { expect, test } from 'vitest'
import { orders, products } from '../schema.js'
import { once, testShop } from '../testing.js'
import { OrderService } from './orders.service.js'

test('the price is the one of the database, whatever the client sends', async () => {
  const { app, user, product } = await testShop()
  const { client } = await user()
  const tea = await product({ price: 500 })
  const item = { productId: tea.id, quantity: 2, price: 1 }
  const order = await client.orders.place({ body: { items: [item] } }, once())
  expect(order.total).toBe(1000)
  await app.close()
})

// PGlite has one connection, so its transactions run one after another. What this shows is that no
// decision is made outside of them; the condition in `take()` is what holds on a server with many.
test('ten orders at once for three pieces: three are sold', async () => {
  const { app, db, user, product } = await testShop()
  const { client } = await user()
  const { id } = await product({ stock: 3 })
  const body = { items: [{ productId: id, quantity: 1 }] }
  const answers = await Promise.allSettled(
    Array.from({ length: 10 }, () => client.orders.place({ body }, once())),
  )
  expect(answers.filter(({ status }) => status === 'fulfilled')).toHaveLength(3)
  const [left] = await db.select().from(products).where(eq(products.id, id))
  expect(left?.stock).toBe(0)
  expect(await app.get(OrderService).count()).toBe(3)
  await app.close()
})

test('an order that cannot be filled takes nothing', async () => {
  const { app, db, user, product } = await testShop()
  const { client } = await user()
  const [tea, pot] = [await product({ stock: 5 }), await product({ stock: 0 })]
  const items = [tea, pot].map(({ id }) => ({ productId: id, quantity: 1 }))
  await expect(client.orders.place({ body: { items } }, once())).rejects.toMatchObject({ status: 409 })
  const [left] = await db.select().from(products).where(eq(products.id, tea.id))
  expect(left?.stock).toBe(5)
  await app.close()
})

test('the same key is the same order', async () => {
  const { app, user, product } = await testShop()
  const { client } = await user()
  const body = { items: [{ productId: (await product()).id, quantity: 1 }] }
  const key = once()
  const first = await client.orders.place({ body }, key)
  expect(await client.orders.place({ body }, key)).toEqual(first)
  expect(await app.get(OrderService).count()).toBe(1)
  await app.close()
})

test('cancelling gives the products back once', async () => {
  const { app, db, user, product } = await testShop()
  const { client } = await user()
  const { id } = await product({ stock: 5 })
  const order = await client.orders.place({ body: { items: [{ productId: id, quantity: 2 }] } }, once())
  const params = { id: order.id }
  await Promise.all([client.orders.cancel({ params }), client.orders.cancel({ params })])
  const [left] = await db.select().from(products).where(eq(products.id, id))
  expect(left?.stock).toBe(5)
  await app.close()
})

test('the job cancels what nobody paid for, and leaves an order with a payment', async () => {
  const { app, db, user, product } = await testShop()
  const { client } = await user()
  const { id } = await product()
  const body = { items: [{ productId: id, quantity: 1 }] }
  const placed = [1, 2, 3].map(() => client.orders.place({ body }, once()))
  const [left, paying, fresh] = await Promise.all(placed)
  await client.payments.pay({ params: { id: paying!.id } }, once())
  const old = new Date(Date.now() - 2 * 3_600_000)
  for (const order of [left!, paying!]) {
    await db.update(orders).set({ createdAt: old }).where(eq(orders.id, order.id))
  }
  await app.get(Scheduler).run('AbandonedOrders.cancel')
  const status = async (order: { id: number }) =>
    (await client.orders.show({ params: { id: order.id } })).status
  expect([await status(left!), await status(paying!), await status(fresh!)]).toEqual([
    'cancelled',
    'pending',
    'pending',
  ])
  await app.close()
})
```

## examples/shop/payments/fake-provider.ts

```ts
import { createHmac, randomUUID } from 'node:crypto'
import { Injectable, inject, Logger } from 'hinojs'
import { Env } from '../config.js'
import { PaymentProvider, type PaymentRequest } from './provider.js'

/** Signs a webhook as the provider does, by Standard Webhooks. The tests use it too. */
export function signedWebhook(secret: string, event: object, id = `msg_${randomUUID()}`) {
  const body = JSON.stringify(event)
  const timestamp = String(Math.floor(Date.now() / 1000))
  const signature = createHmac('sha256', Buffer.from(secret.replace(/^whsec_/, ''), 'base64'))
    .update(`${id}.${timestamp}.${body}`)
    .digest('base64')
  return {
    method: 'POST',
    body,
    headers: {
      'content-type': 'application/json',
      'webhook-id': id,
      'webhook-timestamp': timestamp,
      'webhook-signature': `v1,${signature}`,
    },
  }
}

/** For development: every customer pays, one second later. adapters.ts refuses it in production. */
@Injectable()
export class FakePayments extends PaymentProvider {
  private env = inject(Env)
  private log = inject(Logger)

  async start({ id, amount, currency }: PaymentRequest) {
    const event = { type: 'payment.succeeded', data: { paymentId: id, amount, currency } }
    setTimeout(() => {
      fetch(
        `http://127.0.0.1:${this.env.PORT}/webhooks/payments`,
        signedWebhook(this.env.PAYMENT_WEBHOOK_SECRET, event),
      ).catch((error: unknown) => this.log.warn('The fake payment did not arrive', { error }))
    }, 1000).unref()
    return { url: `https://payments.example/pay/${id}` }
  }

  /** One that is still open after an hour was started by a process that is gone. */
  async end() {
    return 'failed' as const
  }
}
```

## examples/shop/payments/payments.controller.ts

```ts
import { Controller, HttpCode, type Input, inject, Post, Public, UseGuards } from 'hinojs'
import { Idempotent, releaseIdempotencyKey } from 'hinojs/idempotency'
import { RateLimit } from 'hinojs/rate-limit'
import { webhookSignature } from 'hinojs/webhooks'
import type { Context } from 'hono'
import { z } from 'zod'
import { Permission } from '../access.js'
import { Env } from '../config.js'
import { OrderAccess } from '../orders/order-access.js'
import { byId } from '../validation.js'
import { PaymentService } from './payments.service.js'

const pay = {
  ...byId,
  response: z.object({ id: z.uuid(), amount: z.number(), url: z.url().describe('Where the customer pays') }),
}
const news = z.object({
  type: z.enum(['payment.succeeded', 'payment.failed']),
  data: z.object({ paymentId: z.uuid(), amount: z.number().int(), currency: z.string() }),
})
// Providers send many more types, and send again what is not answered with a 2xx.
const isNews = (type: string) => news.shape.type.safeParse(type).success
const other = z.object({ type: z.string().refine((type) => !isNews(type), 'Has to have its `data`') })
const event = { body: z.union([news, other]) }

@Controller()
export class PaymentController {
  private payments = inject(PaymentService)
  private access = inject(OrderAccess)

  @Permission('order', 'pay')
  @Post('orders/:id/payments', pay)
  @Idempotent()
  async pay({ params }: Input<typeof pay>, c: Context) {
    try {
      await this.access.find(c, params.id, 'pay')
      return await this.payments.start(params.id)
    } catch (error) {
      // An error is not kept, since start() may run again at any point: see there. In a handler that
      // is not made so, a key that is given back is a payment made twice.
      releaseIdempotencyKey(c)
      throw error
    }
  }

  // @Public() takes off the guards that ask for a user. The signature stays.
  @Public()
  @Post('webhooks/payments', event)
  // A limit of its own: guests behind the same address must not use up the one of the provider.
  @RateLimit({ name: 'payment-events', limit: 3_000, window: 60_000, key: 'address' })
  @UseGuards(webhookSignature({ secret: () => inject(Env).PAYMENT_WEBHOOK_SECRET }))
  @HttpCode(204)
  async settled({ body }: Input<typeof event>) {
    if ('data' in body) await this.payments.settle(body)
  }
}
```

## examples/shop/payments/payments.service.ts

```ts
import { ConflictException, Injectable, inject, Logger } from 'hinojs'
import { Repository } from '../database.js'
import { OrderService } from '../orders/orders.service.js'
import { CURRENCY } from '../validation.js'
import { PaymentProvider } from './provider.js'

export interface PaymentEvent {
  type: 'payment.succeeded' | 'payment.failed'
  data: { paymentId: string; amount: number; currency: string }
}

@Injectable()
export class PaymentService extends Repository('payments') {
  private orders = inject(OrderService)
  private provider = inject(PaymentProvider)
  private log = inject(Logger)

  /**
   * Safe to call again at any point: the order has one open payment, and its id is the provider's
   * idempotency key. The customer who calls again puts right what a crash between the two steps, or a
   * provider that is down, has left. For the customer who does not, there is `endOld()`.
   */
  async start(orderId: number) {
    const payment = await this.transaction(async () => {
      const order = await this.orders.getById(orderId, { lock: 'update' })
      if (order.status !== 'pending') throw new ConflictException(`The order is ${order.status}`)
      const open = await this.findFirst({ where: { orderId, status: 'open' } })
      return open ?? (await this.insert({ orderId, amount: order.total }))
    })
    // After the transaction: a call over the network must not hold the lock.
    const { url } = await this.provider.start({ id: payment.id, amount: payment.amount, currency: CURRENCY })
    return { id: payment.id, amount: payment.amount, url }
  }

  /**
   * Payments that are still open after a while: the customer left, no webhook came, or start() never
   * reached the provider. Only the provider knows which, so it is asked. An open payment keeps its order
   * from being cancelled, and so its products from being sold.
   */
  async endOld(before: Date) {
    const old = await this.findMany({
      where: { status: 'open', createdAt: { lt: before } },
      orderBy: { createdAt: 'asc' },
      limit: 100, // the rest at the next run
    })
    for (const { id, amount } of old) {
      try {
        const outcome = await this.provider.end({ id, amount, currency: CURRENCY })
        const data = { paymentId: id, amount, currency: CURRENCY }
        await this.settle({ type: `payment.${outcome}`, data })
      } catch (error) {
        // Not marked as failed: after a timeout the provider may have the money.
        this.log.warn('An old payment could not be ended', { paymentId: id, error })
      }
    }
  }

  /** The provider sends an event again when it got no answer, and late, and out of order. */
  settle({ type, data }: PaymentEvent) {
    return this.transaction(async () => {
      const { orderId } = await this.getById(data.paymentId)
      const order = await this.orders.getById(orderId, { lock: 'update' })
      // Read again, now that nobody else can change it.
      const payment = await this.getById(data.paymentId)
      if (payment.status === 'succeeded') return
      if (type === 'payment.failed') {
        await this.update(payment.id, { status: 'failed' })
        return
      }
      if (data.amount !== payment.amount || data.currency !== CURRENCY) {
        this.log.error('A payment of another amount than asked for', { paymentId: payment.id, orderId })
        throw new ConflictException('Not the amount of this payment')
      }
      await this.update(payment.id, { status: 'succeeded' })
      if (order.status === 'pending') await this.orders.markPaid(orderId)
      // For example a payment that was reported as failed before, and the order cancelled since.
      else
        this.log.error('Money for an order that waits for none: refund it', {
          paymentId: payment.id,
          orderId,
        })
    })
  }
}
```

## examples/shop/payments/payments.test.ts

```ts
import { Outbox } from 'hinojs/outbox'
import { Scheduler } from 'hinojs/schedule'
import { expect, test } from 'vitest'
import { ProductService } from '../products/products.service.js'
import { orders, payments } from '../schema.js'
import { once, testShop } from '../testing.js'
import { signedWebhook } from './fake-provider.js'

/** A shop with one order that waits for its payment. */
async function withOrder() {
  const shop = await testShop()
  const ada = await shop.user()
  const { id: productId } = await shop.product({ price: 500 })
  const order = await ada.client.orders.place({ body: { items: [{ productId, quantity: 1 }] } }, once())
  const params = { id: order.id }
  return {
    ...shop,
    client: ada.client,
    params,
    pay: (options = once()) => ada.client.payments.pay({ params }, options),
    status: async () => (await ada.client.orders.show({ params })).status,
  }
}

test('five requests at once, each with a key of its own, are one payment', async () => {
  const shop = await withOrder()
  const paid = await Promise.all(Array.from({ length: 5 }, () => shop.pay()))
  expect(new Set(paid.map(({ id }) => id)).size).toBe(1)
  // The provider was asked with one id, which is its idempotency key.
  expect(new Set(shop.payments.started.map(({ id }) => id)).size).toBe(1)
  await shop.app.close()
})

test('when the provider does not answer, the same key may try again', async () => {
  const shop = await withOrder()
  const key = once()
  shop.payments.fail = true
  await expect(shop.pay(key)).rejects.toMatchObject({ status: 500 })
  shop.payments.fail = false
  expect((await shop.pay(key)).amount).toBe(500)
  await shop.app.close()
})

test('an event that comes twice, also at once, is one mail', async () => {
  const shop = await withOrder()
  const payment = await shop.pay()
  const answers = await Promise.all([1, 2, 3].map(() => shop.webhook('payment.succeeded', payment)))
  expect(answers.map(({ status }) => status)).toEqual([204, 204, 204])
  await shop.app.get(Outbox).flush()
  await shop.queue.idle()
  expect(shop.sent).toHaveLength(1)
  expect(shop.errors).toEqual([]) // and not "refund it"
  await expect(shop.pay()).rejects.toMatchObject({ status: 409 })
  await shop.app.close()
})

test('a payment that failed may be made again, and late news of it changes nothing that is paid', async () => {
  const shop = await withOrder()
  const first = await shop.pay()
  // While it is under way, the order cannot be cancelled under the customer's hands.
  await expect(shop.client.orders.cancel({ params: shop.params })).rejects.toMatchObject({ status: 409 })
  await shop.webhook('payment.failed', first)
  expect(await shop.status()).toBe('pending')

  const second = await shop.pay()
  expect(second.id).not.toBe(first.id)
  await shop.webhook('payment.succeeded', second)
  await shop.webhook('payment.failed', second)
  expect(await shop.status()).toBe('paid')
  await shop.app.close()
})

test('money that comes after all for a cancelled order is an error to look at', async () => {
  const shop = await withOrder()
  const payment = await shop.pay()
  await shop.webhook('payment.failed', payment)
  await shop.client.orders.cancel({ params: shop.params })
  expect((await shop.webhook('payment.succeeded', payment)).status).toBe(204)
  expect(await shop.status()).toBe('cancelled')
  expect(shop.errors).toEqual([expect.stringContaining('refund it')])
  await shop.app.close()
})

test('a webhook with another signature or another amount pays nothing', async () => {
  const shop = await withOrder()
  const payment = await shop.pay()
  const event = { type: 'payment.succeeded', data: { paymentId: payment.id, amount: 500, currency: 'EUR' } }
  const forged = signedWebhook('whsec_Zm9yZ2VkLWZvcmdlZC1mb3JnZWQtZm9yZ2Vk', event)
  expect((await shop.app.request('/webhooks/payments', forged)).status).toBe(401)
  expect((await shop.webhook('payment.succeeded', { ...payment, amount: 1 })).status).toBe(409)
  expect(await shop.status()).toBe('pending')
  await shop.app.close()
})

test('a customer who leaves gives the products back, also when the provider was down', async () => {
  const shop = await withOrder()
  const products = shop.app.get(ProductService)
  const { productId } = (await shop.client.orders.show({ params: shop.params })).items[0]!
  const job = async () => {
    const old = new Date(Date.now() - 2 * 3_600_000)
    await shop.db.update(orders).set({ createdAt: old })
    await shop.db.update(payments).set({ createdAt: old })
    await shop.app.get(Scheduler).run('AbandonedOrders.cancel')
  }
  shop.payments.fail = true
  await expect(shop.pay()).rejects.toMatchObject({ status: 500 })
  await expect(shop.client.orders.cancel({ params: shop.params })).rejects.toMatchObject({ status: 409 })

  // Still down: it may have the money, so nothing is decided.
  await job()
  expect(await shop.status()).toBe('pending')
  expect((await products.getById(productId)).stock).toBe(9)

  shop.payments.fail = false
  await job()
  expect(await shop.status()).toBe('cancelled')
  expect((await products.getById(productId)).stock).toBe(10)
  await shop.app.close()
})

test('an old payment that has the money pays the order, though no webhook ever came', async () => {
  const shop = await withOrder()
  const { id } = await shop.pay()
  shop.payments.paid.add(id)
  const old = new Date(Date.now() - 2 * 3_600_000)
  await shop.db.update(orders).set({ createdAt: old })
  await shop.db.update(payments).set({ createdAt: old })
  await shop.app.get(Scheduler).run('AbandonedOrders.cancel')
  expect(await shop.status()).toBe('paid')
  await shop.app.close()
})

test('an event that the shop has no use for is taken, and one without its data is not', async () => {
  const shop = await withOrder()
  const send = (event: object) =>
    shop.app.request('/webhooks/payments', signedWebhook(shop.env.PAYMENT_WEBHOOK_SECRET, event))
  expect((await send({ type: 'customer.created', data: { name: 'Ada' } })).status).toBe(204)
  expect((await send({ type: 'payment.succeeded', data: { paymentId: 'x' } })).status).toBe(400)
  await shop.app.close()
})

test('guests who use up their limit do not stop the news of the payments', async () => {
  const shop = await withOrder()
  const payment = await shop.pay()
  let status = 200
  for (let n = 0; n < 400 && status !== 429; n++) status = (await shop.app.request('/products')).status
  expect(status).toBe(429)
  expect((await shop.webhook('payment.succeeded', payment)).status).toBe(204)
  await shop.app.close()
})
```

## examples/shop/payments/provider.ts

```ts
export interface PaymentRequest {
  /** Our own id. Give it to the provider as its idempotency key. */
  id: string
  amount: number
  currency: string
}

/** The company that takes the money. Write a class for yours, with its SDK, and name it in adapters.ts. */
export abstract class PaymentProvider {
  /** Returns the address of the page where the customer pays. The same `id` twice is one payment. */
  abstract start(payment: PaymentRequest): Promise<{ url: string }>
  /**
   * Ends a payment that nobody finished, and says what became of it. After `failed` it can never be
   * paid, also when `start()` never reached the provider. When that is not sure, throw: it is asked again.
   */
  abstract end(payment: PaymentRequest): Promise<'succeeded' | 'failed'>
}
```

## examples/shop/products/photos.controller.ts

```ts
import { randomUUID } from 'node:crypto'
import {
  BadRequestException,
  BodyLimit,
  Controller,
  Get,
  HttpCode,
  type Input,
  inject,
  NotFoundException,
  Public,
  Put,
} from 'hinojs'
import { Storage } from 'hinojs/storage'
import type { Context } from 'hono'
import { z } from 'zod'
import { Permission } from '../access.js'
import { byId } from '../validation.js'
import { ProductService } from './products.service.js'

const MiB = 1024 * 1024
const upload = { ...byId, body: z.object({ photo: z.file().max(2 * MiB, 'At most 2 MB') }) }

/** The type by the first bytes. What the client says it is may be anything, a page with a script too. */
export function pictureType(bytes: Uint8Array): string | undefined {
  const start = Buffer.from(bytes.subarray(0, 12)).toString('latin1')
  if (start.startsWith('\x89PNG\r\n\x1a\n')) return 'image/png'
  if (start.startsWith('\xff\xd8\xff')) return 'image/jpeg'
  if (start.startsWith('RIFF') && start.endsWith('WEBP')) return 'image/webp'
}

@Controller('products')
export class PhotoController {
  private products = inject(ProductService)
  private files = inject(Storage)

  @Permission('product', 'manage')
  @Put(':id/photo', upload)
  @BodyLimit(2 * MiB + 100_000) // the photo, and a little for the form around it
  @HttpCode(204)
  async store({ params, body }: Input<typeof upload>) {
    const bytes = new Uint8Array(await body.photo.arrayBuffer())
    const contentType = pictureType(bytes)
    if (!contentType) throw new BadRequestException('Not a PNG, JPEG or WebP picture')

    const { photo: old } = await this.products.getById(params.id)
    // A new key each time, so nobody sees half of a photo or the row of one with the file of another.
    const key = `products/${params.id}/${randomUUID()}`
    await this.files.put(key, bytes, { contentType })
    await this.products.change(params.id, { photo: key })
    if (old) await this.files.delete(old)
  }

  @Public()
  @Get(':id/photo', byId)
  async show({ params }: Input<typeof byId>, c: Context) {
    const { photo } = await this.products.show(params.id)
    const file = photo && (await this.files.get(photo))
    if (!file) throw new NotFoundException('No such photo')
    return c.body(file.stream, 200, {
      'content-type': file.contentType,
      'content-length': String(file.size),
      'cache-control': 'public, max-age=300',
      // An <img> shows it all the same. Opened by itself it is saved, and not run as a page of this site.
      'content-disposition': 'attachment',
      'x-content-type-options': 'nosniff',
    })
  }
}
```

## examples/shop/products/products.controller.ts

```ts
import { Controller, Get, type Input, inject, Patch, Post, Public } from 'hinojs'
import { pageOf, pageQuery } from 'hinojs/drizzle/zod'
import { z } from 'zod'
import { Permission } from '../access.js'
import { byId, price, text } from '../validation.js'
import { ProductService } from './products.service.js'

const Product = z.object({
  id: z.number(),
  sku: z.string(),
  name: z.string(),
  description: z.string(),
  price: z.number().describe('In cents'),
  available: z.boolean(),
  photo: z.string().nullable().describe('The path of its photo'),
})
type Row = { stock: number; photo: string | null } & Omit<z.infer<typeof Product>, 'available' | 'photo'>

/** What the public sees: not how many are left, and not the key of the file. */
const shown = ({ stock, photo, ...product }: Row): z.infer<typeof Product> => ({
  ...product,
  available: stock > 0,
  photo: photo && `/products/${product.id}/photo`,
})

const fields = { name: text(200).min(1), description: text(5000), price }
const list = { query: pageQuery({ default: 20, max: 100 }), response: pageOf(Product) }
const show = { ...byId, response: Product }
const add = {
  body: z.object({
    ...fields,
    description: fields.description.default(''),
    sku: z.string().regex(/^[A-Z0-9-]{1,40}$/),
    stock: z.number().int().min(0).max(1_000_000).default(0),
  }),
  response: Product,
}
const change = {
  ...byId,
  body: z
    .object(fields)
    .partial()
    .refine((body) => Object.keys(body).length > 0, 'Nothing to change'),
  response: Product,
}
const restock = {
  ...byId,
  body: z.object({ quantity: z.number().int().min(1).max(100_000) }),
  response: z.object({ stock: z.number() }),
}

@Controller('products')
export class ProductController {
  private products = inject(ProductService)

  @Public()
  @Get('', list)
  async list({ query }: Input<typeof list>) {
    const page = await this.products.list(query)
    return { ...page, items: page.items.map(shown) }
  }

  @Public()
  @Get(':id', show)
  async show({ params }: Input<typeof show>) {
    return shown(await this.products.show(params.id))
  }

  @Permission('product', 'manage')
  @Post('', add)
  async add({ body }: Input<typeof add>) {
    return shown(await this.products.add(body))
  }

  @Permission('product', 'manage')
  @Patch(':id', change)
  async change({ params, body }: Input<typeof change>) {
    return shown(await this.products.change(params.id, body))
  }

  @Permission('product', 'manage')
  @Post(':id/restock', restock)
  restock({ params, body }: Input<typeof restock>) {
    return this.products.restock(params.id, body.quantity)
  }
}
```

## examples/shop/products/products.service.ts

```ts
import { and, eq, gte, sql } from 'drizzle-orm'
import { ConflictException, Injectable, inject, NotFoundException } from 'hinojs'
import { Cache } from 'hinojs/cache'
import { Repository } from '../database.js'

type Changes = { name?: string; description?: string; price?: number; photo?: string }

@Injectable()
export class ProductService extends Repository('products') {
  private cache = inject(Cache)

  /** Only the first page is kept: nearly everybody asks for it, and nobody can fill the cache with cursors. */
  list(page: { limit: number; cursor?: string | undefined }) {
    if (page.cursor !== undefined) return this.paginate(page)
    return this.cache.getOrSet(`products:first:${page.limit}`, () => this.paginate(page), {
      ttl: 60_000,
      tags: ['products'],
    })
  }

  // `getById` throws for a product that is not there, and then nothing is kept.
  show(id: number) {
    return this.cache.getOrSet(`products:${id}`, () => this.getById(id), { ttl: 60_000, tags: ['products'] })
  }

  async add(product: { sku: string; name: string; description: string; price: number; stock: number }) {
    return this.changed(await this.insert(product))
  }

  async change(id: number, changes: Changes) {
    return this.changed(await this.update(id, changes))
  }

  /** What came in, not the new number: an order may take some between the reading and the writing. */
  async restock(id: number, quantity: number) {
    return this.changed(await this.update(id, { stock: sql`${this.table.stock} + ${quantity}` }))
  }

  /**
   * Takes pieces out of the stock, for an order: call it in its transaction. The condition is in the
   * statement that writes, so two orders at once cannot both take the last piece.
   */
  async take(id: number, quantity: number) {
    const [product] = await this.db
      .update(this.table)
      .set({ stock: sql`${this.table.stock} - ${quantity}` })
      .where(and(eq(this.table.id, id), gte(this.table.stock, quantity)))
      .returning()
    if (!product) throw new ConflictException(`Product ${id} is not available in this quantity`)
    this.forget()
    return product
  }

  private changed<T>(product: T | undefined): T {
    if (product === undefined) throw new NotFoundException('No such product')
    this.forget()
    return product
  }

  /** After the commit: before it, another request would read the old row and keep that. */
  private forget() {
    this.afterCommit(() => this.cache.deleteTags('products'))
  }
}
```

## examples/shop/products/products.test.ts

```ts
import { expect, test } from 'vitest'
import { clientOf, once, testShop } from '../testing.js'

test('an admin adds and changes a product, and the cached pages follow', async () => {
  const { app, user } = await testShop()
  const admin = await user('admin')
  const guest = clientOf(app)
  expect((await guest.products.list({ query: {} })).items).toEqual([]) // kept in the cache from here

  const { id } = await admin.client.products.add({ body: { sku: 'TEA', name: 'Tea', price: 500, stock: 1 } })
  expect((await guest.products.list({ query: {} })).items).toMatchObject([
    { id, price: 500, available: true },
  ])
  await admin.client.products.change({ params: { id }, body: { price: 600 } })
  expect((await guest.products.show({ params: { id } })).price).toBe(600)

  await admin.client.orders.place({ body: { items: [{ productId: id, quantity: 1 }] } }, once())
  expect((await guest.products.show({ params: { id } })).available).toBe(false)
  await admin.client.products.restock({ params: { id }, body: { quantity: 4 } })
  expect((await guest.products.show({ params: { id } })).available).toBe(true)
  await app.close()
})

test('what the database could not take is a 400', async () => {
  const { app, user } = await testShop()
  const { client } = await user('admin')
  const body = { sku: 'TEA', name: 'Tea', price: 500 }
  for (const wrong of [{ price: 0 }, { price: 1.5 }, { price: 2 ** 40 }, { name: ' ' }, { name: 'a\0b' }]) {
    await expect(client.products.add({ body: { ...body, ...wrong } })).rejects.toMatchObject({ status: 400 })
  }
  await expect(client.products.change({ params: { id: 1 }, body: {} })).rejects.toMatchObject({ status: 400 })
  await expect(client.products.show({ params: { id: 2 ** 40 } })).rejects.toMatchObject({ status: 400 })
  await app.close()
})

test('a photo is a picture by its content, and is replaced as a whole', async () => {
  const { app, user, product } = await testShop()
  const { headers } = await user('admin')
  const { id } = await product()
  const put = (content: Uint8Array<ArrayBuffer>) => {
    const body = new FormData()
    body.set('photo', new File([content], 'tea.png', { type: 'image/png' }))
    return app.request(`/products/${id}/photo`, { method: 'PUT', headers, body })
  }
  expect((await put(new TextEncoder().encode('<script>alert(1)</script>'))).status).toBe(400)
  expect((await app.request(`/products/${id}/photo`)).status).toBe(404)

  const png = new Uint8Array([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a, 1, 2, 3, 4])
  expect((await put(png)).status).toBe(204)
  const response = await app.request(`/products/${id}/photo`)
  expect(response.headers.get('content-type')).toBe('image/png')
  expect(new Uint8Array(await response.arrayBuffer())).toEqual(png)
  await app.close()
})
```

## examples/shop/schema.ts

```ts
// The tables, and nothing else from the application. Drizzle Kit loads this file by itself to
// write migrations, so it imports no service. All of them are in one file, because
// `defineRelations()` needs them together.
import { defineRelations, sql } from 'drizzle-orm'
import { check, index, integer, pgTable, text, timestamp, uniqueIndex, uuid } from 'drizzle-orm/pg-core'
import { outboxTable } from 'hinojs/outbox'

export const users = pgTable('users', {
  id: uuid().primaryKey().defaultRandom(),
  email: text().notNull().unique('users_email_unique'),
  passwordHash: text('password_hash').notNull(),
  role: text({ enum: ['customer', 'admin'] })
    .notNull()
    .default('customer'),
})

export const products = pgTable(
  'products',
  {
    id: integer().primaryKey().generatedAlwaysAsIdentity(),
    sku: text().notNull().unique('products_sku_unique'),
    name: text().notNull(),
    description: text().notNull().default(''),
    price: integer().notNull(), // in cents: a float cannot hold 0.10
    stock: integer().notNull().default(0),
    photo: text(), // the key in the storage
  },
  // The last word on "sold more than there was", whatever a future query forgets.
  (t) => [
    check('products_stock_not_negative', sql`${t.stock} >= 0`),
    check('products_price', sql`${t.price} > 0`),
  ],
)

export const orders = pgTable(
  'orders',
  {
    id: integer().primaryKey().generatedAlwaysAsIdentity(),
    userId: uuid('user_id')
      .notNull()
      .references(() => users.id),
    status: text({ enum: ['pending', 'paid', 'cancelled'] })
      .notNull()
      .default('pending'),
    total: integer().notNull(),
    createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  },
  (t) => [index('orders_user').on(t.userId, t.id)],
)

// The name and the price as they were when it was sold: the product may change tomorrow.
export const orderItems = pgTable(
  'order_items',
  {
    id: integer().primaryKey().generatedAlwaysAsIdentity(),
    orderId: integer('order_id')
      .notNull()
      .references(() => orders.id),
    productId: integer('product_id')
      .notNull()
      .references(() => products.id),
    name: text().notNull(),
    price: integer().notNull(),
    quantity: integer().notNull(),
  },
  (t) => [index('order_items_order').on(t.orderId)],
)

export const payments = pgTable(
  'payments',
  {
    id: uuid().primaryKey().defaultRandom(),
    orderId: integer('order_id')
      .notNull()
      .references(() => orders.id),
    amount: integer().notNull(),
    status: text({ enum: ['open', 'succeeded', 'failed'] })
      .notNull()
      .default('open'),
    createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  },
  // One payment at a time for an order, also if somebody forgets the lock in PaymentService.
  (t) => [uniqueIndex('payments_one_open').on(t.orderId).where(sql`${t.status} = 'open'`)],
)

// Messages that are stored with the data and not sent yet: see docs/outbox.md.
export const outboxMessages = outboxTable()

export const relations = defineRelations(
  { users, products, orders, orderItems, payments, outboxMessages },
  (r) => ({
    orders: {
      user: r.one.users({ from: r.orders.userId, to: r.users.id, optional: false }),
      items: r.many.orderItems({ from: r.orders.id, to: r.orderItems.orderId }),
      payments: r.many.payments({ from: r.orders.id, to: r.payments.orderId }),
    },
  }),
)
```

## examples/shop/seed.ts

```ts
import type { ProductService } from './products/products.service.js'

const samples = [
  { sku: 'TEA-GREEN', name: 'Green tea', description: '100 g of leaves', price: 850, stock: 40 },
  { sku: 'TEA-BLACK', name: 'Black tea', description: '100 g of leaves', price: 790, stock: 25 },
  { sku: 'POT-CLAY', name: 'Clay pot', description: 'For three cups', price: 3400, stock: 3 },
]

/** Safe to run twice: the stock of a product that is there already stays as it is. */
export async function seedProducts(products: ProductService) {
  for (const { stock, ...product } of samples) {
    await products.upsert({ ...product, stock }, { target: 'sku', set: product })
  }
  return samples.length
}
```

## examples/shop/servers.test.ts

```ts
// What PostgreSQL in memory cannot show, because it has one connection: many requests at once, on
// two instances of the shop with their own pools, and one Redis.
// Needs servers: POSTGRES_URL=postgres://postgres:postgres@127.0.0.1:5432/postgres REDIS_URL=redis://127.0.0.1:6379
import { randomUUID } from 'node:crypto'
import { drizzle } from 'drizzle-orm/node-postgres'
import { migrate } from 'drizzle-orm/node-postgres/migrator'
import { type App, createApp, parseConfig } from 'hinojs'
import { memoryMail } from 'hinojs/mail'
import { bullmq } from 'hinojs/queue/bullmq'
import { memoryStorage } from 'hinojs/storage'
import { Redis } from 'ioredis'
import { Client } from 'pg'
import { afterAll, beforeAll, describe, expect, test, vi } from 'vitest'
import { AccountService } from './accounts/accounts.service.js'
import { options } from './app.js'
import { environment } from './config.js'
import { Database, migrations } from './database.js'
import { AbandonedOrders } from './orders/abandoned.js'
import { OrderService } from './orders/orders.service.js'
import { signedWebhook } from './payments/fake-provider.js'
import { PaymentService } from './payments/payments.service.js'
import { PaymentProvider } from './payments/provider.js'
import { ProductService } from './products/products.service.js'
import { clientOf, once, TestPayments } from './testing.js'

const { POSTGRES_URL, REDIS_URL } = process.env

describe.skipIf(!POSTGRES_URL || !REDIS_URL)(
  'two shops on one PostgreSQL and one Redis',
  { timeout: 120_000 },
  () => {
    const name = `shop_${randomUUID().replaceAll('-', '')}`
    const url = new URL(POSTGRES_URL ?? 'postgres://localhost')
    url.pathname = `/${name}`
    const env = parseConfig(environment, {
      source: () => ({ NODE_ENV: 'test', DATABASE_URL: url.href, REDIS_URL }),
    })
    const { sent, ...transport } = memoryMail()
    const payments = new TestPayments()
    const errors: string[] = []
    const shops: App[] = []
    let keys: Redis | undefined

    const administer = async (statement: string) => {
      const admin = new Client(POSTGRES_URL)
      await admin.connect()
      await admin.query(statement).finally(() => admin.end())
    }

    beforeAll(async () => {
      await administer(`create database ${name}`)
      const db = drizzle(url.href)
      await migrate(db, { migrationsFolder: migrations })
      await db.$client.end()
      keys = new Redis(REDIS_URL!)
      for (let n = 0; n < 2; n++) {
        shops.push(
          await createApp({
            ...options({
              env,
              // A prefix of this run, so that it meets no keys of another one.
              redis: new Redis(REDIS_URL!, { keyPrefix: `${name}:` }),
              queue: bullmq({ connection: { url: REDIS_URL! }, prefix: name }),
              transport,
              files: memoryStorage(),
              providers: [{ provide: PaymentProvider, useValue: payments }],
            }),
            accessLog: false,
            logger: {
              debug() {},
              info() {},
              warn() {},
              error: (message: string) => void errors.push(message),
            },
          }),
        )
      }
    }, 60_000)

    afterAll(async () => {
      for (const shop of shops) await shop.close()
      const left = (await keys?.keys(`${name}:*`)) ?? []
      if (left.length > 0) await keys?.del(...left)
      await keys?.quit()
      await administer(`drop database ${name} with (force)`)
    }, 60_000)

    /** A request goes to one shop and then the other, as a load balancer sends them. */
    let turn = 0
    const next = () => shops[turn++ % shops.length]!
    const stockOf = async (id: number) => (await shops[0]!.get(ProductService).getById(id)).stock
    const product = (stock: number) =>
      shops[0]!.get(ProductService).insert({ sku: randomUUID(), name: 'Tea', price: 500, stock })

    async function customer() {
      const accounts = shops[0]!.get(AccountService)
      const user = await accounts.register(`${randomUUID()}@example.com`, 'a long password', 'customer')
      const token = await accounts.tokenFor(user)
      return { ...user, client: () => clientOf(next(), token), authorization: `Bearer ${token}` }
    }
    const order = (userId: string, productId: number, quantity = 1) =>
      shops[0]!.get(OrderService).place(userId, [{ productId, quantity }])

    const post = (path: string, authorization: string, key: string, body?: unknown) =>
      next().request(path, {
        method: 'POST',
        headers: {
          authorization,
          'idempotency-key': key,
          ...(body !== undefined && { 'content-type': 'application/json' }),
        },
        ...(body !== undefined && { body: JSON.stringify(body) }),
      })
    const webhook = (type: string, { id, amount }: { id: string; amount: number }) =>
      next().request(
        '/webhooks/payments',
        signedWebhook(env.PAYMENT_WEBHOOK_SECRET, { type, data: { paymentId: id, amount, currency: 'EUR' } }),
      )
    /** The provider sends again what is not answered with a 2xx. */
    async function deliver(type: string, payment: { id: string; amount: number }) {
      for (let tries = 0; tries < 20; tries++) if ((await webhook(type, payment)).ok) return
      throw new Error('The shop does not take the event')
    }
    const count = (answers: Response[]) => {
      const by: Record<number, number> = {}
      for (const { status } of answers) by[status] = (by[status] ?? 0) + 1
      return by
    }
    const many = <T>(times: number, run: (n: number) => T | Promise<T>) =>
      Promise.all(Array.from({ length: times }, (_, n) => run(n)))
    const mailsTo = (email: string) => sent.filter(({ to }) => to.some(({ address }) => address === email))

    test('50 orders at once for 10 pieces: 10 are sold, and 40 are told so', async () => {
      const [ada, tea] = [await customer(), await product(10)]
      const answers = await many(50, () =>
        post('/orders', ada.authorization, randomUUID(), { items: [{ productId: tea.id, quantity: 1 }] }),
      )
      const { 201: sold = 0, 409: refused = 0, 503: busy = 0 } = count(answers)
      expect(sold + refused + busy).toBe(50)
      // On a slow machine one may wait for the lock longer than `lock_timeout`, and is not told "sold out".
      expect(sold).toBe(busy === 0 ? 10 : 10 - (await stockOf(tea.id)))
      expect(await stockOf(tea.id)).toBe(10 - sold)
      expect(await shops[0]!.get(OrderService).findMany({ where: { userId: ada.id } })).toHaveLength(sold)
    })

    test('orders with the same products in another sequence do not wait for each other', async () => {
      const [ada, a, b] = [await customer(), await product(100), await product(100)]
      const items = [a, b].map(({ id }) => ({ productId: id, quantity: 1 }))
      const answers = await many(30, (n) =>
        post('/orders', ada.authorization, randomUUID(), { items: n % 2 ? items : items.toReversed() }),
      )
      expect(count(answers)).toEqual({ 201: 30 })
      expect([await stockOf(a.id), await stockOf(b.id)]).toEqual([70, 70])
    })

    test('one payment sent 20 times at once is one payment, with one key and with 20', async () => {
      const [ada, tea] = [await customer(), await product(10)]
      for (const keyOf of [() => 'the-same', () => randomUUID()]) {
        const { id } = await order(ada.id, tea.id)
        const path = `/orders/${id}/payments`
        const answers = await many(20, () => post(path, ada.authorization, `${id}-${keyOf()}`))
        const good = answers.filter(({ ok }) => ok)
        expect(good.length).toBeGreaterThan(0)
        // With one key, a repeat that comes while the first still runs is told to come later. On a slow
        // machine the last of 20 may wait for the lock longer than `lock_timeout`: a 503, and nothing done.
        for (const { status } of answers) expect([201, 409, 503]).toContain(status)
        const ids = new Set(await Promise.all(good.map(async (r) => ((await r.json()) as { id: string }).id)))
        expect(ids.size).toBe(1)
        expect(await shops[0]!.get(PaymentService).findMany({ where: { orderId: id } })).toHaveLength(1)
      }
    })

    test('an event twice at once, and a late "failed": paid once, one mail', async () => {
      const [ada, tea] = [await customer(), await product(10)]
      const { id } = await order(ada.id, tea.id)
      const payment = await shops[0]!.get(PaymentService).start(id)
      const answers = await many(10, () => webhook('payment.succeeded', payment))
      for (const { status } of answers) expect([204, 503]).toContain(status)
      await deliver('payment.succeeded', payment)
      await deliver('payment.failed', payment)
      expect(await shops[0]!.get(OrderService).getById(id)).toMatchObject({ status: 'paid' })
      expect(await shops[0]!.get(PaymentService).getById(payment.id)).toMatchObject({ status: 'succeeded' })

      // The other way round: "failed" first, and the money after all.
      const second = await order(ada.id, tea.id)
      const again = await shops[0]!.get(PaymentService).start(second.id)
      await deliver('payment.failed', again)
      await deliver('payment.succeeded', again)
      expect(await shops[0]!.get(OrderService).getById(second.id)).toMatchObject({ status: 'paid' })

      await vi.waitFor(() => expect(mailsTo(ada.email)).toHaveLength(2), { timeout: 20_000 })
      expect(errors.filter((message) => !message.includes('busy'))).toEqual([])
    })

    test('cancel against pay: one of them wins, and the stock agrees', async () => {
      const [ada, tea] = [await customer(), await product(20)]
      const orders = await many(20, () => order(ada.id, tea.id))
      expect(await stockOf(tea.id)).toBe(0)
      const outcomes = await Promise.all(
        orders.map(async ({ id }) => {
          const [cancelled, paid] = await Promise.all([
            ada
              .client()
              .orders.cancel({ params: { id } })
              .then(
                () => true,
                () => false,
              ),
            ada
              .client()
              .orders.list()
              .then(() =>
                post(`/orders/${id}/payments`, ada.authorization, once().headers['idempotency-key']),
              )
              .then(({ ok }) => ok),
          ])
          return { cancelled, paid }
        }),
      )
      for (const { cancelled, paid } of outcomes) expect(cancelled && paid).toBe(false)
      expect(outcomes.some(({ cancelled, paid }) => cancelled || paid)).toBe(true)
      expect(await stockOf(tea.id)).toBe(outcomes.filter(({ cancelled }) => cancelled).length)
    })

    test('a product that was read just before a change is not kept after it, on both shops', async () => {
      for (const changer of shops) {
        const tea = await product(5)
        const reader = shops[0]!.get(ProductService)
        const { stock } = await reader.getById(tea.id)
        let read!: () => void
        let go!: () => void
        const hasRead = new Promise<void>((resolve) => (read = resolve))
        const mayStore = new Promise<void>((resolve) => (go = resolve))
        const original = reader.getById.bind(reader)
        const paused = vi.spyOn(reader, 'getById').mockImplementationOnce(async (...args) => {
          const row = await original(...args)
          read()
          await mayStore
          return row
        })
        const early = reader.show(tea.id)
        await hasRead
        await changer.get(ProductService).restock(tea.id, 1)
        go()
        expect((await early).stock).toBe(stock) // It asked before the change.
        paused.mockRestore()
        for (const shop of shops) {
          expect((await shop.get(ProductService).show(tea.id)).stock).toBe(stock + 1)
        }
      }
    })

    test('each mail once, and the job for abandoned orders gives the stock back once', async () => {
      const [ada, tea] = [await customer(), await product(30)]
      const paid = await many(20, () => order(ada.id, tea.id))
      await Promise.all(
        paid.map(async ({ id }) => deliver('payment.succeeded', await next().get(PaymentService).start(id))),
      )
      await vi.waitFor(() => expect(mailsTo(ada.email)).toHaveLength(20), { timeout: 30_000 })

      const old = await many(10, () => order(ada.id, tea.id))
      expect(await stockOf(tea.id)).toBe(0)
      const { $client } = shops[0]!.get(Database).db as unknown as { $client: Client }
      await $client.query(`update orders set created_at = now() - interval '2 hours' where id = any($1)`, [
        old.map(({ id }) => id),
      ])
      await Promise.all(shops.map((shop) => shop.get(AbandonedOrders).cancel()))
      expect(await stockOf(tea.id)).toBe(10)

      // Time for a second mail, if there were one.
      await new Promise((resolve) => setTimeout(resolve, 3_000))
      expect(new Set(mailsTo(ada.email).map(({ subject }) => subject)).size).toBe(20)
      expect(mailsTo(ada.email)).toHaveLength(20)
      expect(errors.filter((message) => !message.includes('busy'))).toEqual([])
    })
  },
)
```

## examples/shop/tasks.ts

```ts
// npx tsx tasks.ts seed
import { runCommands } from 'hinojs/tasks'
import { fromEnvironment } from './adapters.js'
import { options } from './app.js'
import { commands } from './commands.js'

// Without it the task would fill a database in its own memory, and end with it.
if (!process.env.DATABASE_URL) throw new Error('Set DATABASE_URL: a task works on the database of the shop.')
await runCommands(options(await fromEnvironment()), commands)
```

## examples/shop/testing.ts

```ts
// The shop for a test: PostgreSQL in memory, no server and no network. Real tokens, so the tests go
// the way of a client. Each call is a new shop with an empty database.
import { randomUUID } from 'node:crypto'
import { type App, parseConfig } from 'hinojs'
import { memoryDatabase } from 'hinojs/drizzle'
import { factory } from 'hinojs/drizzle/factory'
import { memoryMail } from 'hinojs/mail'
import { memoryQueue } from 'hinojs/queue'
import { memoryStorage } from 'hinojs/storage'
import { createTestApp } from 'hinojs/testing'
import { AccountService } from './accounts/accounts.service.js'
import { options } from './app.js'
import { clientFor } from './client.js'
import { environment } from './config.js'
import { Database, migrations } from './database.js'
import { signedWebhook } from './payments/fake-provider.js'
import { PaymentProvider, type PaymentRequest } from './payments/provider.js'
import { products, users } from './schema.js'

const env = parseConfig(environment, { source: () => ({ NODE_ENV: 'test' }) })
const userFactory = factory(users, (n) => ({ email: `user${n}@example.com`, passwordHash: 'none' }))
const productFactory = factory(products, (n) => ({
  sku: `SKU-${n}`,
  name: `Tea ${n}`,
  price: 500,
  stock: 10,
}))

/** A provider that writes down what it was asked, and can be told to fail. */
export class TestPayments extends PaymentProvider {
  started: PaymentRequest[] = []
  /** The ids that were paid, though no webhook said so. */
  paid = new Set<string>()
  fail = false
  async start(payment: PaymentRequest) {
    if (this.fail) throw new Error('The provider does not answer')
    this.started.push(payment)
    return { url: `https://payments.example/pay/${payment.id}` }
  }
  async end({ id }: PaymentRequest) {
    if (this.fail) throw new Error('The provider does not answer')
    return this.paid.has(id) ? 'succeeded' : 'failed'
  }
}

export async function testShop() {
  const transport = memoryMail()
  const queue = memoryQueue()
  const payments = new TestPayments()
  const errors: string[] = []
  const app = await createTestApp({
    ...options({ env, queue, transport, files: memoryStorage(), providers: [] }),
    // What somebody has to look at is an error in the log, so a test can ask for it.
    logger: { debug() {}, info() {}, warn() {}, error: (message: string) => void errors.push(message) },
    overrides: [
      await memoryDatabase(Database, { migrations }),
      { provide: PaymentProvider, useValue: payments },
    ],
  })
  const { db } = app.get(Database)
  return {
    app,
    env,
    db,
    queue,
    payments,
    errors,
    sent: transport.sent,
    product: (values: Parameters<typeof productFactory.create>[1] = {}) => productFactory.create(db, values),
    /** A user with a client of their own. */
    async user(role: 'customer' | 'admin' = 'customer') {
      const user = await userFactory.create(db, { role })
      const token = await app.get(AccountService).tokenFor(user)
      return { ...user, headers: { authorization: `Bearer ${token}` }, client: clientOf(app, token) }
    },
    /** What the provider would send. */
    webhook: (type: string, { id, amount }: { id: string; amount: number }) =>
      app.request(
        '/webhooks/payments',
        signedWebhook(env.PAYMENT_WEBHOOK_SECRET, { type, data: { paymentId: id, amount, currency: 'EUR' } }),
      ),
  }
}

export const clientOf = (app: App, token?: string) =>
  clientFor(app, {
    baseUrl: 'http://shop.test',
    fetch: (url, init) => app.request(url, init),
    headers: token ? { authorization: `Bearer ${token}` } : {},
  })

/** A new key for one thing that a client wants done. */
export const once = () => ({ headers: { 'idempotency-key': randomUUID() } })
```

## examples/shop/validation.ts

```ts
// Schemas that several domains use.
import { z } from 'zod'

/** `:id` of a table. One that is too large for the column is a 400 too: see `databaseErrors()` in app.ts. */
export const byId = { params: z.object({ id: z.coerce.number().int().min(1) }) }

/** A text that people write. */
export const text = (max: number) => z.string().trim().max(max)

export const CURRENCY = 'EUR'
/** Whole cents. With at most 50 items of 20 pieces the total stays inside a PostgreSQL integer. */
export const price = z.number().int().min(1).max(1_000_000)
```
