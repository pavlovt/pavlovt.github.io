# Example: rate-limiting

Rate limiting: a default limit for the whole app, a stricter one for signing in, none for a status route, and signed-in callers counted by user and not by address.

## examples/rate-limiting/app.ts

```ts
/**
 * Rate limiting: a default limit for the whole app, a stricter one for signing in, none for
 * a status route, and signed-in callers counted by user and not by address.
 *
 * Guide: docs/rate-limiting.md
 *
 * Not like Nest: no `@nestjs/throttler`, no `ThrottlerGuard` and no `getTracker()`. The
 * `rateLimit()` plugin limits every route, `@RateLimit()` changes the limit of a controller
 * or a route, and `key` says whom to count. The window is in milliseconds.
 */
import {
  type AppOptions,
  type CanActivate,
  Controller,
  clientAddress,
  createApp,
  createContextKey,
  type ExecutionContext,
  Get,
  Injectable,
  type Input,
  inject,
  Post,
  Public,
  type TrustProxy,
  UnauthorizedException,
} from 'hinojs'
import { RateLimit, type RateLimitStore, rateLimit } from 'hinojs/rate-limit'
import type { Context } from 'hono'
import { z } from 'zod'

const CurrentUser = createContextKey<string>('user')

/** Stands for a real check of a token: see the guards and auth-jwt examples. */
export class TokenGuard implements CanActivate {
  canActivate({ c }: ExecutionContext) {
    const user = /^Bearer (\w+)-token$/.exec(c.req.header('authorization') ?? '')?.[1]
    if (!user) throw new UnauthorizedException('Sign in first')
    CurrentUser.set(c, user)
    return true
  }
}

const login = { body: z.object({ user: z.string(), password: z.string() }) }

/** For a person to look at after an attack. In memory and bounded here. */
@Injectable()
export class FailedLogins {
  readonly addresses: string[] = []

  add(address: string) {
    if (this.addresses.push(address) > 100) this.addresses.shift()
  }
}

@Controller('session')
export class SessionController {
  private failed = inject(FailedLogins)

  // Five attempts a minute from one address, whichever users they are for.
  @Post('', login)
  @Public()
  @RateLimit({ limit: 5, window: 60_000, key: 'address' })
  login({ body }: Input<typeof login>, c: Context) {
    if (body.password !== 'correct') {
      // The address of the client, past the proxies of `trustProxy`: never read the header
      // yourself. Nothing without a server, as in a test that does not say one.
      this.failed.add(clientAddress(c) ?? 'unknown')
      throw new UnauthorizedException('Wrong user or password')
    }
    return { token: `${body.user}-token` }
  }
}

@Controller('notes')
export class NoteController {
  // The app's limit, counted for the user that the guard found.
  @Get()
  list(_input: Input, c: Context) {
    return [`a note of ${CurrentUser.get(c)}`]
  }
}

@Controller('status')
@Public()
@RateLimit(false)
export class StatusController {
  @Get()
  get() {
    return { ok: true }
  }
}

/** What depends on where the app runs. Leave both out for one process with no proxy in front. */
export interface Deployment {
  store?: RateLimitStore
  trustProxy?: TrustProxy
}

export const options = ({ store, trustProxy }: Deployment = {}) =>
  ({
    controllers: [SessionController, NoteController, StatusController],
    guards: [TokenGuard],
    plugins: [
      rateLimit({
        limit: 100,
        window: 60_000,
        // Asked after the guards. On a public route there is no user, and the address is counted.
        key: (c) => CurrentUser.find(c),
        ...(store ? { store } : {}),
      }),
    ],
    ...(trustProxy === undefined ? {} : { trustProxy }),
  }) satisfies AppOptions

export const buildApp = (deployment?: Deployment) => createApp(options(deployment))
```

## examples/rate-limiting/main.ts

```ts
import { createApp } from 'hinojs'
import { listen } from 'hinojs/node'
import { redisStore } from 'hinojs/rate-limit'
import { Redis } from 'ioredis'
import { options } from './app.js'

// Without REDIS_URL the app counts in its own memory, which is right for one process.
const url = process.env.REDIS_URL
const redis = url ? new Redis(url) : undefined
const base = options({
  ...(redis ? { store: redisStore(redis) } : {}),
  // How many proxies are in front. Leave it out without one: then the header is not believed.
  ...(process.env.PROXIES ? { trustProxy: Number(process.env.PROXIES) } : {}),
})

const app = await createApp({
  ...base,
  plugins: [{ name: 'redis', stop: async () => void (await redis?.quit()) }, ...base.plugins],
})

await listen(app, { port: Number(process.env.PORT ?? 3000) })
```

## examples/rate-limiting/app.test.ts

```ts
import { memoryStore } from 'hinojs/rate-limit'
import { createTestApp } from 'hinojs/testing'
import { afterEach, expect, test, vi } from 'vitest'
import { options } from './app.js'

afterEach(() => {
  vi.useRealTimers()
})

const attempt = (password: string) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ user: 'ada', password }),
})

test('the sixth attempt to sign in within a minute is refused, right or wrong', async () => {
  vi.useFakeTimers()
  const app = await createTestApp(options())
  for (let i = 0; i < 5; i++) {
    expect((await app.request('/session', attempt('guess'))).status).toBe(401)
  }
  const refused = await app.request('/session', attempt('correct'))
  expect(refused.status).toBe(429)
  expect(refused.headers.get('retry-after')).toBe('60')

  vi.advanceTimersByTime(60_000)
  expect((await app.request('/session', attempt('correct'))).status).toBe(201)
})

test('each user has a count, and two instances with one store share it', async () => {
  const store = memoryStore()
  const a = await createTestApp(options({ store }))
  const b = await createTestApp(options({ store }))
  const as = (user: string) => ({ headers: { authorization: `Bearer ${user}-token` } })

  await a.request('/notes', as('ada'))
  const second = await b.request('/notes', as('ada'))
  expect(second.headers.get('ratelimit')).toBe('"default";a=98;w=60')
  const other = await b.request('/notes', as('bob'))
  expect(other.headers.get('ratelimit')).toBe('"default";a=99;w=60')
})

test('behind a proxy, the address it reports is counted', async () => {
  const app = await createTestApp(options({ trustProxy: 1 }))
  // The proxy adds the address it was called from at the end. What is in front, the client wrote.
  const from = (address: string, i = 0) => ({
    ...attempt('guess'),
    headers: { 'content-type': 'application/json', 'x-forwarded-for': `10.1.1.${i}, ${address}` },
  })
  for (let i = 0; i < 5; i++) await app.request('/session', from('203.0.113.1', i))
  expect((await app.request('/session', from('203.0.113.1', 6))).status).toBe(429)
  expect((await app.request('/session', from('203.0.113.2'))).status).toBe(401)
})

test('the status route has no limit', async () => {
  const app = await createTestApp(options())
  const response = await app.request('/status')
  expect([response.status, response.headers.has('ratelimit')]).toEqual([200, false])
})
```
