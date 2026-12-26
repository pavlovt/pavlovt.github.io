# Example: brace-auth

Sign-in with brace-auth: passwords, sessions, API keys and forced two-factor login come from the library, and braceAuthPlugin() tells the guards of Hino who is calling.

## examples/brace-auth/app.ts

```ts
/**
 * Sign-in with brace-auth: passwords, sessions, API keys and forced two-factor login come from
 * the library, and braceAuthPlugin() tells the guards of Hino who is calling.
 *
 * Guide: docs/brace-auth.md
 *
 * Not like Nest: no Passport. `braceAuthPlugin()` is the whole wiring; a handler reads the
 * user with a key from `userKey()`, and `@Roles()` works as with any other sign-in.
 *
 * The database is SQLite of Node itself, in memory unless `DATABASE_FILE` is set. Node 22.13
 * or later has `node:sqlite` without a flag; 22.12 needs `--experimental-sqlite`.
 */
import { DatabaseSync } from 'node:sqlite'
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  type OnApplicationShutdown,
  Public,
  Roles,
} from 'hinojs'
import { RolesGuard, SignedIn } from 'hinojs/auth'
import { apiKeyOf, braceAuthPlugin, braceAuthToken, TwoFactorReady, userKey } from 'hinojs/brace-auth'
import type { Context } from 'hono'
import { z } from 'zod'
import { type Auth, makeAuth, type User } from './auth.js'

export const CurrentUser = userKey<Auth>()
// The instance itself, for a service that calls it: `inject(Accounts)`.
export const Accounts = braceAuthToken<Auth>()

@Injectable()
export class Database implements OnApplicationShutdown {
  readonly sql = new DatabaseSync(process.env.DATABASE_FILE ?? ':memory:')

  onApplicationShutdown() {
    this.sql.close()
  }
}

const byUser = { params: z.object({ id: z.string() }) }

@Controller('account')
export class AccountController {
  private accounts = inject(Accounts)

  @Get()
  me(_input: Input, c: Context) {
    // The record of the key the request came with, or nothing for a session.
    return { email: CurrentUser.get(c).email, via: apiKeyOf<Auth>(c)?.name ?? 'session' }
  }

  @Roles('admin')
  @Get('users/:id/two-factor', byUser)
  async twoFactor({ params }: Input<typeof byUser>) {
    return { setUpNeeded: await this.accounts.mustSetUpTwoFactor(params.id) }
  }

  @Public()
  @Get('status')
  status() {
    return { open: true }
  }
}

export const options = ({ twoFactorRequired = false } = {}) =>
  ({
    controllers: [AccountController],
    providers: [Database],
    plugins: [
      braceAuthPlugin({
        // Runs once at boot, so the database comes from a provider.
        auth: () => makeAuth(inject(Database).sql, { twoFactorRequired }),
        roles: (user: User) => [user.role],
        // Takes `x-api-key` beside the sessions.
        apiKeys: true,
        // What the library refuses is a problem document, as your own errors are.
        problems: true,
      }),
    ],
    // TwoFactorReady turns away a user who has to set up a second factor and has not.
    guards: [SignedIn, TwoFactorReady, RolesGuard],
    requireGuards: true,
  }) satisfies AppOptions

export const buildApp = () =>
  createApp(options({ twoFactorRequired: process.env.TWO_FACTOR_REQUIRED === 'true' }))
```

## examples/brace-auth/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: Number(process.env.PORT ?? 3000) })
```

## examples/brace-auth/app.test.ts

```ts
import { totp } from 'brace-auth'
import { createTestApp } from 'hinojs/testing'
import { describe, expect, test } from 'vitest'

// Node 22.12 has `node:sqlite` only with a flag: the test is skipped there.
const sqlite = await import('node:sqlite').catch(() => undefined)

const password = 'correct horse battery staple'
const credentials = { email: 'ada@example.com', password }

/** What an authenticator app shows: the code of the 30 seconds that now is. */
function codeFor(secret: string) {
  const letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
  const bits = [...secret].map((letter) => letters.indexOf(letter).toString(2).padStart(5, '0')).join('')
  const bytes = (bits.match(/.{8}/g) ?? []).map((byte) => Number.parseInt(byte, 2))
  return totp(Buffer.from(bytes), Math.floor(Date.now() / 30_000))
}

