# Example: mail

Mail: send it through a queue or at once, over SMTP, handle a MailError, read it in a test, and limit who may make the app send it.

## examples/mail/app.ts

```ts
/**
 * Mail: send it through a queue or at once, over SMTP, handle a MailError, read it in a test,
 * and limit who may make the app send it.
 *
 * Guide: docs/mail.md
 *
 * Not like Nest: no `@nestjs-modules/mailer`. `mail()` is a plugin and `Mailer` is injected;
 * mails go through the queue, or at once with `sendNow()`.
 *
 * Run it with `tsx examples/mail/main.ts` against Mailpit on your machine
 * (`docker run -p 1025:1025 -p 8025:8025 axllent/mailpit`).
 */
import {
  type AppOptions,
  Controller,
  createApp,
  Injectable,
  type Input,
  inject,
  Post,
  ServiceUnavailableException,
  UnprocessableEntityException,
} from 'hinojs'
import { MailError, Mailer, type MailTransport, mail } from 'hinojs/mail'
import { queues } from 'hinojs/queue'
import { RateLimit, rateLimit } from 'hinojs/rate-limit'
import { z } from 'zod'

@Injectable()
export class Welcome {
  private mailer = inject(Mailer)

  send(email: string) {
    return this.mailer.send({
      to: email,
      subject: 'Welcome',
      text: 'Your account is ready.',
    })
  }

  // At once, so that the caller learns whether the server took it. A `MailError` names no
  // address and repeats nothing of what the server said.
  async confirm(email: string) {
    try {
      await this.mailer.sendNow({ to: email, subject: 'Confirm', text: 'It is you.' })
    } catch (error) {
      if (!(error instanceof MailError)) throw error
      if (error.permanent) throw new UnprocessableEntityException('The address was refused')
      throw new ServiceUnavailableException('Mail cannot be sent now', { cause: error })
    }
  }
}

const SignUp = { body: z.object({ email: z.email() }) }

// Anyone can call these and they send mail to any address they name: without a limit that is
// a tool for spam. Five an hour from one address. Behind a proxy, set `trustProxy`.
@Controller('/accounts')
@RateLimit({ limit: 5, window: 3_600_000, key: 'address' })
export class Accounts {
  private welcome = inject(Welcome)

  @Post('/', SignUp)
  async create({ body }: Input<typeof SignUp>) {
    await this.welcome.send(body.email)
    return { created: true }
  }

  @Post('/confirmation', SignUp)
  async confirm({ body }: Input<typeof SignUp>) {
    await this.welcome.confirm(body.email)
    return { sent: true }
  }
}

export const options = (transport: MailTransport) =>
  ({
    controllers: [Accounts],
    plugins: [
      rateLimit({ limit: 100, window: 60_000 }),
      queues(),
      mail({ transport, from: { name: 'Shop', address: 'no-reply@shop.example' } }),
    ],
  }) satisfies AppOptions

export const buildApp = (transport: MailTransport) => createApp(options(transport))
```

## examples/mail/main.ts

```ts
import { smtp } from 'hinojs/mail/smtp'
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

// Without TLS only for Mailpit on this machine. A real server: smtps://user:password@host
const app = await buildApp(
  smtp({ url: process.env.SMTP_URL ?? 'smtp://localhost:1025', plaintext: !process.env.SMTP_URL }),
)
await listen(app, { port: Number(process.env.PORT ?? 3000) })
```

## examples/mail/app.test.ts

```ts
import { MailError, memoryMail } from 'hinojs/mail'
import { createTestApp } from 'hinojs/testing'
import { expect, it, vi } from 'vitest'
import { options } from './app.js'

it('sends a welcome mail from the queue', async () => {
  const transport = memoryMail()
  const app = await createTestApp(options(transport))
  const response = await app.request('/accounts', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email: 'ann@example.com' }),
  })
  expect(response.status).toBe(201)
  await vi.waitFor(() => expect(transport.sent).toHaveLength(1), { timeout: 15_000 })
  expect(transport.sent[0]).toMatchObject({ to: [{ address: 'ann@example.com' }], subject: 'Welcome' })
  await app.close()
})

it('says whether trying again can help when the server does not take a mail', async () => {
  let permanent = true
  const app = await createTestApp(
    options({
      send: async () => {
        throw new MailError('EENVELOPE', 550, permanent)
      },
    }),
  )
  const confirm = () =>
    app.request('/accounts/confirmation', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ email: 'ann@example.com' }),
    })
  expect((await confirm()).status).toBe(422)
  permanent = false
  expect((await confirm()).status).toBe(503)
  await app.close()
})

it('lets one address send only so many mails', async () => {
  const app = await createTestApp(options(memoryMail()))
  const signUp = () =>
    app.request('/accounts', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ email: 'ann@example.com' }),
    })
  for (let i = 0; i < 5; i++) expect((await signUp()).status).toBe(201)
  expect((await signUp()).status).toBe(429)
  await app.close()
})
```
