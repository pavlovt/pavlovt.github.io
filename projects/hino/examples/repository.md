# Example: repository

Repositories with hinojs/drizzle: insert, find and paginate without writing them per table, one transaction across services, an event after commit, a version so that two edits cannot undo each other, and each note only for its owner.

## examples/repository/app.ts

```ts
/**
 * Repositories with hinojs/drizzle: insert, find and paginate without writing them per table,
 * one transaction across services, an event after commit, a version so that two edits cannot
 * undo each other, and each note only for its owner.
 *
 * A note belongs to who wrote it: every read and write of one has the caller in its `where`,
 * so a note of somebody else is a 404, the same as one that does not exist.
 *
 * Guide: docs/repositories.md. The same app without the layer: examples/drizzle.
 *
 * Not like Nest: no `TypeOrmModule.forFeature([User])`, no `@InjectRepository(User)` and no
 * `Repository<User>` in a constructor. The base class comes from `defineDatabase()` in
 * database.ts, and nothing is registered for a table.
 */
import { randomBytes, scryptSync, timingSafeEqual } from 'node:crypto'
import { createInsertSchema, createSelectSchema } from 'drizzle-orm/zod'
import {
  type AppOptions,
  Controller,
  createApp,
  createConfig,
  Get,
  HttpCode,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Patch,
  Post,
  Public,
  UnauthorizedException,
} from 'hinojs'
import { callerKey, SignedIn } from 'hinojs/auth'
import { jwtAuth } from 'hinojs/auth/jwt'
import { databaseErrors } from 'hinojs/drizzle'
import { pageNumberQuery, pageOf, pageQuery, pagesOf } from 'hinojs/drizzle/zod'
import { createEvent, EventBus, events, OnEvent } from 'hinojs/events'
import type { Context } from 'hono'
import { sign } from 'hono/jwt'
import { z } from 'zod'
import { Repository } from './database.js'
import { notes, users } from './schema.js'

const User = createSelectSchema(users).omit({ passwordHash: true })
const Note = createSelectSchema(notes)
const byId = z.object({ id: z.coerce.number().int().positive() })

const register = {
  body: createInsertSchema(users)
    .pick({ email: true, name: true })
    .extend({ password: z.string().min(8) }),
  response: User,
}
// A page as a contract: `?limit=20&cursor=...` in, `{ items, nextCursor }` out.
// 20 to a page unless the client asks, and never more than 50.
const listNotes = { query: pageQuery({ default: 20, max: 50 }), response: pageOf(Note) }
// Numbered pages, for a screen that jumps to page 7: `?page=2&limit=20` in, a `total` out.
const numberedNotes = { query: pageNumberQuery(), response: pagesOf(Note) }
const getMe = { response: User.extend({ notes: z.array(Note) }) }
const login = { body: z.object({ email: z.email(), password: z.string() }) }
const addNote = { body: createInsertSchema(notes).pick({ text: true }), response: Note }
// An edit says which version of the note it read. If someone else changed it since, it is a 409.
const editNote = {
  params: byId,
  body: z.object({ text: z.string().min(1), version: z.number().int() }),
  response: Note,
}

export const UserRegistered = createEvent<{ id: number; email: string }>('user.registered')

function hash(password: string) {
  const salt = randomBytes(16).toString('hex')
  return `${salt}:${scryptSync(password, salt, 32).toString('hex')}`
}

function matches(password: string, stored: string) {
  const [salt, key] = stored.split(':')
  const expected = Buffer.from(key ?? '', 'hex')
  return expected.length === 32 && timingSafeEqual(scryptSync(password, salt ?? '', 32), expected)
}

// No default: a secret that is written in the code is known to everyone who reads it.
export const AuthEnv = createConfig(z.object({ JWT_SECRET: z.string().min(32) }), { name: 'environment' })

interface Claims {
  sub: string
  exp: number
}

export const Caller = callerKey<Claims>()
// The id of the signed-in user. It comes from the signed token, never from the request.
const callerId = (c: Context) => Number(Caller.get(c).sub)

// Everything a service of one table needs is inherited. Add methods only for what is its own.
@Injectable()
export class NoteService extends Repository('notes', { version: 'version' }) {
  // Changes the note only while it still has the version that the caller read. A note that
  // someone else changed first throws a StaleRowError, which `databaseErrors()` makes a 409.
  async edit(userId: number, id: number, text: string, version: number) {
    // The owner is in the `where`, and a note never changes hands.
    await this.findOrThrow({ where: { id, userId } })
    const note = await this.update(id, { text }, { version })
    if (!note) throw new NotFoundException('No such note')
    return note
  }
}

@Injectable()
export class UserService extends Repository('users') {
  private notes = inject(NoteService)
  private bus = inject(EventBus)

  // One transaction for both tables: NoteService takes part without a `tx` argument.
  register({ password, ...input }: { email: string; name: string; password: string }) {
    return this.transaction(async () => {
      const user = await this.insert({ ...input, passwordHash: hash(password) })
      await this.notes.insert({ userId: user.id, text: `Welcome, ${user.name}` })
      // Not now: a listener must not hear of a user that is rolled back a moment later.
      this.afterCommit(() => this.bus.emit(UserRegistered, { id: user.id, email: user.email }))
      return user
    })
  }

  async byPassword(email: string, password: string) {
    const [user] = await this.findMany({ where: { email }, limit: 1 })
    return user && matches(password, user.passwordHash) ? user : undefined
  }

  // Drizzle's own query options, and a 404 when there is no such row.
  withNotes(id: number) {
    return this.findOrThrow({ where: { id }, with: { notes: true } })
  }
}

@Injectable()
export class Mailer {
  readonly sent: string[] = []

  @OnEvent(UserRegistered)
  welcome({ email }: { email: string }) {
    this.sent.push(email)
  }
}

@Controller('users')
export class UserController {
  private users = inject(UserService)
  private env = inject(AuthEnv)

  @Public()
  @Post('', register)
  register({ body }: Input<typeof register>) {
    return this.users.register(body) // the row has passwordHash; the response schema removes it
  }

  @Public()
  @Post('login', login)
  @HttpCode(200)
  async login({ body }: Input<typeof login>) {
    const user = await this.users.byPassword(body.email, body.password)
    if (!user) throw new UnauthorizedException('Wrong email or password')
    const exp = Math.floor(Date.now() / 1000) + 3600
    return { token: await sign({ sub: String(user.id), exp }, this.env.JWT_SECRET, 'HS256') }
  }

  // Not `/users/:id`: who may read a user is that user, so there is no id to ask with.
  @Get('me', getMe)
  me(_input: Input, c: Context) {
    return this.users.withNotes(callerId(c))
  }
}

@Controller('notes')
export class NoteController {
  private notes = inject(NoteService)

  @Get('', listNotes)
  list({ query }: Input<typeof listNotes>, c: Context) {
    return this.notes.paginate({ ...query, where: { userId: callerId(c) }, orderBy: 'id' })
  }

  @Get('numbered', numberedNotes)
  numbered({ query }: Input<typeof numberedNotes>, c: Context) {
    return this.notes.paginateByOffset({ ...query, where: { userId: callerId(c) }, orderBy: 'id' })
  }

  @Post('', addNote)
  add({ body }: Input<typeof addNote>, c: Context) {
    return this.notes.insert({ userId: callerId(c), text: body.text })
  }

  @Patch(':id', editNote)
  edit({ params, body }: Input<typeof editNote>, c: Context) {
    return this.notes.edit(callerId(c), params.id, body.text, body.version)
  }
}

export const options = {
  controllers: [UserController, NoteController],
  providers: [Mailer],
  plugins: [events(), jwtAuth<Claims>({ secret: () => inject(AuthEnv).JWT_SECRET, alg: 'HS256' })],
  guards: [SignedIn],
  requireGuards: true,
  health: true,
  // What the database refuses becomes an HTTP error here, once. A unique or foreign-key
  // violation is a 409 that names nothing; a constraint gets its own error by its name.
  mapError: databaseErrors({
    users_email_unique: 'That email is already registered',
    // A token of a user who was deleted since.
    notes_user_id_users_id_fkey: () => new UnauthorizedException('No such user'),
  }),
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/repository/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

// DATABASE_URL must be set, and `drizzle-kit migrate` must have run: see README.md.
await listen(await buildApp(), { port: 3000 })
```

