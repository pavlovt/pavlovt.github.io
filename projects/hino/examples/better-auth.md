# Example: better-auth

Sign-in with better-auth, as a small project: accounts, a user's own notes and an admin area. better-auth keeps the users, passwords and sessions and serves the sign-in routes; Hino's guards, @Public() and @Roles() decide who reaches a handler.

## examples/better-auth/app.ts

```ts
/**
 * Sign-in with better-auth, as a small project: accounts, a user's own notes and an admin
 * area. better-auth keeps the users, passwords and sessions and serves the sign-in routes;
 * Hino's guards, `@Public()` and `@Roles()` decide who reaches a handler.
 *
 * Guides: docs/better-auth.md, docs/auth.md, docs/repositories.md. The files: README.md.
 *
 * Not like Nest: no Passport, no strategy class, no `AuthModule.forRoot()` and no
 * `@Session()` parameter. `betterAuthPlugin()` of `hinojs/better-auth` serves better-auth's
 * routes and reads the session for the guards of `hinojs/auth`. better-auth's configuration
 * stays a plain `betterAuth()` call, in auth.ts.
 */
import { type AppOptions, Controller, createApp, Get, type Input, inject, Public } from 'hinojs'
import { Auth, RolesGuard, SignedIn } from 'hinojs/auth'
import { betterAuthPlugin } from 'hinojs/better-auth'
import { databaseErrors } from 'hinojs/drizzle'
import type { Context } from 'hono'
import { z } from 'zod'
import { AdminController, User } from './admin.js'
import { makeAuth } from './auth.js'
import { Env } from './config.js'
import { Database } from './database.js'
import { NoteController } from './notes.js'
import { Session } from './session.js'

const status = { response: z.object({ signedIn: z.boolean(), name: z.string().optional() }) }
const me = { response: User }

@Controller()
export class AccountController {
  private auth = inject(Auth)

  // No guard runs for a public route, so the handler asks for the session itself.
  @Public()
  @Get('status', status)
  async status(_input: Input<typeof status>, c: Context) {
    const session = await this.auth.find(c, Session)
    return { signedIn: session !== undefined, name: session?.user.name }
  }

  // The guard has run: the session is there, and it has a type.
  @Get('me', me)
  me(_input: Input<typeof me>, c: Context) {
    return Session.get(c).user
  }
}

export const options = {
  controllers: [AccountController, NoteController, AdminController],
  plugins: [
    // Sign-up, sign-in and sign-out are better-auth's own routes, under /api/auth. The plugin
    // serves them, and reads the session when a guard asks.
    betterAuthPlugin({
      // At boot, so the database and the secret come from providers.
      auth: () => {
        const env = inject(Env)
        return makeAuth(inject(Database).db, { secret: env.BETTER_AUTH_SECRET, url: env.BETTER_AUTH_URL })
      },
      // better-auth's routes take small JSON bodies. The default is 1 MB.
      bodyLimit: 100_000,
    }),
  ],
  // For every route that is not @Public(), in this order. SignedIn answers 401 without a
  // session, and RolesGuard checks @Roles() against `user.role`.
  guards: [SignedIn, RolesGuard],
  // Boot fails if a route has neither a guard nor @Public().
  requireGuards: true,
  health: true,
  mapError: databaseErrors(),
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/better-auth/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

// DATABASE_URL, BETTER_AUTH_SECRET and BETTER_AUTH_URL must be set, and `drizzle-kit migrate`
// must have run: see README.md.
await listen(await buildApp(), { port: 3000 })
```

## examples/better-auth/app.test.ts

