# Example: drizzle

Database: Drizzle on PostgreSQL without a repository layer: a provider for the connection, routes typed by the tables, a transaction, and migrations by Drizzle Kit.

## examples/drizzle/app.ts

```ts
/**
 * Database: Drizzle on PostgreSQL without a repository layer: a provider for the connection,
 * routes typed by the tables, a transaction, and migrations by Drizzle Kit.
 *
 * Guide: docs/database.md
 *
 * Not like Nest: no `TypeOrmModule.forRoot()` or `forFeature()`, no `@InjectRepository()`,
 * no entity classes with decorators and no DTO class next to each entity. `Database` in
 * database.ts is an ordinary provider, a service takes `inject(Database).db`, and
 * `createInsertSchema(users)` is the DTO.
 */

import { randomBytes, scryptSync } from 'node:crypto'
import { createInsertSchema, createSelectSchema } from 'drizzle-orm/zod'
import {
  type AppOptions,
  ConflictException,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
  Public,
} from 'hinojs'
import { auth, callerKey, SignedIn } from 'hinojs/auth'
import type { Context } from 'hono'
import { z } from 'zod'
import { Database } from './database.js'
import { notes, users } from './schema.js'

// One table, several uses. schema.ts gives the migration and the query types; here the same
// tables give the routes' schemas, so validation, the response filter and OpenAPI follow
// the table. Leaving `passwordHash` out of the response schema keeps it on the server.
const User = createSelectSchema(users).omit({ passwordHash: true })
const Note = createSelectSchema(notes)
const byId = z.object({ id: z.coerce.number().int().positive() })

const createUser = {
  body: createInsertSchema(users)
    .pick({ email: true, name: true })
    .extend({ password: z.string().min(8) }),
  response: User,
}
const getUser = { params: byId, response: User.extend({ notes: z.array(Note) }) }
const addNote = { params: byId, body: createInsertSchema(notes).pick({ text: true }), response: Note }

function hash(password: string) {
  const salt = randomBytes(16).toString('hex')
  return `${salt}:${scryptSync(password, salt, 32).toString('hex')}`
}

type Db = Database['db']
/** The database, or a transaction of it: what a method takes so that it can run in either. */
type Executor = Db | Parameters<Parameters<Db['transaction']>[0]>[0]

@Injectable()
export class UserService {
  private db = inject(Database).db

  // A transaction: the user and the first note are stored together, or neither is.
  create({ password, ...input }: { email: string; name: string; password: string }) {
    return this.db.transaction(async (tx) => {
      const [user] = await tx
        .insert(users)
        .values({ ...input, passwordHash: hash(password) })
        .returning()
      if (!user) throw new Error('The insert returned no row')
      await this.addNote(user.id, `Welcome, ${user.name}`, tx)
      return user
    })
  }

  // The relation from schema.ts: a user with their notes, in one query.
  find(id: number) {
    return this.db.query.users.findFirst({ where: { id }, with: { notes: true } })
  }

  // Takes part in the caller's transaction when it is given one.
  async addNote(userId: number, text: string, db: Executor = this.db) {
    const [note] = await db.insert(notes).values({ userId, text }).returning()
    return note
  }
}

// In place of a real sign-in, which the examples auth-jwt and better-auth have: a token names
// the user. Every record below has an owner, and is looked up together with the caller.
const tokens = new Map([
  ['token-of-ada', 'ada@example.com'],
  ['token-of-bob', 'bob@example.com'],
])
export const Caller = callerKey<string>()
const signIn = () =>
  auth<string>({
    authenticator: () => ({
      challenge: 'Bearer',
      authenticate: (c) => tokens.get(c.req.header('authorization')?.replace(/^Bearer /, '') ?? ''),
    }),
  })

@Controller('users')
export class UserController {
  private users = inject(UserService)

  @Public()
  @Post('', createUser)
  create({ body }: Input<typeof createUser>) {
    return this.users.create(body) // the row has passwordHash; the response schema removes it
  }

  @Get(':id', getUser)
  async get({ params }: Input<typeof getUser>, c: Context) {
    return this.own(params.id, c)
  }

  @Post(':id/notes', addNote)
  async addNote({ params, body }: Input<typeof addNote>, c: Context) {
    await this.own(params.id, c)
    return this.users.addNote(params.id, body.text)
  }

  // The caller's own record. Another user is a 404, as one that does not exist.
  private async own(id: number, c: Context) {
    const user = await this.users.find(id)
    if (user?.email !== Caller.get(c)) throw new NotFoundException(`No user with id ${id}`)
    return user
  }
}

/** The PostgreSQL error code of a failed query. Drizzle wraps the driver's error as `cause`. */
function postgresCode(error: unknown): string | undefined {
  for (let e = error; e instanceof Error; e = e.cause) {
    if ('code' in e && typeof e.code === 'string') return e.code
  }
}

export const options = {
  controllers: [UserController],
  plugins: [signIn()],
  guards: [SignedIn],
  requireGuards: true,
  health: true,
  // What the database refuses becomes an HTTP error here, once, and not in a `try` in
  // every service.
  mapError(error) {
    const code = postgresCode(error)
    if (code === '23505') return new ConflictException('That email is already registered') // unique
    if (code === '23503') return new NotFoundException('No such user') // foreign key
  },
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/drizzle/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

// DATABASE_URL must be set, and `drizzle-kit migrate` must have run: see README.md.
await listen(await buildApp(), { port: 3000 })
```