## examples/repository/app.test.ts

```ts
import { fileURLToPath } from 'node:url'
import { InvalidCursorError, memoryDatabase, StaleRowError } from 'hinojs/drizzle'
import { assertNoRow, assertRow, factory } from 'hinojs/drizzle/factory'
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { AuthEnv, Mailer, NoteService, options, UserService } from './app.js'
import { Database } from './database.js'
import { users } from './schema.js'

// PostgreSQL in memory (PGlite) in the place of the real connection, with the committed
// migrations applied. Every app built with it starts with an empty database.
const migrations = fileURLToPath(new URL('./migrations', import.meta.url))
const secret = { provide: AuthEnv, useValue: { JWT_SECRET: 'a secret for tests only, 32 chars' } }
const testApp = async () =>
  createTestApp({ ...options, overrides: [secret, await memoryDatabase(Database, { migrations })] })

const post = (body: unknown) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify(body),
})
const person = (name: string) => ({ email: `${name}@example.com`, name, password: 'correct horse' })

/** Registers a user and signs in: what to send with a request of theirs. */
async function signedIn(app: Awaited<ReturnType<typeof testApp>>, name: string) {
  await app.request('/users', post(person(name)))
  const { email, password } = person(name)
  const response = await app.request('/users/login', post({ email, password }))
  const { token } = (await response.json()) as { token: string }
  const authorization = `Bearer ${token}`
  return {
    get: (path: string) => app.request(path, { headers: { authorization } }),
    send: (path: string, body: unknown, method = 'POST') =>
      app.request(path, {
        ...post(body),
        method,
        headers: { authorization, 'content-type': 'application/json' },
      }),
  }
}

test('a user is stored with a first note, and the event is emitted after the commit', async () => {
  const app = await testApp()

  const created = await app.request('/users', post(person('ada')))
  expect(created.status).toBe(201)
  expect(await created.json()).toEqual({ id: 1, email: 'ada@example.com', name: 'ada' })

  const { token } = (await (
    await app.request('/users/login', post({ email: 'ada@example.com', password: 'correct horse' }))
  ).json()) as { token: string }
  const headers = { authorization: `Bearer ${token}` }
  const read = (await (await app.request('/users/me', { headers })).json()) as { notes: { text: string }[] }
  expect(read).toMatchObject({ id: 1, notes: [{ text: 'Welcome, ada' }] })
  expect(JSON.stringify(read)).not.toContain('passwordHash')
  expect(app.get(Mailer).sent).toEqual(['ada@example.com'])
  await app.close()
})

test('a refused insert rolls both tables back, emits nothing and is a 409', async () => {
  const app = await testApp()
  await app.request('/users', post(person('ada')))

  const again = await app.request('/users', post(person('ada')))
  expect(again.status).toBe(409)
  expect(await again.json()).toMatchObject({ title: 'Conflict', detail: 'That email is already registered' })

  expect(await app.get(UserService).count()).toBe(1)
  expect(await app.get(NoteService).count()).toBe(1)
  expect(app.get(Mailer).sent).toHaveLength(1)
  await app.close()
})

test('a page has a cursor for the next one, and holds only the caller', async () => {
  const app = await testApp()
  const ada = await signedIn(app, 'ada')
  await signedIn(app, 'bob')
  await ada.send('/notes', { text: 'Second' })
  await ada.send('/notes', { text: 'Third' })

  const first = (await (await ada.get('/notes?limit=2')).json()) as { items: unknown[]; nextCursor: string }
  expect(first.items).toMatchObject([{ text: 'Welcome, ada' }, { text: 'Second' }])
  const second = await (await ada.get(`/notes?limit=2&cursor=${first.nextCursor}`)).json()
  expect(second).toMatchObject({ items: [{ text: 'Third' }], nextCursor: null })
  expect(await (await ada.get('/notes/numbered?page=2&limit=2')).json()).toMatchObject({ total: 3, pages: 2 })

  expect((await ada.get('/notes?limit=1000')).status).toBe(400)
  expect((await ada.get('/notes?cursor=nonsense')).status).toBe(400)
  await app.close()
})

test('a note of somebody else does not exist, and a stranger is not let in', async () => {
  const app = await testApp()
  await signedIn(app, 'ada') // note 1
  const bob = await signedIn(app, 'bob')

  expect((await bob.send('/notes/1', { text: 'Mine now', version: 0 }, 'PATCH')).status).toBe(404)
  expect((await bob.send('/notes/99', { text: 'x', version: 0 }, 'PATCH')).status).toBe(404)
  expect((await app.get(NoteService).getById(1)).text).toBe('Welcome, ada')
  expect((await app.request('/notes')).status).toBe(401)
  expect((await app.request('/users/me')).status).toBe(401)
  const wrong = await app.request('/users/login', post({ email: 'ada@example.com', password: 'no' }))
  expect(wrong.status).toBe(401)
  await app.close()
})

test('an edit of a note that someone else changed first is a 409', async () => {
  const app = await testApp()
  const ada = await signedIn(app, 'ada')
  const edit = (text: string) => ada.send('/notes/1', { text, version: 0 }, 'PATCH')

  // Two tabs read version 0. The first edit is stored, and the note is at version 1.
  expect(await (await edit('Hello')).json()).toMatchObject({ text: 'Hello', version: 1 })
  expect((await edit('Goodbye')).status).toBe(409)
  expect((await app.get(NoteService).getById(1)).text).toBe('Hello')
  await app.close()
})

test('without DATABASE_URL the real provider stops the boot', async () => {
  vi.stubEnv('DATABASE_URL', undefined)
  await expect(createTestApp({ ...options, overrides: [secret] })).rejects.toThrow(/DATABASE_URL/)
  vi.unstubAllEnvs()
})

test('the health endpoint asks the database', async () => {
  const app = await testApp()

  expect(await (await app.request('/health')).json()).toMatchObject({ status: 'ok' })
  await app.close()
})

// Makes rows for a test: each call has a new number, and the table types what is given.
const userFactory = factory(users, (n) => ({
  email: `user${n}@example.com`,
  name: `User ${n}`,
  passwordHash: 'not a real hash',
}))

test('a factory makes rows, and assertRow reads them back', async () => {
  const app = await testApp()
  const { db } = app.get(Database)
  await userFactory.create(db, { name: 'Ana' })
  await userFactory.create(db, { name: 'Bo' })

  expect((await assertRow(db, users, { name: 'Ana' })).passwordHash).toBe('not a real hash')
  await assertNoRow(db, users, { name: 'Cy' })
})

test('a cursor that the app did not give, and an old version, are refused', async () => {
  const app = await testApp()
  await expect(
    app.get(UserService).paginate({ cursor: 'nonsense', limit: 10, orderBy: 'email' }),
  ).rejects.toThrow(InvalidCursorError)

  await app.request('/users', post(person('ada')))
  await expect(app.get(NoteService).edit(1, 1, 'Too late', 99)).rejects.toThrow(StaleRowError)
})
```