```ts
import { fileURLToPath } from 'node:url'
import { eq } from 'drizzle-orm'
import type { App } from 'hinojs'
import { signedInAs } from 'hinojs/auth'
import { memoryDatabase } from 'hinojs/drizzle'
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { options } from './app.js'
import { Env } from './config.js'
import { Database } from './database.js'
import { session, user } from './schema.js'

// The real better-auth, on PostgreSQL in memory (PGlite) with the committed migrations
// applied. So a test signs up and signs in as a client does, and needs no server.
const url = 'http://localhost:3000'
const env = {
  DATABASE_URL: 'postgres://localhost/unused',
  BETTER_AUTH_SECRET: 'a-secret-for-tests-only-0123456789abcdef',
  BETTER_AUTH_URL: url,
}
const migrations = fileURLToPath(new URL('./migrations', import.meta.url))
const testApp = async () =>
  createTestApp({
    ...options,
    overrides: [await memoryDatabase(Database, { migrations }), { provide: Env, useValue: env }],
  })

// better-auth refuses a POST from another origin, so a request names the application's own.
const post = (body: unknown, headers: Record<string, string> = {}) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json', origin: url, ...headers },
  body: JSON.stringify(body),
})
const password = 'correct horse battery'

/** Signs a user up through better-auth's route. Returns the headers a client would send next. */
async function signUp(app: App, name: string) {
  const response = await app.request(
    '/api/auth/sign-up/email',
    post({ name, email: `${name}@example.com`, password }),
  )
  expect(response.status).toBe(200)
  const body = (await response.json()) as { user: { id: string } }
  return {
    id: body.user.id,
    cookie: { cookie: cookiesOf(response) },
    bearer: { authorization: `Bearer ${response.headers.get('set-auth-token')}` },
  }
}
const cookiesOf = (response: Response) =>
  response.headers
    .getSetCookie()
    .map((cookie) => cookie.split(';')[0])
    .join('; ')

test('sign-up, sign-in and sign-out are better-auth routes, and a session opens a guarded route', async () => {
  const app = await testApp()

  const none = await app.request('/me')
  expect(none.status).toBe(401)
  expect(await none.json()).toMatchObject({ title: 'Unauthorized', detail: 'Sign in first' })

  const ana = await signUp(app, 'ana')
  const me = await app.request('/me', { headers: ana.cookie })
  // The response schema lets these five fields out, and nothing else of the user.
  expect(await me.json()).toEqual({
    id: ana.id,
    email: 'ana@example.com',
    name: 'ana',
    role: 'user',
    banned: false,
  })

  // better-auth answers for its own routes, in its own format.
  const wrong = await app.request(
    '/api/auth/sign-in/email',
    post({ email: 'ana@example.com', password: 'not this one' }),
  )
  expect(wrong.status).toBe(401)
  expect(await wrong.json()).toMatchObject({ code: 'INVALID_EMAIL_OR_PASSWORD' })

  const signIn = await app.request('/api/auth/sign-in/email', post({ email: 'ana@example.com', password }))
  const again = { cookie: cookiesOf(signIn) }
  expect((await app.request('/me', { headers: again })).status).toBe(200)

  expect((await app.request('/api/auth/sign-out', post({}, again))).status).toBe(200)
  expect((await app.request('/me', { headers: again })).status).toBe(401)
  await app.close()
})

test('a public route runs no guard and asks for the session itself', async () => {
  const app = await testApp()
  const ana = await signUp(app, 'ana')

  expect(await (await app.request('/status')).json()).toEqual({ signedIn: false })
  expect(await (await app.request('/status', { headers: ana.cookie })).json()).toEqual({
    signedIn: true,
    name: 'ana',
  })
  await app.close()
})

test('a client without cookies sends the token in Authorization', async () => {
  const app = await testApp()
  const ana = await signUp(app, 'ana')

  const me = await app.request('/me', { headers: ana.bearer })
  expect(await me.json()).toMatchObject({ email: 'ana@example.com' })
  expect((await app.request('/me', { headers: { authorization: 'Bearer made-up' } })).status).toBe(401)
  await app.close()
})

test('notes belong to the user of the session', async () => {
  const app = await testApp()
  const ana = await signUp(app, 'ana')
  const bo = await signUp(app, 'bo')

  const created = await app.request('/notes', post({ text: 'Buy milk' }, ana.cookie))
  expect(created.status).toBe(201)
  expect(await created.json()).toMatchObject({ id: 1, text: 'Buy milk' })
  await app.request('/notes', post({ text: 'Call Bo' }, ana.cookie))

  const mine = (await (await app.request('/notes', { headers: ana.cookie })).json()) as { text: string }[]
  expect(mine.map((note) => note.text)).toEqual(['Call Bo', 'Buy milk'])
  expect(JSON.stringify(mine)).not.toContain('userId')

  // Bo sees nothing of Ana's and cannot delete it; to Bo the note does not exist.
  expect(await (await app.request('/notes', { headers: bo.cookie })).json()).toEqual([])
  expect((await app.request('/notes/1', { method: 'DELETE', headers: bo.cookie })).status).toBe(404)
  expect((await app.request('/notes/1', { method: 'DELETE', headers: ana.cookie })).status).toBe(204)
  expect((await app.request('/notes', post({ text: 7 }, ana.cookie))).status).toBe(400)
  await app.close()
})

test('@Roles reads the role that better-auth keeps, and an admin can ban a user', async () => {
  const app = await testApp()
  const ana = await signUp(app, 'ana')
  const bo = await signUp(app, 'bo')
  await app.request('/notes', post({ text: 'Buy milk' }, bo.cookie))

  // A new user is a member: signed in, and not allowed.
  expect((await app.request('/admin/users', { headers: ana.cookie })).status).toBe(403)
  expect((await app.request('/admin/users')).status).toBe(401)

  // The first admin is made in the database. After that, an admin makes the others.
  await app.get(Database).db.update(user).set({ role: 'admin' }).where(eq(user.id, ana.id))

  const users = await app.request('/admin/users', { headers: ana.cookie })
  expect(await users.json()).toEqual([
    { id: ana.id, email: 'ana@example.com', name: 'ana', role: 'admin', banned: false, notes: 0 },
    { id: bo.id, email: 'bo@example.com', name: 'bo', role: 'user', banned: false, notes: 1 },
  ])

  // A ban ends the user's sessions: Bo's cookie is worth nothing from here on.
  expect((await app.request(`/admin/users/${bo.id}/ban`, post({}, ana.cookie))).status).toBe(204)
  expect((await app.request('/me', { headers: bo.cookie })).status).toBe(401)

  // What better-auth refuses inside a handler is a problem document, with its code.
  const unknown = await app.request('/admin/users/nobody/ban', post({}, ana.cookie))
  expect(unknown.status).toBe(404)
  expect(unknown.headers.get('content-type')).toContain('application/problem+json')
  expect(await unknown.json()).toMatchObject({ title: 'Not Found', code: 'USER_NOT_FOUND' })
  await app.close()
})

test('a session that better-auth extends sends its new cookie with the response', async () => {
  const app = await testApp()
  const ana = await signUp(app, 'ana')

  const fresh = await app.request('/me', { headers: ana.cookie })
  expect(fresh.headers.getSetCookie()).toEqual([])

  // A session lasts a week and is extended once a day. One that ends in an hour is due.
  const soon = new Date(Date.now() + 60 * 60 * 1000)
  await app.get(Database).db.update(session).set({ expiresAt: soon }).where(eq(session.userId, ana.id))

  const extended = await app.request('/me', { headers: ana.cookie })
  expect(extended.status).toBe(200)
  expect(extended.headers.getSetCookie().join()).toMatch(/better-auth\.session_token=.+Max-Age=604800/)
  await app.close()
})

test("better-auth's routes get a body limit, which it does not have itself", async () => {
  const app = await testApp()
  const large = await app.request(
    '/api/auth/sign-in/email',
    post({ email: 'ana@example.com', password: 'x'.repeat(200_000) }),
  )
  expect(large.status).toBe(413)
  await app.close()
})

test('without the secret the boot stops', async () => {
  vi.stubEnv('BETTER_AUTH_SECRET', undefined)
  await expect(createTestApp(options)).rejects.toThrow(/BETTER_AUTH_SECRET/)
  vi.unstubAllEnvs()
})

// A test that is not about sign-in puts a session in the place of the read. The fields are
// the ones the routes use; better-auth is not asked.
test('signedInAs() is a session without a sign-up', async () => {
  const eve = { user: { id: 'eve', email: 'eve@example.com', name: 'eve', role: 'user', banned: false } }
  const app = await createTestApp({
    ...options,
    overrides: [
      await memoryDatabase(Database, { migrations }),
      { provide: Env, useValue: env },
      signedInAs(eve),
    ],
  })

  expect(await (await app.request('/me')).json()).toEqual(eve.user)
  expect(await (await app.request('/notes')).json()).toEqual([])
  expect((await app.request('/admin/users')).status).toBe(403)
  await app.close()
})
```

