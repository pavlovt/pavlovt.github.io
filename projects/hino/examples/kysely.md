# Example: kysely

Database: Kysely on PostgreSQL: a provider for the connection, a transaction that methods share, a job that is stored in that transaction with kyselyOutbox(), and the database's errors as HTTP errors with databaseErrors() of hinojs/postgres.

## examples/kysely/app.ts

```ts
/**
 * Database: Kysely on PostgreSQL: a provider for the connection, a transaction that methods
 * share, a job that is stored in that transaction with `kyselyOutbox()`, and the database's errors as
 * HTTP errors with `databaseErrors()` of `hinojs/postgres`.
 *
 * Guides: docs/orms.md, and docs/outbox.md for the outbox.
 *
 * Not like Nest: no database module and no `@InjectRepository()`. `Database` in database.ts is
 * an ordinary provider, and a service takes `inject(Database).db`. There is no `Repository` and
 * no `paginate`: those are of `hinojs/drizzle`.
 */

import { randomBytes, scryptSync } from 'node:crypto'
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  Logger,
  NotFoundException,
  Post,
  Public,
} from 'hinojs'
import { auth, callerKey, SignedIn } from 'hinojs/auth'
import { kyselyOutbox, Outbox } from 'hinojs/outbox/kysely'
import { databaseErrors } from 'hinojs/postgres'
import { Consume, createQueue, type JobContext, queues } from 'hinojs/queue'
import type { Context } from 'hono'
import type { Kysely } from 'kysely'
import { jsonArrayFrom } from 'kysely/helpers/postgres'
import { z } from 'zod'
import { Database } from './database.js'
import type { Tables } from './schema.js'

// The schemas are written out: Kysely's types are not there when the app runs. Leaving
// `password_hash` out of the response schema keeps it on the server.
const User = z.object({ id: z.number(), email: z.string(), name: z.string() })
const Note = z.object({ id: z.number(), text: z.string() })
const byId = z.object({ id: z.coerce.number().int().positive() })

const createUser = {
  body: z.object({ email: z.email(), name: z.string().min(1), password: z.string().min(8) }),
  response: User,
}
const getUser = { params: byId, response: User.extend({ notes: z.array(Note) }) }
const addNote = { params: byId, body: Note.pick({ text: true }), response: Note }

function hash(password: string) {
  const salt = randomBytes(16).toString('hex')
  return `${salt}:${scryptSync(password, salt, 32).toString('hex')}`
}

// Sent after the commit, by the outbox. In memory here: with BullMQ it outlasts the process.
export const Welcome = createQueue('welcome', z.object({ userId: z.number() }), { attempts: 5 })

@Injectable()
export class WelcomeMail {
  private logger = inject(Logger)

  // In place of a mail: see the example mail.
  @Consume(Welcome)
  send({ userId }: { userId: number }, { id }: JobContext) {
    this.logger.info('Welcome', { userId, id })
  }
}

@Injectable()
export class UserService {
  private db = inject(Database).db
  private outbox = inject(Outbox)

  // A transaction: the user, the first note and the job that welcomes them are stored together, or none is.
  create({ password, ...input }: { email: string; name: string; password: string }) {
    return this.db.transaction().execute(async (trx) => {
      const user = await trx
        .insertInto('users')
        .values({ ...input, password_hash: hash(password) })
        .returningAll()
        .executeTakeFirstOrThrow()
      await this.addNote(user.id, `Welcome, ${user.name}`, trx)
      // Not `queues.add()`: the job is a row of the same transaction, and sent once that has committed.
      await this.outbox.in(trx).add(Welcome, { userId: user.id })
      return user
    })
  }

  // A user with their notes, in one query.
  find(id: number) {
    return this.db
      .selectFrom('users')
      .selectAll()
      .select((eb) =>
        jsonArrayFrom(
          eb
            .selectFrom('notes')
            .select(['notes.id', 'notes.text'])
            .whereRef('notes.user_id', '=', 'users.id')
            .orderBy('notes.id'),
        ).as('notes'),
      )
      .where('users.id', '=', id)
      .executeTakeFirst()
  }

  // Takes part in the caller's transaction when it is given one: a `Transaction` is a `Kysely`.
  addNote(userId: number, text: string, db: Kysely<Tables> = this.db) {
    return db
      .insertInto('notes')
      .values({ user_id: userId, text })
      .returning(['id', 'text'])
      .executeTakeFirstOrThrow()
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
    return this.users.create(body) // the row has password_hash; the response schema removes it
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

export const options = {
  controllers: [UserController],
  providers: [WelcomeMail],
  plugins: [signIn(), queues(), kyselyOutbox({ db: (get) => get(Database).db })],
  guards: [SignedIn],
  requireGuards: true,
  health: true,
  // What the database refuses becomes an HTTP error here, once, and not in a `try` in
  // every service. Kysely passes the errors of `pg` on, with PostgreSQL's codes.
  mapError: databaseErrors({ users_email_unique: 'That email is already registered' }),
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/kysely/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

// DATABASE_URL must be set, and migrate.ts must have run: see README.md.
await listen(await buildApp(), { port: 3000 })
```