## examples/repository/database.ts

```ts
// One call makes the `Database` provider and the `Repository` base class, with the types of
// the schema bound once. `Database` has the health check, the shutdown and `transaction()`.
import { drizzle } from 'drizzle-orm/node-postgres'
import { createConfig, inject } from 'hinojs'
import { defineDatabase, queryLogger } from 'hinojs/drizzle'
import { z } from 'zod'
import { relations } from './schema.js'

export const Env = createConfig(z.object({ DATABASE_URL: z.url() }), { name: 'environment' })

// The function runs at boot, from the checked configuration: a missing DATABASE_URL stops
// the boot. The pool connects on the first query.
export const { Database, Repository } = defineDatabase(relations, () =>
  // Every query is written to the debug log of the app, without its parameters.
  drizzle(inject(Env).DATABASE_URL, { relations, logger: queryLogger() }),
)
```

## examples/repository/drizzle.config.ts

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

## examples/repository/schema.ts

```ts
// The tables, and nothing else from the application. Drizzle Kit loads this file by itself to
// write migrations, without the application's tsconfig.json, so it must not import hino, a
// service or a path alias.
import { defineRelations } from 'drizzle-orm'
import { integer, pgTable, text, timestamp } from 'drizzle-orm/pg-core'

export const users = pgTable('users', {
  id: integer().primaryKey().generatedAlwaysAsIdentity(),
  // The constraint has a name, so that the error mapper in app.ts can say what it means.
  email: text().notNull().unique('users_email_unique'),
  name: text().notNull(),
  passwordHash: text('password_hash').notNull(),
})

export const notes = pgTable('notes', {
  id: integer().primaryKey().generatedAlwaysAsIdentity(),
  userId: integer('user_id')
    .notNull()
    .references(() => users.id, { onDelete: 'cascade' }),
  text: text().notNull(),
  createdAt: timestamp('created_at', { withTimezone: true }).notNull().defaultNow(),
  // Every write through NoteService adds one, so an edit can say which version it read.
  version: integer().notNull().default(0),
})

// For `db.query`: a user with their notes in one query.
export const relations = defineRelations({ users, notes }, (r) => ({
  users: { notes: r.many.notes() },
  notes: { author: r.one.users({ from: r.notes.userId, to: r.users.id }) },
}))
```