## examples/better-auth/admin.ts

```ts
// For admins only. The routes call better-auth's own endpoints, as the caller.
import { createSelectSchema } from 'drizzle-orm/zod'
import { Controller, Get, HttpCode, type Input, inject, Post, Roles } from 'hinojs'
import type { Context } from 'hono'
import { z } from 'zod'
import { NoteService } from './notes.js'
import { user } from './schema.js'
import { BetterAuth } from './session.js'

// The response schema is the list of what leaves the server: no session, no ban reason.
export const User = createSelectSchema(user).pick({
  id: true,
  email: true,
  name: true,
  role: true,
  banned: true,
})
const listUsers = { response: z.array(User.extend({ notes: z.number() })) }
const ban = { params: z.object({ id: z.string() }) }

@Controller('admin')
@Roles('admin') // every route of this controller; RolesGuard reads it
export class AdminController {
  private auth = inject(BetterAuth)
  private notes = inject(NoteService)

  @Get('users', listUsers)
  async users(_input: Input<typeof listUsers>, c: Context) {
    // The request's headers go along, so better-auth knows the caller and checks it again.
    const { users } = await this.auth.api.listUsers({
      query: { sortBy: 'email' },
      headers: c.req.raw.headers,
    })
    return Promise.all(
      users.map(async (user) => ({ ...user, notes: await this.notes.count({ userId: user.id }) })),
    )
  }

  // better-auth ends the user's sessions too. An id it does not know is an APIError, which
  // the plugin turns into the response: no `try` here.
  @Post('users/:id/ban', ban)
  @HttpCode(204)
  async ban({ params }: Input<typeof ban>, c: Context) {
    await this.auth.api.banUser({ body: { userId: params.id }, headers: c.req.raw.headers })
  }
}
```

