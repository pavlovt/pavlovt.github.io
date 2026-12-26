# Example: webhooks

Webhooks received: a signature is checked over the bytes that were sent, the body is still validated, and each delivery is worked on once: through a queue, or with once.

## examples/webhooks/app.ts

```ts
/**
 * Webhooks received: a signature is checked over the bytes that were sent, the body is still
 * validated, and each delivery is worked on once: through a queue, or with `once`.
 *
 * Guide: docs/webhooks.md
 *
 * Not like Nest: no `rawBody: true` and no middleware per sender. `webhookSignature()` is a
 * guard, and the route keeps its `body` schema.
 */
import { createHash } from 'node:crypto'
import {
  type AppOptions,
  type CanActivate,
  Controller,
  createApp,
  createConfig,
  createToken,
  type ExecutionContext,
  HttpCode,
  Injectable,
  type Input,
  inject,
  keepRawBody,
  Post,
  Public,
  rawBody,
  UnauthorizedException,
  Use,
  UseGuards,
} from 'hinojs'
import { type IdempotencyStore, memoryStore } from 'hinojs/idempotency'
import { Consume, createQueue, Queues, queues } from 'hinojs/queue'
import { webhookSignature } from 'hinojs/webhooks'
import type { Context } from 'hono'
import { z } from 'zod'

// Read at boot: an application without its secrets does not start.
export const Env = createConfig(
  z.object({ ORDERS_WEBHOOK_SECRET: z.string(), GITHUB_WEBHOOK_SECRET: z.string() }),
)

/** Stands for the login of the rest of the application: see the guards and auth-jwt examples. */
export class TokenGuard implements CanActivate {
  canActivate({ c }: ExecutionContext) {
    if (c.req.header('authorization') === 'Bearer staff-token') return true
    throw new UnauthorizedException('Sign in first')
  }
}

export const Deliveries = createQueue('deliveries', z.object({ delivery: z.string(), what: z.string() }), {
  attempts: 3,
})

/** Does each delivery once. In a real application the set is a unique column in the database. */
@Injectable()
export class Worker {
  readonly done = new Map<string, string>()

  @Consume(Deliveries)
  async handle({ delivery, what }: { delivery: string; what: string }) {
    if (!this.done.has(delivery)) this.done.set(delivery, what)
  }
}

/**
 * The deliveries that were handled. For more than one process:
 * `factory: () => redisStore(new Redis(url))`.
 */
export const HANDLED = createToken<IdempotencyStore>('HANDLED', { factory: () => memoryStore() })

/** Stands for work that is quick enough to be done before the answer. */
@Injectable()
export class Deployments {
  readonly refs: string[] = []

  async deploy(ref: string) {
    if (ref === 'refs/heads/broken') throw new Error('This cannot be deployed')
    this.refs.push(ref)
  }
}

const orderPaid = { body: z.object({ type: z.literal('order.paid'), orderId: z.string() }) }
const push = { body: z.object({ ref: z.string() }) }

@Controller('webhooks')
export class WebhookController {
  private queues = inject(Queues)
  private deployments = inject(Deployments)

  // A sender that follows Standard Webhooks. `@Public()` takes off the login, not the signature.
  @Public()
  @Post('orders', orderPaid)
  @UseGuards(
    webhookSignature({
      secret: () => inject(Env).ORDERS_WEBHOOK_SECRET,
      // How far the sender's time may be from ours, in milliseconds. Five minutes is the default.
      tolerance: 5 * 60 * 1000,
    }),
  )
  @HttpCode(204)
  async orders({ body }: Input<typeof orderPaid>, c: Context) {
    // The id is signed, so it can be trusted. The queue drops a second job with it while the
    // first waits or runs, and the consumer sees to what comes later.
    const delivery = c.req.header('webhook-id')!
    await this.queues.add(Deliveries, { delivery, what: body.orderId }, { id: delivery })
  }

  @Public()
  @Post('github', push)
  @UseGuards(
    webhookSignature({
      secret: () => inject(Env).GITHUB_WEBHOOK_SECRET,
      scheme: 'github',
      // A repeat is answered with the 204 and does not come here. GitHub signs neither an id nor a
      // time, so what counts is the body, and a recorded request passes again after `keep`.
      once: () => inject(HANDLED),
      keep: 90 * 24 * 60 * 60 * 1000,
    }),
  )
  @HttpCode(204)
  async github({ body }: Input<typeof push>) {
    // When this throws, the delivery has not been handled, and the next try comes here again.
    await this.deployments.deploy(body.ref)
  }
}

const note = { body: z.object({ text: z.string().max(1000) }) }

@Controller('imports')
export class ImportController {
  // A `body` schema reads the body before the handler. To see the bytes as they were sent, for a
  // checksum or a check of your own, keep them: a signature guard does that by itself.
  @Post('', note)
  @Use(keepRawBody)
  async add({ body }: Input<typeof note>, c: Context) {
    const checksum = createHash('sha256')
      .update(await rawBody(c))
      .digest('hex')
    return { length: body.text.length, checksum }
  }
}

export const options = () =>
  ({
    controllers: [WebhookController, ImportController],
    providers: [Worker, Deployments],
    plugins: [queues()],
    guards: [TokenGuard],
  }) satisfies AppOptions

export const buildApp = () => createApp(options())
```