## examples/drizzle/app.test.ts

```ts
import { fileURLToPath } from 'node:url'
import { PGlite } from '@electric-sql/pglite'
import { sql } from 'drizzle-orm'
import { drizzle } from 'drizzle-orm/pglite'
import { migrate } from 'drizzle-orm/pglite/migrator'
import type { HealthIndicator, OnApplicationBootstrap, OnApplicationShutdown } from 'hinojs'
import { signedInAs } from 'hinojs/auth'
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { options } from './app.js'
import { Database } from './database.js'
import { relations } from './schema.js'

// The provider that takes the place of `Database`: PostgreSQL in memory (PGlite), with the
// committed migrations applied. So a test runs the SQL that production runs, every app
// starts with an empty database, and no server is needed, also not in CI.
class TestDatabase implements HealthIndicator, OnApplicationBootstrap, OnApplicationShutdown {
  readonly client = new PGlite()
  readonly db = drizzle({ client: this.client, relations })

  async onApplicationBootstrap() {
    await migrate(this.db, { migrationsFolder: fileURLToPath(new URL('./migrations', import.meta.url)) })
  }

  async checkHealth() {
    await this.db.execute(sql`select 1`)
  }

  async onApplicationShutdown() {
    await this.client.close()
  }
}

// The tests are signed in as one user, unless they say otherwise.
const asAda = signedInAs('ada@example.com')

const testApp = () =>
  createTestApp({ ...options, overrides: [asAda, { provide: Database, useClass: TestDatabase }] })

const post = (body: unknown) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify(body),
})
const ada = { email: 'ada@example.com', name: 'Ada', password: 'correct horse' }

test('a user is stored with a first note, and read back without the password hash', async () => {
  const app = await testApp()

  const created = await app.request('/users', post(ada))
  expect(created.status).toBe(201)
  expect(await created.json()).toEqual({ id: 1, email: 'ada@example.com', name: 'Ada' })

  const read = (await (await app.request('/users/1')).json()) as { notes: { text: string }[] }
  expect(read).toMatchObject({ id: 1, email: 'ada@example.com', notes: [{ text: 'Welcome, Ada' }] })
  expect(JSON.stringify(read)).not.toContain('passwordHash')
  await app.close()
})

test('what the database refuses becomes an HTTP error in mapError', async () => {
  const app = await testApp()
  await app.request('/users', post(ada))

  const again = await app.request('/users', post(ada))
  expect(again.status).toBe(409)
  expect(await again.json()).toMatchObject({ title: 'Conflict', detail: 'That email is already registered' })

  // The refused request added no note: user 1 has one.
  const read = (await (await app.request('/users/1')).json()) as { notes: unknown[] }
  expect(read.notes).toHaveLength(1)

  expect((await app.request('/users/99/notes', post({ text: 'Hello' }))).status).toBe(404)
  expect((await app.request('/users/1/notes', post({ text: 'Hello' }))).status).toBe(201)
  expect((await app.request('/users/1/notes', post({ text: 7 }))).status).toBe(400)
  await app.close()
})

test('a refused second write takes the first one with it', async () => {
  const app = await testApp()
  await app.request('/users', post(ada))
  // No two notes with one text: a second Ada gets past the insert of the user, not of the note.
  const database = app.get(Database) as unknown as TestDatabase
  await database.client.exec('create unique index on notes (text)')

  const bob = { ...ada, email: 'bob@example.com' }
  expect((await app.request('/users', post(bob))).status).toBe(409)

  // The email is free again. The id 2 went to the row that was rolled back.
  const retry = await app.request('/users', post({ ...bob, name: 'Bob' }))
  expect(retry.status).toBe(201)
  expect(await retry.json()).toMatchObject({ id: 3 })
  await app.close()
})

test('without DATABASE_URL the real provider stops the boot', async () => {
  vi.stubEnv('DATABASE_URL', undefined)
  await expect(createTestApp({ ...options, overrides: [asAda] })).rejects.toThrow(/DATABASE_URL/)
  vi.unstubAllEnvs()
})

test('the health endpoint asks the database, and close() closes it', async () => {
  const app = await testApp()
  const database = app.get(Database) as unknown as TestDatabase

  expect(await (await app.request('/health')).json()).toMatchObject({ status: 'ok' })
  await app.close()
  expect(database.client.closed).toBe(true)
})

test('the record of somebody else is not found', async () => {
  const app = await testApp()
  await app.request('/users', post(ada))
  await app.request('/users', post({ ...ada, email: 'bob@example.com', name: 'Bob' }))

  expect((await app.request('/users/2')).status).toBe(404)
  expect((await app.request('/users/2/notes', post({ text: 'Not yours' }))).status).toBe(404)
  await app.close()
})
```

