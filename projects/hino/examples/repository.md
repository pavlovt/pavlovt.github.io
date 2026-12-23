# Example: repository

Repositories: hinojs/drizzle, a layer over Drizzle. A service extends Repository('users') and has findMany, getById, insert, paginate and the rest for that table, a transaction reaches every repository without a tx argument, and the database's errors and a page have a contract. A note has a version, so two edits of it cannot undo each other.

## examples/repository/app.ts

```ts
/**
 * Repositories: `hinojs/drizzle`, a layer over Drizzle. A service extends `Repository('users')`
 * and has `findMany`, `getById`, `insert`, `paginate` and the rest for that table, a
 * transaction reaches every repository without a `tx` argument, and the database's errors
 * and a page have a contract. A note has a version, so two edits of it cannot undo each other.
 *
 * Guide: docs/repositories.md. The same app without the layer: examples/drizzle.
 *
 * Not like Nest: no `TypeOrmModule.forFeature([User])`, no `@InjectRepository(User)` and no
 * `Repository<User>` in a constructor. The base class comes from `defineDatabase()` in
 * database.ts, and nothing is registered for a table.
 */
import { randomBytes, scryptSync } from 'node:crypto'
import { createInsertSchema, createSelectSchema } from 'drizzle-orm/zod'
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Patch,
  Post,
} from 'hinojs'
import { databaseErrors } from 'hinojs/drizzle'
import { pageOf, pageQuery } from 'hinojs/drizzle/zod'
import { createEvent, EventBus, events, OnEvent } from 'hinojs/events'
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
const listUsers = { query: pageQuery(), response: pageOf(User) }
const getUser = { params: byId, response: User.extend({ notes: z.array(Note) }) }
const addNote = { params: byId, body: createInsertSchema(notes).pick({ text: true }), response: Note }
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

// Everything a service of one table needs is inherited. Add methods only for what is its own.
@Injectable()
export class NoteService extends Repository('notes', { version: 'version' }) {
  // Changes the note only while it still has the version that the caller read. A note that
  // someone else changed first throws a StaleRowError, which `databaseErrors()` makes a 409.
  async edit(id: number, text: string, version: number) {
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
  private notes = inject(NoteService)

  @Post('', register)
  register({ body }: Input<typeof register>) {
    return this.users.register(body) // the row has passwordHash; the response schema removes it
  }

  @Get('', listUsers)
  list({ query }: Input<typeof listUsers>) {
    return this.users.paginate({ ...query, orderBy: 'email' })
  }

  @Get(':id', getUser)
  get({ params }: Input<typeof getUser>) {
    return this.users.withNotes(params.id)
  }

  @Post(':id/notes', addNote)
  addNote({ params, body }: Input<typeof addNote>) {
    return this.notes.insert({ userId: params.id, text: body.text })
  }
}

@Controller('notes')
export class NoteController {
  private notes = inject(NoteService)

  @Patch(':id', editNote)
  edit({ params, body }: Input<typeof editNote>) {
    return this.notes.edit(params.id, body.text, body.version)
  }
}

export const options = {
  controllers: [UserController, NoteController],
  providers: [Mailer],
  plugins: [events()],
  health: true,
  // What the database refuses becomes an HTTP error here, once. A unique or foreign-key
  // violation is a 409 that names nothing; a constraint gets its own error by its name.
  mapError: databaseErrors({
    users_email_unique: 'That email is already registered',
    notes_user_id_users_id_fkey: () => new NotFoundException('No such user'),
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
import { testDatabase } from 'hinojs/drizzle'
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { Mailer, NoteService, options, UserService } from './app.js'
import { Database } from './database.js'

// PostgreSQL in memory (PGlite) in the place of the real connection, with the committed
// migrations applied. Every app built with it starts with an empty database.
const migrations = fileURLToPath(new URL('./migrations', import.meta.url))
const testApp = async () =>
  createTestApp({ ...options, overrides: [await testDatabase(Database, { migrations })] })

const post = (body: unknown) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify(body),
})
const person = (name: string) => ({ email: `${name}@example.com`, name, password: 'correct horse' })

test('a user is stored with a first note, and the event is emitted after the commit', async () => {
  const app = await testApp()

  const created = await app.request('/users', post(person('ada')))
  expect(created.status).toBe(201)
  expect(await created.json()).toEqual({ id: 1, email: 'ada@example.com', name: 'ada' })

  const read = (await (await app.request('/users/1')).json()) as { notes: { text: string }[] }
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

test('a page has a cursor for the next one', async () => {
  const app = await testApp()
  for (const name of ['cy', 'ada', 'bob']) await app.request('/users', post(person(name)))

  const first = (await (await app.request('/users?limit=2')).json()) as {
    items: unknown[]
    nextCursor: string
  }
  expect(first.items).toMatchObject([{ name: 'ada' }, { name: 'bob' }])

  const second = await (await app.request(`/users?limit=2&cursor=${first.nextCursor}`)).json()
  expect(second).toMatchObject({ items: [{ name: 'cy' }], nextCursor: null })

  expect((await app.request('/users?limit=1000')).status).toBe(400)
  expect((await app.request('/users?cursor=nonsense')).status).toBe(400)
  await app.close()
})

test('a missing row is a 404, from getById and from a foreign key', async () => {
  const app = await testApp()

  expect((await app.request('/users/99')).status).toBe(404)
  const orphan = await app.request('/users/99/notes', post({ text: 'Hello' }))
  expect(orphan.status).toBe(404)
  expect(await orphan.json()).toMatchObject({ detail: 'No such user' })
  await app.close()
})

test('an edit of a note that someone else changed first is a 409', async () => {
  const app = await testApp()
  await app.request('/users', post(person('ada')))
  const patch = (body: unknown) => ({ ...post(body), method: 'PATCH' })

  // Two people read version 0. The first edit is stored, and the note is at version 1.
  const first = await app.request('/notes/1', patch({ text: 'Hello', version: 0 }))
  expect(await first.json()).toMatchObject({ text: 'Hello', version: 1 })

  const second = await app.request('/notes/1', patch({ text: 'Goodbye', version: 0 }))
  expect(second.status).toBe(409)
  expect((await app.get(NoteService).getById(1)).text).toBe('Hello')

  expect((await app.request('/notes/99', patch({ text: 'x', version: 0 }))).status).toBe(404)
  await app.close()
})

test('without DATABASE_URL the real provider stops the boot', async () => {
  vi.stubEnv('DATABASE_URL', undefined)
  await expect(createTestApp(options)).rejects.toThrow(/DATABASE_URL/)
  vi.unstubAllEnvs()
})

test('the health endpoint asks the database', async () => {
  const app = await testApp()

  expect(await (await app.request('/health')).json()).toMatchObject({ status: 'ok' })
  await app.close()
})
```

## examples/repository/database.ts

```ts
// One call makes the `Database` provider and the `Repository` base class, with the types of
// the schema bound once. `Database` has the health check, the shutdown and `transaction()`.
import { drizzle } from 'drizzle-orm/node-postgres'
import { createConfig, inject } from 'hinojs'
import { defineDatabase } from 'hinojs/drizzle'
import { z } from 'zod'
import { relations } from './schema.js'

export const Env = createConfig(z.object({ DATABASE_URL: z.url() }), { name: 'environment' })

// The function runs at boot, from the checked configuration: a missing DATABASE_URL stops
// the boot. The pool connects on the first query.
export const { Database, Repository } = defineDatabase(relations, () =>
  drizzle(inject(Env).DATABASE_URL, { relations }),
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