const send = (body: unknown, headers: Record<string, string> = {}) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json', ...headers },
  body: JSON.stringify(body),
})

describe.skipIf(!sqlite)('brace-auth', () => {
  /** An app with its own empty database, and the first user signed in. */
  async function signedIn(settings?: { twoFactorRequired: boolean }) {
    const { options } = await import('./app.js')
    const app = await createTestApp(options(settings))
    await app.request('/auth/setup', send(credentials))
    const login = await app.request('/auth/login', send(credentials))
    const { token, user } = (await login.json()) as { token: string; user: { id: string } }
    return { app, user, bearer: { authorization: `Bearer ${token}` } }
  }

  test('a session signs in, and a wrong password does not', async () => {
    const { app, bearer, user } = await signedIn()
    const me = await app.request('/account', { headers: bearer })
    expect(await me.json()).toEqual({ email: 'ada@example.com', via: 'session' })
    expect((await app.request('/account')).status).toBe(401)

    const wrong = await app.request('/auth/login', send({ ...credentials, password: 'no' }))
    expect(wrong.status).toBe(401)
    expect(wrong.headers.get('content-type')).toContain('application/problem+json')

    // The first user is the admin.
    const admin = await app.request(`/account/users/${user.id}/two-factor`, { headers: bearer })
    expect(await admin.json()).toEqual({ setUpNeeded: false })
    expect((await app.request('/account/status')).status).toBe(200)
  })

  test('an API key signs in as the user who made it', async () => {
    const { app, bearer } = await signedIn()
    const made = await app.request('/auth/api-keys', send({ name: 'nightly report', password }, bearer))
    const { key } = (await made.json()) as { key: string }

    const me = await app.request('/account', { headers: { 'x-api-key': key } })
    expect(await me.json()).toEqual({ email: 'ada@example.com', via: 'nightly report' })
    expect((await app.request('/account', { headers: { 'x-api-key': 'no' } })).status).toBe(401)
  })

  test('where two factors are required, a user sets one up first', async () => {
    const { app, bearer } = await signedIn({ twoFactorRequired: true })
    expect((await app.request('/account', { headers: bearer })).status).toBe(403)

    const setup = await app.request('/auth/two-factor/setup', send({ password }, bearer))
    const { secret } = (await setup.json()) as { secret: string }
    const code = codeFor(secret)
    const enabled = await app.request('/auth/two-factor/enable', send({ code, password }, bearer))
    expect(enabled.status).toBe(200)
    expect((await app.request('/account', { headers: bearer })).status).toBe(200)
  })
})
```

## examples/brace-auth/auth.ts

```ts
// brace-auth's configuration, a function of the database. It imports nothing from Hino, so the
// tool that makes the tables or a script can use it too.
import type { DatabaseSync } from 'node:sqlite'
import { createTables } from 'brace-auth'
import { createAuth } from 'brace-auth/hono'

export interface User {
  id: string
  email: string
  role: string
}

export const makeAuth = async (db: DatabaseSync, { twoFactorRequired = false } = {}) => {
  db.exec('PRAGMA foreign_keys = ON')
  await createTables(db)
  // A column of the application's own, added once.
  const columns = db.prepare('PRAGMA table_info(users)').all()
  if (!columns.some((column) => column.name === 'role')) {
    db.exec("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'member'")
  }
  return createAuth<User>(db, {
    issuer: 'Hino example',
    columns: ['role'],
    // The first account, made by POST /auth/setup, is the admin. Call it right after the
    // first start: until then, whoever comes first can.
    newAccount: (how) => ({ role: how.via === 'setup' ? 'admin' : 'member' }),
    me: (user) => ({ role: user.role }),
    // The routes at /auth/api-keys, where a signed-in user makes keys.
    apiKeys: true,
    twoFactorRequired: () => twoFactorRequired,
  })
}

export type Auth = Awaited<ReturnType<typeof makeAuth>>
```
