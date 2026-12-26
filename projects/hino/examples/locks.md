# Example: locks

Locks: let one caller at a time do a slow piece of work over all instances, tell a held, lost or unavailable lock apart, and pay an order once by a rule of the data.

## examples/locks/app.ts

```ts
/**
 * Locks: let one caller at a time do a slow piece of work over all instances, tell a held,
 * lost or unavailable lock apart, and pay an order once by a rule of the data.
 *
 * Guide: docs/locks.md
 *
 * Not like Nest: no `redlock` module and no `acquire()` with a `release()` in a `finally`.
 * `locks.run(name, work)` takes the lock, extends it while the work runs, and gives it back.
 */

import {
  type AppOptions,
  ConflictException,
  Controller,
  createApp,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
} from 'hinojs'
import { auth, callerKey, SignedIn } from 'hinojs/auth'
import { LockHeldError, LockLostError, type LockStore, Locks, LockUnavailableError, locks } from 'hinojs/lock'
import type { Context } from 'hono'
import { z } from 'zod'

@Injectable()
export class ReportService {
  private locks = inject(Locks)
  builds = 0

  /** Without `wait`: when another builds it, the caller gets a 409 at once. */
  build(month: string) {
    return this.locks.run(`report:${month}`, async ({ signal }) => {
      for (let page = 1; page <= 3; page++) {
        // The lock was lost, so another may be at it already: stop.
        signal.throwIfAborted()
        await this.buildPage(month, page)
      }
      this.builds++
      return { month, pages: 3 }
    })
  }

  /**
   * For a timer that every instance has: what another does is not an error. The errors of a
   * lock say whether the work ran, which is what decides whether to try again.
   */
  async nightly(month: string): Promise<'built' | 'skipped' | 'check'> {
    try {
      await this.build(month)
      return 'built'
    } catch (error) {
      // Another has the lock, or the store did not answer: the work did not run.
      if (error instanceof LockHeldError || error instanceof LockUnavailableError) return 'skipped'
      // Lost while it ran: it ran, perhaps beside another, so somebody should look.
      if (error instanceof LockLostError) return 'check'
      throw error
    }
  }

  protected async buildPage(_month: string, _page: number) {
    await new Promise((resolve) => setTimeout(resolve, 20))
  }
}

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

/** Stands for a table: `UPDATE orders SET paid = true WHERE id = $1 AND NOT paid`. */
@Injectable()
export class Orders {
  private paid = new Set<string>()
  private owners = new Map([['7', 'ada']])

  ownedBy = (id: string, user: string) => this.owners.get(id) === user

  /** Whether this call is the one that paid it. */
  markPaid(id: string): boolean {
    if (this.paid.has(id)) return false
    this.paid.add(id)
    return true
  }
}

@Injectable()
export class PaymentService {
  private locks = inject(Locks)
  private orders = inject(Orders)

  /**
   * Waits for its turn, as long as the client waits: `signal` ends the wait and not the payment.
   * The lock saves work; that an order is paid once, the data says.
   */
  pay(orderId: string, user: string, signal?: AbortSignal) {
    if (!this.orders.ownedBy(orderId, user)) throw new NotFoundException('No such order')
    return this.locks.run(
      `order:${orderId}`,
      () => {
        if (!this.orders.markPaid(orderId)) throw new ConflictException('The order is paid')
        return { orderId, paid: true }
      },
      { wait: 2_000, ...(signal && { signal }) },
    )
  }
}

const ofMonth = { params: z.object({ month: z.string().regex(/^\d{4}-\d{2}$/) }) }

@Controller('reports')
export class ReportController {
  private reports = inject(ReportService)

  @Post(':month', ofMonth)
  build({ params }: Input<typeof ofMonth>) {
    return this.reports.build(params.month)
  }
}

@Controller('orders')
export class OrderController {
  private payments = inject(PaymentService)

  @Post(':id/payment')
  pay({ params, signal }: Input, c: Context) {
    return this.payments.pay(params.id!, Caller.get(c), signal)
  }
}

/** Pass a store that the instances share. Leave it out for one process. */
export const options = (store?: LockStore) =>
  ({
    controllers: [ReportController, OrderController],
    plugins: [signIn(), locks(store ? { store } : {})],
    guards: [SignedIn],
    requireGuards: true,
  }) satisfies AppOptions

export const buildApp = (store?: LockStore) => createApp(options(store))
```