## examples/drizzle/database.ts

```ts
// The database is one provider. A class, so that it has the health and shutdown hooks, and so
// that a test can put another one in its place.
import { sql } from 'drizzle-orm'
import { drizzle } from 'drizzle-orm/node-postgres'
import {
  createConfig,
  type HealthIndicator,
  Injectable,
  inject,
  Logger,
  type OnApplicationShutdown,
} from 'hinojs'
import { z } from 'zod'
import { relations } from './schema.js'

export const Env = createConfig(z.object({ DATABASE_URL: z.url() }), { name: 'environment' })

@Injectable()
export class Database implements HealthIndicator, OnApplicationShutdown {
  // Created at boot from the checked configuration: a missing DATABASE_URL stops the boot.
  // The pool connects on the first query.
  readonly db = drizzle(inject(Env).DATABASE_URL, { relations })

  constructor() {
    // When the database restarts, the pool tells of each idle connection that it lost, and makes new
    // ones. Without a listener this event ends the process.
    const logger = inject(Logger)
    this.db.$client.on('error', ({ message }) => logger.warn('Database connection lost', { message }))
  }

  // GET /health runs this. Throwing means the database is down.
  async checkHealth() {
    await this.db.execute(sql`select 1`)
  }

  // Runs on app.close(), after the requests in flight have finished.
  async onApplicationShutdown() {
    await this.db.$client.end()
  }
}
```

## examples/drizzle/drizzle.config.ts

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

## examples/drizzle/schema.ts

```ts
// The tables, and nothing else from the application. Drizzle Kit loads this file by itself to
// write migrations, without the application's tsconfig.json, so it must not import hino, a
// service or a path alias.
import { defineRelations } from 'drizzle-orm'
import { integer, pgTable, text, timestamp } from 'drizzle-orm/pg-core'

export const users = pgTable('users', {
  id: integer().primaryKey().generatedAlwaysAsIdentity(),
  email: text().notNull().unique(),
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
})

// For `db.query`: a user with their notes in one query.
export const relations = defineRelations({ users, notes }, (r) => ({
  users: { notes: r.many.notes() },
  notes: { author: r.one.users({ from: r.notes.userId, to: r.users.id }) },
}))
```
