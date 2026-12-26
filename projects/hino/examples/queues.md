# Example: queues

Queues: do work after the response, with retries, and be told when a job failed for good, with a limit on who may add jobs.

## examples/queues/app.ts

```ts
/**
 * Queues: do work after the response, with retries, and be told when a job failed for good,
 * with a limit on who may add jobs.
 *
 * Guide: docs/queues.md
 *
 * Not like Nest: no `BullModule.registerQueue()`, no `@InjectQueue('emails')`, no
 * `@Processor` class with `@Process` methods. A queue is a typed constant from
 * `createQueue`; `Queues.add` stores a job and `@Consume(queue)` on a method runs it. The
 * default adapter keeps jobs in memory; `hinojs/queue/bullmq` keeps them in Redis.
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
import { events, OnEvent } from 'hinojs/events'
import {
  Consume,
  createQueue,
  type FailedJobEvent,
  type JobContext,
  JobFailed,
  Queues,
  queues,
  UnrecoverableJobError,
} from 'hinojs/queue'
import { RateLimit, rateLimit } from 'hinojs/rate-limit'
import { z } from 'zod'

const Email = z.object({ to: z.email(), template: z.enum(['invite', 'receipt']) })

// The schema checks the payload when a job is added and again when it is consumed.
export const Emails = createQueue('emails', Email, { attempts: 3, backoff: 10 })

@Injectable()
export class Smtp {
  readonly delivered: string[] = []
  failuresLeft = 0

  async send(to: string, template: string) {
    if (this.failuresLeft-- > 0) throw new Error('SMTP timeout')
    this.delivered.push(`${template} to ${to}`)
  }
}

@Injectable()
export class Mailer {
  private smtp = inject(Smtp)

  // Throwing fails the attempt, and the job is tried again until `attempts` is used up.
  @Consume(Emails, { concurrency: 5 })
  async send(email: z.infer<typeof Email>, job: JobContext) {
    if (email.to.endsWith('@blocked.example')) {
      throw new UnrecoverableJobError(`${email.to} is blocked`) // trying again cannot help
    }
    await this.smtp.send(email.to, `${email.template} (attempt ${job.attempt})`)
  }
}

/** A job that used up its attempts, or cannot succeed. Stands for an alert to a person. */
@Injectable()
export class Alerts {
  readonly failed: string[] = []

  @OnEvent(JobFailed)
  onFailed(job: FailedJobEvent) {
    // Not the payload: it has an address in it.
    this.failed.push(`${job.queue} job ${job.id} after attempt ${job.attempt}`)
  }
}

const invite = { body: z.object({ email: z.email() }) }

// Anyone can call this and it sends mail to any address they name: without a limit it is a
// tool for spam. Five an hour from one address. Behind a proxy, set `trustProxy`.
@Controller('invites')
@RateLimit({ limit: 5, window: 3_600_000, key: 'address' })
export class InviteController {
  private queues = inject(Queues)

  @Post('', invite)
  @HttpCode(202)
  async create({ body }: Input<typeof invite>) {
    await this.queues.add(Emails, { to: body.email, template: 'invite' })
    return { queued: true }
  }
}

export const options = {
  controllers: [InviteController],
  // With events(), a failed job is an event; without it, it is only logged.
  plugins: [events(), queues(), rateLimit({ limit: 100, window: 60_000 })],
  // Nothing injects a consumer, so list it. A process that lists no consumer only adds jobs.
  providers: [Mailer, Alerts],
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/queues/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/queues/app.test.ts

```ts
import { events } from 'hinojs/events'
import { memoryQueue, QueuePayloadError, Queues, queues } from 'hinojs/queue'
import { rateLimit } from 'hinojs/rate-limit'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Alerts, Emails, options, Smtp } from './app.js'

// A test keeps the adapter, so that it can wait until every job has run.
async function build() {
  const adapter = memoryQueue()
  const app = await createTestApp({
    ...options,
    plugins: [events(), queues({ adapter }), rateLimit({ limit: 100, window: 60_000 })],
  })
  return { app, adapter, smtp: app.get(Smtp) }
}

const invite = (email: string) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ email }),
})

test('the request answers at once and the consumer runs the job', async () => {
  const { app, adapter, smtp } = await build()

  const response = await app.request('/invites', invite('ada@example.com'))
  expect(response.status).toBe(202)

  await adapter.idle()
  expect(smtp.delivered).toEqual(['invite (attempt 1) to ada@example.com'])
  await app.close()
})

test('a failed attempt is tried again, and an unrecoverable job is not', async () => {
  const { app, adapter, smtp } = await build()
  smtp.failuresLeft = 2

  await app.request('/invites', invite('bob@example.com'))
  await app.request('/invites', invite('eve@blocked.example'))
  await adapter.idle()

  expect(smtp.delivered).toEqual(['invite (attempt 3) to bob@example.com'])
  expect(adapter.failed.map((job) => job.payload)).toEqual([
    { to: 'eve@blocked.example', template: 'invite' },
  ])
  await app.close()
})

test('a job that cannot succeed is reported, and a bad payload is not added', async () => {
  const { app, adapter } = await build()
  await app.request('/invites', invite('ada@blocked.example'))
  await adapter.idle()
  expect(app.get(Alerts).failed).toEqual([expect.stringContaining('emails job')])

  // The producer is told: that is where the bug is.
  const added = app.get(Queues).add(Emails, { to: 'not an address', template: 'invite' })
  await expect(added).rejects.toThrow(QueuePayloadError)
})

test('one address cannot make the app send mail without end', async () => {
  const { app } = await build()
  const statuses = []
  for (let i = 0; i < 6; i++) statuses.push((await app.request('/invites', invite('ada@example.com'))).status)
  expect(statuses).toEqual([202, 202, 202, 202, 202, 429])
})
```
