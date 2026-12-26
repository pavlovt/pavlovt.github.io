# Example: credentials

Several kinds of credentials in one application: people send a JWT, machines send an API key, and firstOf() asks the one that the request has credentials for.

## examples/credentials/app.ts

```ts
/**
 * Several kinds of credentials in one application: people send a JWT, machines send an API
 * key, and `firstOf()` asks the one that the request has credentials for.
 *
 * Guide: docs/auth.md
 *
 * Not like Nest: no Passport strategies and no `AuthGuard(['jwt', 'api-key'])`. An
 * authenticator is an object that says who a request is from; `firstOf()` makes one of
 * several, and the guards of `hinojs/auth` work with it as with any other.
 */
import { createHash } from 'node:crypto'
import {
  type AppOptions,
  Controller,
  createApp,
  createConfig,
  Get,
  type Input,
  inject,
  Post,
  Public,
  Roles,
} from 'hinojs'
import {
  AUTHENTICATOR,
  auth,
  callerKey,
  firstOf,
  RolesGuard,
  type SelectiveAuthenticator,
  SignedIn,
} from 'hinojs/auth'
import { jwtAuthenticator } from 'hinojs/auth/jwt'
import type { Context } from 'hono'
import { z } from 'zod'

// No default: a secret that is written in the code is known to everyone who reads it.
export const Env = createConfig(
  z.object({ JWT_SECRET: z.string().min(32), PRINTER_API_KEY: z.string().min(16) }),
  { name: 'environment' },
)

export type Who =
  | { kind: 'person'; sub: string; role: 'admin' | 'member' }
  | { kind: 'machine'; sub: string; role: 'printer' }

export const Caller = callerKey<Who>()

// Keys are compared by their hash, as a table of keys would keep them.
const hash = (key: string) => createHash('sha256').update(key).digest('hex')

function apiKeys(): SelectiveAuthenticator<Who> {
  const machines = new Map<string, Who>([
    [hash(inject(Env).PRINTER_API_KEY), { kind: 'machine', sub: 'printer', role: 'printer' }],
  ])
  return {
    // Is the header there, right or wrong: a wrong key is not signed in, whatever else comes.
    has: (c) => c.req.header('x-api-key') !== undefined,
    authenticate: (c) => machines.get(hash(c.req.header('x-api-key') ?? '')),
  }
}

@Controller()
export class JobController {
  private authenticator = inject(AUTHENTICATOR)

  @Get('me')
  me(_input: Input, c: Context) {
    return Caller.get(c)
  }

  @Roles('printer')
  @Post('jobs/next')
  next() {
    return { job: 1 }
  }

  @Roles('admin')
  @Get('jobs')
  jobs() {
    return []
  }

  // No guard runs for a public route, so it asks the authenticator itself.
  @Public()
  @Get('greeting')
  async greeting(_input: Input, c: Context) {
    const who = (await this.authenticator.authenticate(c)) as Who | null | undefined
    return { hello: who?.sub ?? 'stranger' }
  }
}

export const options = {
  controllers: [JobController],
  plugins: [
    auth<Who>({
      authenticator: () =>
        firstOf(apiKeys(), jwtAuthenticator<Who>({ secret: () => inject(Env).JWT_SECRET, alg: 'HS256' })),
      roles: (who) => [who.role],
    }),
  ],
  guards: [SignedIn, RolesGuard],
  requireGuards: true,
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/credentials/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: Number(process.env.PORT ?? 3000) })
```

## examples/credentials/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { sign } from 'hono/jwt'
import { expect, test } from 'vitest'
import { Env, options } from './app.js'

const env = { JWT_SECRET: 'a secret for tests only, 32 chars', PRINTER_API_KEY: 'printer-key-for-tests' }
const testApp = () => createTestApp({ ...options, overrides: [{ provide: Env, useValue: env }] })

const person = async (role: string) => ({
  authorization: `Bearer ${await sign(
    { kind: 'person', sub: 'ada', role, exp: Math.floor(Date.now() / 1000) + 60 },
    env.JWT_SECRET,
    'HS256',
  )}`,
})
const printer = { 'x-api-key': env.PRINTER_API_KEY }

test('each kind of credentials is told apart, and roles hold for both', async () => {
  const app = await testApp()
  const next = (headers: Record<string, string>) => app.request('/jobs/next', { method: 'POST', headers })

  expect((await next(printer)).status).toBe(201)
  expect((await next(await person('admin'))).status).toBe(403)
  expect((await app.request('/jobs', { headers: await person('admin') })).status).toBe(200)
  expect((await app.request('/jobs', { headers: printer })).status).toBe(403)
  expect((await app.request('/me')).status).toBe(401)
})

test('a wrong key does not fall back to the token beside it', async () => {
  const app = await testApp()
  const headers = { ...(await person('admin')), 'x-api-key': 'wrong' }
  expect((await app.request('/me', { headers })).status).toBe(401)
})

test('a public route can still ask who it is', async () => {
  const app = await testApp()
  expect(await (await app.request('/greeting', { headers: printer })).json()).toEqual({ hello: 'printer' })
  expect(await (await app.request('/greeting')).json()).toEqual({ hello: 'stranger' })
})
```