## examples/better-auth/auth-schema.ts

```ts
import { defineRelationsPart } from "drizzle-orm";
import { pgTable, text, timestamp, boolean, index } from "drizzle-orm/pg-core";

export const user = pgTable("user", {
					id: text('id').primaryKey(),
					name: text('name').notNull(),
 email: text('email').notNull().unique(),
 emailVerified: boolean('email_verified').default(false).notNull(),
 image: text('image'),
 createdAt: timestamp('created_at').defaultNow().notNull(),
 updatedAt: timestamp('updated_at').defaultNow().$onUpdate(() => /* @__PURE__ */ new Date()).notNull(),
 role: text('role'),
 banned: boolean('banned').default(false),
 banReason: text('ban_reason'),
 banExpires: timestamp('ban_expires')
					});

export const session = pgTable("session", {
					id: text('id').primaryKey(),
					expiresAt: timestamp('expires_at').notNull(),
 token: text('token').notNull().unique(),
 createdAt: timestamp('created_at').defaultNow().notNull(),
 updatedAt: timestamp('updated_at').$onUpdate(() => /* @__PURE__ */ new Date()).notNull(),
 ipAddress: text('ip_address'),
 userAgent: text('user_agent'),
 userId: text('user_id').notNull().references(()=> user.id, { onDelete: 'cascade' }),
 impersonatedBy: text('impersonated_by')
					}, (table) => [
  index("session_userId_idx").on(table.userId),
]);

export const account = pgTable("account", {
					id: text('id').primaryKey(),
					accountId: text('account_id').notNull(),
 providerId: text('provider_id').notNull(),
 userId: text('user_id').notNull().references(()=> user.id, { onDelete: 'cascade' }),
 accessToken: text('access_token'),
 refreshToken: text('refresh_token'),
 idToken: text('id_token'),
 accessTokenExpiresAt: timestamp('access_token_expires_at'),
 refreshTokenExpiresAt: timestamp('refresh_token_expires_at'),
 scope: text('scope'),
 password: text('password'),
 createdAt: timestamp('created_at').defaultNow().notNull(),
 updatedAt: timestamp('updated_at').$onUpdate(() => /* @__PURE__ */ new Date()).notNull()
					}, (table) => [
  index("account_userId_idx").on(table.userId),
]);

export const verification = pgTable("verification", {
					id: text('id').primaryKey(),
					identifier: text('identifier').notNull(),
 value: text('value').notNull(),
 expiresAt: timestamp('expires_at').notNull(),
 createdAt: timestamp('created_at').defaultNow().notNull(),
 updatedAt: timestamp('updated_at').defaultNow().$onUpdate(() => /* @__PURE__ */ new Date()).notNull()
					}, (table) => [
  index("verification_identifier_idx").on(table.identifier),
]);


export const authRelations = defineRelationsPart({ user, session, account, verification }, (r) => ({
  user: {
    sessions: r.many.session({
      from: r.user.id,
      to: r.session.userId,
    }),
    accounts: r.many.account({
      from: r.user.id,
      to: r.account.userId,
    })
  },
  session: {
    user: r.one.user({
      from: r.session.userId,
      to: r.user.id,
    })
  },
  account: {
    user: r.one.user({
      from: r.account.userId,
      to: r.user.id,
    })
  }
}));
```