## examples/kysely/app.test.ts

```ts
import { PGlite } from '@electric-sql/pglite'
import type { HealthIndicator, OnApplicationBootstrap, OnApplicationShutdown } from 'hinojs'
import { signedInAs } from 'hinojs/auth'
import { Outbox, testOutbox } from 'hinojs/outbox/kysely'
import { createTestApp } from 'hinojs/testing'
import { Kysely, PGliteDialect, sql } from 'kysely'
import { expect, test, vi } from 'vitest'
import { options, WelcomeMail } from './app.js'
import { Database } from './database.js'
import { migrate } from './migrations.js'
import type { Tables } from './schema.js'

// The provider that takes the place of `Database`: PostgreSQL in memory (PGlite), with the
// migrations applied. So a test runs the SQL that production runs, every app starts with an
// empty database, and no server is needed, also not in CI.
class TestDatabase implements HealthIndicator, OnApplicationBootstrap, OnApplicationShutdown {
  readonly client = new PGlite()
  readonly db = new Kysely<Tables>({ dialect: new PGliteDialect({ pglite: this.client }) })

  async onApplicationBootstrap() {
    await migrate(this.db)
  }

  async checkHealth() {
    await sql`select 1`.execute(this.db)
  }

  async onApplicationShutdown() {
    await this.db.destroy()
  }
}

// The tests are signed in as one user, unless they say otherwise.
const asAda = signedInAs('ada@example.com')

const database = { provide: Database, useClass: TestDatabase }
// `testOutbox()` writes the messages and does not send them until `flush()`.
const testApp = () => createTestApp({ ...options, overrides: [asAda, database, testOutbox()] })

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
  expect(JSON.stringify(read)).not.toContain('password')
  await app.close()
})

test('what the database refuses becomes an HTTP error', async () => {
  const app = await testApp()
  await app.request('/users', post(ada))

  const again = await app.request('/users', post(ada))
  expect(again.status).toBe(409)
  expect(await again.json()).toMatchObject({ title: 'Conflict', detail: 'That email is already registered' })

  // The refused request added no note: user 1 has one.
  const read = (await (await app.request('/users/1')).json()) as { notes: unknown[] }
  expect(read.notes).toHaveLength(1)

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

test('a new user gets a job, stored with the data and sent after the commit', async () => {
  const app = await testApp()
  const box = app.get(Outbox)

  await app.request('/users', post(ada))
  expect(await box.messages()).toMatchObject([{ kind: 'job', name: 'welcome', payload: { userId: 1 } }])
  // A request that is refused leaves no message behind, for its transaction is rolled back.
  expect((await app.request('/users', post(ada))).status).toBe(409)
  expect(await box.messages()).toHaveLength(1)

  await box.flush()
  expect(await box.messages()).toEqual([])
  await app.close()
})

test('without testOutbox() the job reaches its consumer by itself', async () => {
  // The consumer is taken at boot, so the spy is there before it.
  const mail = vi.spyOn(WelcomeMail.prototype, 'send')
  const app = await createTestApp({ ...options, overrides: [asAda, database] })

  await app.request('/users', post(ada))
  await vi.waitFor(() => expect(mail).toHaveBeenCalledWith({ userId: 1 }, expect.anything()))
  await app.close()
  mail.mockRestore()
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

## examples/kysely/database.ts

```ts
// The database is one provider. A class, so that it has the health and shutdown hooks, and so
// that a test can put another one in its place.
import {
  createConfig,
  type HealthIndicator,
  Injectable,
  inject,
  Logger,
  type OnApplicationShutdown,
} from 'hinojs'
import { Kysely, PostgresDialect, sql } from 'kysely'
import { Pool } from 'pg'
import { z } from 'zod'
import type { Tables } from './schema.js'

