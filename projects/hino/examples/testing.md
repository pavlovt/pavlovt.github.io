# Example: testing

Testing: routes called without a server with createTestApp(), with fakes for a service, for a value behind a token and for the configuration.

## examples/testing/app.ts

```ts
/**
 * Testing: routes called without a server with createTestApp(), with fakes for a service, for
 * a value behind a token and for the configuration.
 *
 * Guide: docs/testing.md
 *
 * Not like Nest: no `Test.createTestingModule({ ... }).overrideProvider(X).useValue(y).compile()`
 * and no supertest. `createTestApp({ overrides })` builds the app with replacements, and
 * `app.request()` sends a request to it without a server.
 */
import {
  type AppOptions,
  Controller,
  createApp,
  createConfig,
  createToken,
  Injectable,
  type Input,
  inject,
  type OnApplicationBootstrap,
  type OnApplicationShutdown,
  Post,
} from 'hinojs'
import { z } from 'zod'

export const Env = createConfig(z.object({ INVITE_FROM: z.email() }), { name: 'environment' })

// A value that changes: a test wants to fix it.
export const NOW = createToken<() => Date>('NOW', { factory: () => () => new Date() })

// Talks to the outside world: a test must never run the real one.
@Injectable()
export class Mailer {
  async send(_from: string, _to: string, _text: string): Promise<void> {
    throw new Error('This would send a real email')
  }
}

@Injectable()
export class InviteService {
  private mailer = inject(Mailer)
  private env = inject(Env)
  private now = inject(NOW)

  async invite(email: string) {
    const expires = new Date(this.now().getTime() + 24 * 60 * 60 * 1000)
    await this.mailer.send(
      this.env.INVITE_FROM,
      email,
      `Your invitation is valid until ${expires.toISOString()}`,
    )
    return { email, expires: expires.toISOString() }
  }
}

export const RATES = createToken<Map<string, number>>('RATES')

/** A service that is ready only after its hook has run, and that has something to close. */
@Injectable()
export class PriceService implements OnApplicationBootstrap, OnApplicationShutdown {
  private rates = inject(RATES)
  currencies: string[] = []

  onApplicationBootstrap() {
    this.currencies = [...this.rates.keys()].sort()
  }

  onApplicationShutdown() {
    this.currencies = []
  }
}

const invite = { body: z.object({ email: z.email() }) }

@Controller('invites')
export class InviteController {
  private invites = inject(InviteService)

  @Post('', invite)
  create({ body }: Input<typeof invite>) {
    return this.invites.invite(body.email)
  }
}

export const options = { controllers: [InviteController] } satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/testing/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/testing/app.test.ts

```ts
import type { Provider } from 'hinojs'
import { createService, createTestApp, startService } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Env, InviteService, Mailer, NOW, options, PriceService, RATES } from './app.js'

// One fake for each thing the app must not really do. `overrides` win over every provider.
function fakes() {
  const sent: Array<{ from: string; to: string }> = []
  const overrides: Provider[] = [
    { provide: Mailer, useValue: { send: async (from: string, to: string) => void sent.push({ from, to }) } },
    { provide: NOW, useValue: () => new Date('2030-01-01T00:00:00Z') },
    { provide: Env, useValue: { INVITE_FROM: 'team@example.com' } },
  ]
  return { sent, overrides }
}

// 1. Through HTTP: the route, its validation and the services behind it. No server, no port.
test('POST /invites sends an invitation', async () => {
  const { sent, overrides } = fakes()
  const app = await createTestApp({ ...options, overrides })

  const response = await app.request('/invites', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email: 'ada@example.com' }),
  })

  expect(response.status).toBe(201)
  expect(await response.json()).toEqual({ email: 'ada@example.com', expires: '2030-01-02T00:00:00.000Z' })
  expect(sent).toEqual([{ from: 'team@example.com', to: 'ada@example.com' }])
  await app.close()
})

test('POST /invites refuses a body that is not an email', async () => {
  const { sent, overrides } = fakes()
  const app = await createTestApp({ ...options, overrides })

  const response = await app.request('/invites', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email: 'not an email' }),
  })

  expect(response.status).toBe(400)
  expect(sent).toEqual([])
})

// 2. One service, without HTTP and without an app: the service and what it injects.
test('InviteService sets the expiry one day ahead', async () => {
  const { sent, overrides } = fakes()
  const invites = createService(InviteService, { overrides })

  const invitation = await invites.invite('bob@example.com')
  expect(invitation.expires).toBe('2030-01-02T00:00:00.000Z')
  expect(sent).toEqual([{ from: 'team@example.com', to: 'bob@example.com' }])
})

// 3. One service with async factories and lifecycle hooks, still without an app.
test('PriceService knows its currencies once it has started', async () => {
  const { service, close } = await startService(PriceService, {
    overrides: [
      {
        provide: RATES,
        useFactory: async () =>
          new Map([
            ['USD', 1.1],
            ['EUR', 1],
          ]),
      },
    ],
  })
  expect(service.currencies).toEqual(['EUR', 'USD'])
  await close()
  expect(service.currencies).toEqual([])
})

// 4. Through an app with only that provider, for a service that a plugin is part of.
test('InviteService in an app of its own', async () => {
  const { overrides } = fakes()
  const app = await createTestApp({ providers: [InviteService], overrides })

  const invitation = await app.get(InviteService).invite('bob@example.com')
  expect(invitation.expires).toBe('2030-01-02T00:00:00.000Z')
  await app.close()
})
```

## examples/testing/vitest.config.ts

```ts
// The config of Vitest in an application: without the plugin, Vite cannot read the decorators.
import { decorators } from 'hinojs/vite'
import { defineConfig } from 'vitest/config'

export default defineConfig({ plugins: [decorators()] })
```