## examples/better-auth/auth.config.ts

```ts
// Read by better-auth's CLI only (`auth generate`), never by the application. It needs the
// configuration to know which tables the plugins add, and it does not connect.
import { drizzle } from 'drizzle-orm/node-postgres'
import { makeAuth } from './auth.js'

export const auth = makeAuth(drizzle('postgres://localhost/unused'), {
  secret: 'for-the-command-line-only-never-used',
  url: 'http://localhost:3000',
})
```

## examples/better-auth/auth.ts

```ts
// better-auth's configuration, and nothing from Hino. better-auth's CLI loads this file by
// itself to write auth-schema.ts, so it must not import hino or a class with decorators.
import { drizzleAdapter } from '@better-auth/drizzle-adapter/relations-v2'
import { betterAuth } from 'better-auth'
import { admin, bearer } from 'better-auth/plugins'

export interface AuthEnv {
  secret: string
  url: string
}

// A function of the database, because the database is a provider: the plugin in app.ts calls
// this at boot. The adapter reads the tables from the database's `relations`, so it takes no schema.
export const makeAuth = (db: Parameters<typeof drizzleAdapter>[0], env: AuthEnv) =>
  betterAuth({
    baseURL: env.url,
    secret: env.secret,
    database: drizzleAdapter(db, { provider: 'pg' }),
    // The session and its user in one query. It needs the relation `session.user`.
    advanced: { database: { joins: true } },
    emailAndPassword: { enabled: true },
    plugins: [
      admin(), // `user.role`, which @Roles() reads, and the endpoints to ban a user
      bearer(), // a client without cookies sends the token in `Authorization`
    ],
  })

export type AuthInstance = ReturnType<typeof makeAuth>
```

## examples/better-auth/config.ts

```ts
// The environment, checked at boot: a missing or short value stops the application there.
import { createConfig } from 'hinojs'
import { z } from 'zod'

export const Env = createConfig(
  z.object({
    DATABASE_URL: z.url(),
    // better-auth signs its cookies with this. `openssl rand -base64 32` makes one.
    BETTER_AUTH_SECRET: z.string().min(32),
    // Where the application is reached. better-auth trusts requests from this origin only.
    BETTER_AUTH_URL: z.url(),
  }),
  { name: 'environment' },
)
```

## examples/better-auth/database.ts

```ts
// One call makes the `Database` provider and the `Repository` base class. better-auth gets
// the same connection: see session.ts.
import { drizzle } from 'drizzle-orm/node-postgres'
import { inject } from 'hinojs'
import { defineDatabase } from 'hinojs/drizzle'
import { Env } from './config.js'
import { relations } from './schema.js'

export const { Database, Repository } = defineDatabase(relations, () =>
  drizzle(inject(Env).DATABASE_URL, { relations }),
)
```

## examples/better-auth/drizzle.config.ts