export const Env = createConfig(z.object({ DATABASE_URL: z.url() }), { name: 'environment' })

@Injectable()
export class Database implements HealthIndicator, OnApplicationShutdown {
  readonly db: Kysely<Tables>

  constructor() {
    // Created at boot from the checked configuration: a missing DATABASE_URL stops the boot.
    // The pool connects on the first query.
    const pool = new Pool({ connectionString: inject(Env).DATABASE_URL })
    // When the database restarts, the pool tells of each idle connection that it lost, and makes new
    // ones. Without a listener this event ends the process.
    const logger = inject(Logger)
    pool.on('error', ({ message }) => logger.warn('Database connection lost', { message }))
    this.db = new Kysely<Tables>({ dialect: new PostgresDialect({ pool }) })
  }

  // GET /health runs this. Throwing means the database is down.
  async checkHealth() {
    await sql`select 1`.execute(this.db)
  }

  // Runs on app.close(), after the requests in flight have finished. Ends the pool.
  async onApplicationShutdown() {
    await this.db.destroy()
  }
}
```

## examples/kysely/migrate.ts

```ts
// Run once before the new version of the app starts: `npx tsx migrate.ts`.
import { Kysely, PostgresDialect } from 'kysely'
import { Pool } from 'pg'
import { migrate } from './migrations.js'

const pool = new Pool({ connectionString: process.env.DATABASE_URL })
const db = new Kysely({ dialect: new PostgresDialect({ pool }) })
await migrate(db)
await db.destroy()
```

## examples/kysely/migrations.ts

```ts
// The migrations, in the order of their names. A migration that was applied anywhere is not edited.
import { type Kysely, sql } from 'kysely'
import { type Migration, type MigrationProvider, Migrator } from 'kysely/migration'

const migrations: Record<string, Migration> = {
  '001_users_and_notes': {
    async up(db: Kysely<any>) {
      await db.schema
        .createTable('users')
        .addColumn('id', 'integer', (column) => column.primaryKey().generatedAlwaysAsIdentity())
        .addColumn('email', 'text', (column) => column.notNull())
        .addColumn('name', 'text', (column) => column.notNull())
        .addColumn('password_hash', 'text', (column) => column.notNull())
        // Named, so that `databaseErrors()` can give it an answer of its own.
        .addUniqueConstraint('users_email_unique', ['email'])
        .execute()
      await db.schema
        .createTable('notes')
        .addColumn('id', 'integer', (column) => column.primaryKey().generatedAlwaysAsIdentity())
        .addColumn('user_id', 'integer', (column) =>
          column.notNull().references('users.id').onDelete('cascade'),
        )
        .addColumn('text', 'text', (column) => column.notNull())
        .execute()
    },
  },
  // The table of the outbox, with the SQL of docs/outbox.md.
  '002_outbox': {
    async up(db: Kysely<any>) {
      await sql`
        create table outbox_messages (
          id bigint primary key generated always as identity,
          message_id text not null,
          kind text not null,
          name text not null,
          payload text,
          options text not null,
          attempts integer not null default 0,
          tried boolean not null default false,
          created_at timestamptz not null default now(),
          due_at timestamptz not null default now()
        )
      `.execute(db)
      await sql`
        create index outbox_messages_kind_tried_due_at_id_index on outbox_messages (kind, tried, due_at, id)
      `.execute(db)
    },
  },
}

const provider: MigrationProvider = { getMigrations: async () => migrations }

/** Applies the migrations that the database does not have yet. */
export async function migrate(db: Kysely<any>) {
  const { error } = await new Migrator({ db, provider }).migrateToLatest()
  if (error) throw error
}
```

## examples/kysely/schema.ts

```ts
// The tables, for the query types. Kysely reads no schema from the database: these types say what the
// migrations in migrations.ts have made, and you keep the two alike.
import type { Generated } from 'kysely'

export interface Tables {
  users: {
    id: Generated<number>
    email: string
    name: string
    password_hash: string
  }
  notes: {
    id: Generated<number>
    user_id: number
    text: string
  }
}
```
