# Example: auth-jwt

Sign-in with JSON Web Tokens: jwtAuth() of hinojs/auth/jwt reads the token, and the guards SignedIn and RolesGuard of hinojs/auth decide.

## examples/auth-jwt/app.ts

```ts
/**
 * Sign-in with JSON Web Tokens: `jwtAuth()` of `hinojs/auth/jwt` reads the token, and the
 * guards `SignedIn` and `RolesGuard` of `hinojs/auth` decide.
 *
 * Guides: docs/auth.md, docs/guards.md
 *
 * Not like Nest: no Passport, no `JwtModule`, no `AuthGuard('jwt')`, no strategy classes.
 * The token is checked with Hono's own `verify()`, when a guard asks and not in middleware,
 * so a public route costs nothing. The login route signs the token with Hono's `sign()`:
 * Hino issues no tokens and stores no users.
 */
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
  UnauthorizedException,
} from 'hinojs'
import { callerKey, RolesGuard, SignedIn } from 'hinojs/auth'
import { jwtAuth } from 'hinojs/auth/jwt'
import type { Context } from 'hono'
import { sign } from 'hono/jwt'
import { z } from 'zod'

export const Env = createConfig(z.object({ JWT_SECRET: z.string().min(16) }), { name: 'environment' })

interface Claims {
  sub: string
  role: 'admin' | 'member'
  exp: number
}

// What a handler reads the caller with. The caller is the token's payload.
export const Caller = callerKey<Claims>()

const login = { body: z.object({ email: z.email(), password: z.string() }) }

@Controller()
export class AccountController {
  private env = inject(Env)

  @Public()
  @Post('login', login)
  async login({ body }: Input<typeof login>) {
    // A real application checks a password hash here, and takes the role from its users.
    if (body.password !== 'correct horse') throw new UnauthorizedException('Wrong email or password')
    const role = body.email.startsWith('admin@') ? 'admin' : 'member'
    const claims: Claims = { sub: body.email, role, exp: Math.floor(Date.now() / 1000) + 3600 }
    return { token: await sign({ ...claims }, this.env.JWT_SECRET, 'HS256') }
  }

  @Get('me')
  me(_input: Input, c: Context) {
    const { sub, role } = Caller.get(c)
    return { email: sub, role }
  }

  @Roles('admin')
  @Get('audit')
  audit() {
    return { entries: [] }
  }
}

export const options = {
  controllers: [AccountController],
  plugins: [
    jwtAuth<Claims>({
      // A function, so that the secret comes from the checked configuration and not from a global.
      secret: () => inject(Env).JWT_SECRET,
      alg: 'HS256',
      // Which roles a caller has. RolesGuard compares them with @Roles().
      roles: (claims) => [claims.role],
    }),
  ],
  // For every route that is not @Public(), in this order.
  guards: [SignedIn, RolesGuard],
  requireGuards: true,
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/auth-jwt/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/auth-jwt/app.test.ts

```ts
import { signedInAs } from 'hinojs/auth'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Env, options } from './app.js'

// The configuration is a provider like any other, so a test replaces it.
const build = () =>
  createTestApp({
    ...options,
    overrides: [{ provide: Env, useValue: { JWT_SECRET: 'a-secret-for-tests-only' } }],
  })

const signIn = (password: string) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ email: 'ada@example.com', password }),
})

test('a token from /login opens the guarded route', async () => {
  const app = await build()

  const wrong = await app.request('/login', signIn('nope'))
  expect(wrong.status).toBe(401)

  const { token } = (await (await app.request('/login', signIn('correct horse'))).json()) as { token: string }
  const me = await app.request('/me', { headers: { authorization: `Bearer ${token}` } })
  expect(await me.json()).toEqual({ email: 'ada@example.com', role: 'member' })
})

test('no token and a bad token are both refused', async () => {
  const app = await build()

  const none = await app.request('/me')
  expect(none.status).toBe(401)
  expect(await none.json()).toMatchObject({ title: 'Unauthorized', detail: 'Sign in first' })

  const forged = await app.request('/me', { headers: { authorization: 'Bearer not.a.token' } })
  expect(forged.status).toBe(401)
})

test('@Roles() is checked against the role in the token', async () => {
  const app = await build()
  const tokenFor = async (email: string) => {
    const response = await app.request('/login', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ email, password: 'correct horse' }),
    })
    return ((await response.json()) as { token: string }).token
  }

  const member = await app.request('/audit', {
    headers: { authorization: `Bearer ${await tokenFor('ada@example.com')}` },
  })
  expect(member.status).toBe(403)
  const admin = await app.request('/audit', {
    headers: { authorization: `Bearer ${await tokenFor('admin@example.com')}` },
  })
  expect(admin.status).toBe(200)
})

// A test that is not about tokens puts a caller in the authenticator's place and signs nothing.
test('signedInAs() is a caller without a token', async () => {
  const app = await createTestApp({
    ...options,
    overrides: [
      { provide: Env, useValue: { JWT_SECRET: 'a-secret-for-tests-only' } },
      signedInAs({ sub: 'eve@example.com', role: 'admin', exp: 0 }),
    ],
  })

  expect(await (await app.request('/me')).json()).toEqual({ email: 'eve@example.com', role: 'admin' })
  expect((await app.request('/audit')).status).toBe(200)
})
```