```ts
// Read by Drizzle Kit only (`drizzle-kit generate`, `migrate`, `check`, `studio`), never by
// the application. Run Drizzle Kit from this folder.
import { defineConfig } from 'drizzle-kit'

export default defineConfig({
  dialect: 'postgresql',
  schema: './schema.ts',
  out: './migrations',
  dbCredentials: { url: process.env.DATABASE_URL! },
})
```

## examples/better-auth/notes.ts

```ts
// What the application is for: a signed-in user's own notes.
import { createInsertSchema, createSelectSchema } from 'drizzle-orm/zod'
import {
  Controller,
  Delete,
  Get,
  HttpCode,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
} from 'hinojs'
import type { Context } from 'hono'
import { z } from 'zod'
import { Repository } from './database.js'
import { notes } from './schema.js'
import { Session } from './session.js'

const Note = createSelectSchema(notes).omit({ userId: true })
const list = { response: z.array(Note) }
const add = { body: createInsertSchema(notes).pick({ text: true }), response: Note }
const remove = { params: z.object({ id: z.coerce.number().int().positive() }) }

@Injectable()
export class NoteService extends Repository('notes') {
  of(userId: string) {
    return this.findMany({ where: { userId }, orderBy: { id: 'desc' } })
  }

  // Another user's note is "not found", and not "forbidden": its id says nothing to a stranger.
  async removeOwn(id: number, userId: string) {
    if (!(await this.exists({ id, userId }))) throw new NotFoundException(`No note with id ${id}`)
    await this.delete(id)
  }
}

// No @UseGuards() here: the app's `guards` protect every route that is not @Public().
@Controller('notes')
export class NoteController {
  private notes = inject(NoteService)

  @Get('', list)
  list(_input: Input<typeof list>, c: Context) {
    return this.notes.of(Session.get(c).user.id)
  }

  @Post('', add)
  add({ body }: Input<typeof add>, c: Context) {
    // The owner is the session's user, never a field of the request.
    return this.notes.insert({ userId: Session.get(c).user.id, text: body.text })
  }

  @Delete(':id', remove)
  @HttpCode(204)
  async remove({ params }: Input<typeof remove>, c: Context) {
    await this.notes.removeOwn(params.id, Session.get(c).user.id)
  }
}
```

## examples/better-auth/schema.ts

```ts
// The application's own tables, and the relations of all the tables. better-auth's four
// tables are in auth-schema.ts, which its CLI writes. Drizzle Kit loads this file by itself to
// write migrations, so it must not import hino, a service or a path alias.
import { defineRelations } from 'drizzle-orm'
import { index, integer, pgTable, text, timestamp } from 'drizzle-orm/pg-core'
import { account, authRelations, session, user, verification } from './auth-schema.js'

export { account, session, user, verification }

export const notes = pgTable(
  'notes',
  {
    id: integer().primaryKey().generatedAlwaysAsIdentity(),
    // better-auth makes a user's id, and it is text.
    userId: text('user_id')
      .notNull()
      .references(() => user.id, { onDelete: 'cascade' }),
    text: text().notNull(),
    createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  },
  (table) => [index('notes_user_id_idx').on(table.userId)],
)

// The application's relations first, then better-auth's part, which has `session.user`: the
// relation it needs to read a session and its user in one query.
export const relations = {
  ...defineRelations({ user, session, account, verification, notes }, (r) => ({
    notes: { author: r.one.user({ from: r.notes.userId, to: r.user.id }) },
  })),
  ...authRelations,
}
```

## examples/better-auth/session.ts

```ts
// The two names that the application's code uses of better-auth, with the types of this
// application's instance. The plugin itself is listed in app.ts.
import { betterAuthToken, sessionKey } from 'hinojs/better-auth'
import type { AuthInstance } from './auth.js'

/**
 * `{ user, session }`, with the fields that better-auth's plugins add, such as `user.role`.
 * The guard `SignedIn` reads it, and a handler gets it with `Session.get(c)`.
 */
export const Session = sessionKey<AuthInstance>()

/** The instance, for a service that calls better-auth's own endpoints: `inject(BetterAuth).api`. */
export const BetterAuth = betterAuthToken<AuthInstance>()
```