## examples/webhooks/main.ts

```ts
// ORDERS_WEBHOOK_SECRET=whsec_... GITHUB_WEBHOOK_SECRET=... node examples/webhooks/main.js
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: Number(process.env.PORT ?? 3000) })
```

## examples/webhooks/app.test.ts

```ts
import { createHash, createHmac, randomBytes } from 'node:crypto'
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { Deployments, Env, options, Worker } from './app.js'

// Made up for this run.
const secrets = {
  orders: `whsec_${randomBytes(32).toString('base64')}`,
  github: randomBytes(32).toString('hex'),
}
const build = () =>
  createTestApp({
    ...options(),
    overrides: [
      {
        provide: Env,
        useValue: { ORDERS_WEBHOOK_SECRET: secrets.orders, GITHUB_WEBHOOK_SECRET: secrets.github },
      },
    ],
  })

/** What a sender of Standard Webhooks does. */
function order(id: string, body: string, secret = secrets.orders) {
  const timestamp = String(Math.floor(Date.now() / 1000))
  const signature = createHmac('sha256', Buffer.from(secret.slice(6), 'base64'))
    .update(`${id}.${timestamp}.${body}`)
    .digest('base64')
  return {
    method: 'POST',
    headers: {
      'content-type': 'application/json',
      'webhook-id': id,
      'webhook-timestamp': timestamp,
      'webhook-signature': `v1,${signature}`,
    },
    body,
  }
}

const paid = JSON.stringify({ type: 'order.paid', orderId: 'o-1' })

test('a signed order is taken, and once for each delivery', async () => {
  const app = await build()
  expect((await app.request('/webhooks/orders', order('msg_1', paid))).status).toBe(204)
  expect((await app.request('/webhooks/orders', order('msg_1', paid))).status).toBe(204)
  await vi.waitFor(() => expect(app.get(Worker).done).toEqual(new Map([['msg_1', 'o-1']])))
  await app.close()
})

test('a signature of another secret is refused', async () => {
  const app = await build()
  const other = `whsec_${randomBytes(32).toString('base64')}`
  expect((await app.request('/webhooks/orders', order('msg_2', paid, other))).status).toBe(401)
  await app.close()
})

function pushTo(ref: string, delivery: string) {
  const body = JSON.stringify({ ref })
  const signature = createHmac('sha256', secrets.github).update(body).digest('hex')
  return {
    method: 'POST',
    headers: {
      'content-type': 'application/json',
      'x-hub-signature-256': `sha256=${signature}`,
      'x-github-delivery': delivery,
    },
    body,
  }
}

test('a push of GitHub is deployed once, also when it is sent again under another id', async () => {
  const app = await build()
  for (const delivery of ['1', '2']) {
    const response = await app.request('/webhooks/github', pushTo('refs/heads/main', delivery))
    expect(response.status).toBe(204)
  }
  expect(app.get(Deployments).refs).toEqual(['refs/heads/main'])
  await app.close()
})

test('a push that failed runs again when it is sent again', async () => {
  const app = await build()
  const deploy = vi.spyOn(app.get(Deployments), 'deploy')
  const send = () => app.request('/webhooks/github', pushTo('refs/heads/broken', '3'))
  expect([(await send()).status, (await send()).status]).toEqual([500, 500])
  expect(deploy).toHaveBeenCalledTimes(2)
  await app.close()
})

test('keepRawBody gives the bytes that were sent, beside the validated body', async () => {
  const app = await createTestApp({
    ...options(),
    overrides: [
      {
        provide: Env,
        useValue: { ORDERS_WEBHOOK_SECRET: secrets.orders, GITHUB_WEBHOOK_SECRET: secrets.github },
      },
    ],
  })
  const sent = '{ "text" : "hi" }'
  const response = await app.request('/imports', {
    method: 'POST',
    headers: { authorization: 'Bearer staff-token', 'content-type': 'application/json' },
    body: sent,
  })
  expect(await response.json()).toEqual({
    length: 2,
    checksum: createHash('sha256').update(sent).digest('hex'),
  })
})
```