## examples/locks/main.ts

```ts
import { createApp } from 'hinojs'
import { redisStore } from 'hinojs/lock'
import { listen } from 'hinojs/node'
import { Redis } from 'ioredis'
import { options } from './app.js'

// Without REDIS_URL the locks are in this process alone.
const url = process.env.REDIS_URL
const redis = url ? new Redis(url) : undefined
const base = options(redis ? redisStore(redis) : undefined)

const app = await createApp({
  ...base,
  plugins: [{ name: 'redis', stop: async () => void (await redis?.quit()) }, ...base.plugins],
})

await listen(app, { port: Number(process.env.PORT ?? 3000) })
```

## examples/locks/app.test.ts

```ts
import { signedInAs } from 'hinojs/auth'
import { LockAbortedError, Locks, memoryStore } from 'hinojs/lock'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options, PaymentService, ReportService } from './app.js'

// The tests are signed in as one user, unless they say otherwise.
const ada = signedInAs('ada')

/** Two apps with one store stand for two instances with one Redis. */
async function twoInstances() {
  const store = memoryStore()
  return [
    await createTestApp({ ...options(store), overrides: [ada] }),
    await createTestApp({ ...options(store), overrides: [ada] }),
  ] as const
}

test('a report is built by one instance at a time', async () => {
  const [a, b] = await twoInstances()
  const build = (app: typeof a) => app.request('/reports/2026-12', { method: 'POST' })
  const responses = await Promise.all([build(a), build(b), build(a), build(b)])
  expect(responses.map((response) => response.status).sort()).toEqual([201, 409, 409, 409])
  expect(a.get(ReportService).builds + b.get(ReportService).builds).toBe(1)

  // The lock was given back.
  expect((await build(b)).status).toBe(201)
})

test('another month is another lock', async () => {
  const [a, b] = await twoInstances()
  const responses = await Promise.all([
    a.request('/reports/2026-11', { method: 'POST' }),
    b.request('/reports/2026-12', { method: 'POST' }),
  ])
  expect(responses.map((response) => response.status)).toEqual([201, 201])
})

test('payments of one order wait for each other, and the data lets one of them pay', async () => {
  const [a] = await twoInstances()
  const pay = () => a.request('/orders/7/payment', { method: 'POST' })
  const responses = await Promise.all([pay(), pay(), pay()])
  expect(responses.map((response) => response.status).sort()).toEqual([201, 409, 409])
})

test('a client that has gone does not stay in line', async () => {
  const [a] = await twoInstances()
  const client = new AbortController()
  const reason = await a.get(Locks).run('order:7', async () => {
    const waiting = a.get(PaymentService).pay('7', 'ada', client.signal)
    client.abort('gone')
    return waiting.catch((error) => error)
  })
  expect(reason).toBeInstanceOf(LockAbortedError)
  // It did not pay when its turn came.
  expect((await a.request('/orders/7/payment', { method: 'POST' })).status).toBe(201)
})

test('the nightly run skips what another is building', async () => {
  const app = await createTestApp({ ...options(), overrides: [ada] })
  const reports = app.get(ReportService)
  const both = await Promise.all([reports.nightly('2026-01'), reports.nightly('2026-01')])
  expect(both.sort()).toEqual(['built', 'skipped'])
})

test('an order of somebody else is not found', async () => {
  const app = await createTestApp(options())
  const response = await app.request('/orders/7/payment', {
    method: 'POST',
    headers: { authorization: 'Bearer token-of-bob' },
  })
  expect(response.status).toBe(404)
})

test('a store that does not answer means that the work did not run', async () => {
  const down = () => Promise.reject(new Error('ECONNREFUSED'))
  const app = await createTestApp({
    ...options({ acquire: down, extend: down, release: down }),
    logger: false,
  })
  const reports = app.get(ReportService)

  expect(await reports.nightly('2026-01')).toBe('skipped')
  expect(reports.builds).toBe(0)
})

test('a lock that is lost while the work runs asks for somebody to look', async () => {
  // It grants the lock, and at the end it is not ours any more.
  const lost = { acquire: () => 1, extend: () => false, release: () => false }
  const app = await createTestApp({ ...options(lost), logger: false })

  expect(await app.get(ReportService).nightly('2026-01')).toBe('check')
})
```
