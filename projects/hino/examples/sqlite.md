# Example: sqlite

SQLite with hinojs/drizzle/sqlite: repositories, a transaction that takes the last seat once, a version against lost edits, pages by cursor, a job in the outbox, and no database server.

## examples/sqlite/app.ts

```ts
/**
 * SQLite with hinojs/drizzle/sqlite: repositories, a transaction that takes the last seat once, a
 * version against lost edits, pages by cursor, a job in the outbox, and no database server.
 *
 * A transaction has the database to itself, so what it reads cannot change before it writes. It
 * also makes every other query wait: keep what is slow and is not the database outside of it.
 *
 * Guide: docs/repositories.md#sqlite. The same on PostgreSQL: examples/repository and examples/outbox.
 *
 * Not like Nest: no `TypeOrmModule.forRoot({ type: 'sqlite' })` and no `@InjectRepository()`. The
 * base class comes from `defineDatabase()` in database.ts.
 */
import { createSelectSchema } from 'drizzle-orm/zod'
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
  Patch,
  Post,
  type Provider,
} from 'hinojs'
import { databaseErrors } from 'hinojs/drizzle/sqlite'
import { pageOf, pageQuery } from 'hinojs/drizzle/zod'
import { Outbox, outbox } from 'hinojs/outbox'
import { Consume, createQueue, type QueueAdapter, queues } from 'hinojs/queue'
import { z } from 'zod'
import { Database, Repository } from './database.js'
import { bookings, outboxMessages, workshops } from './schema.js'

export const Confirmations = createQueue('confirmations', z.object({ bookingId: z.number() }), {
  attempts: 5,
})

const Workshop = createSelectSchema(workshops)
const Booking = createSelectSchema(bookings)
const byId = z.object({ id: z.coerce.number().int().positive() })

const open = {
  body: z.object({ title: z.string().min(1), seats: z.number().int().positive() }),
  response: Workshop,
}
const listWorkshops = { query: pageQuery({ default: 20, max: 50 }), response: pageOf(Workshop) }
// An edit says which version it read. If someone else changed the workshop since, it is a 409.
const rename = {
  params: byId,
  body: z.object({ title: z.string().min(1), version: z.number().int() }),
  response: Workshop,
}
const book = { params: byId, body: z.object({ email: z.email() }), response: Booking }

@Injectable()
export class WorkshopService extends Repository('workshops', { version: 'version' }) {}

@Injectable()
export class BookingService extends Repository('bookings') {
  private workshops = inject(WorkshopService)
  private outbox = inject(Outbox)

  book(workshopId: number, email: string) {
    return this.transaction(async () => {
      // Nobody else writes until the transaction ends, so two cannot both get the last seat.
      const { seats } = await this.workshops.getById(workshopId)
      if ((await this.count({ workshopId })) >= seats) throw new ConflictException('The workshop is full')
      const booking = await this.insert({ workshopId, email })
      // A row in the same transaction: with the booking, or not at all.
      await this.outbox.add(Confirmations, { bookingId: booking.id })
      return booking
    })
  }

  @Consume(Confirmations)
  async confirm({ bookingId }: { bookingId: number }) {
    // A message is sent at least once. The second time finds the row confirmed, and changes nothing.
    await this.updateMany({ id: bookingId, confirmedAt: { isNull: true } }, { confirmedAt: new Date() })
  }
}

@Controller('workshops')
export class WorkshopController {
  private workshops = inject(WorkshopService)
  private bookings = inject(BookingService)

  @Post('', open)
  open({ body }: Input<typeof open>) {
    return this.workshops.insert(body)
  }

  @Get('', listWorkshops)
  list({ query }: Input<typeof listWorkshops>) {
    return this.workshops.paginate({ ...query, orderBy: 'title' })
  }

  @Patch(':id', rename)
  async rename({ params, body }: Input<typeof rename>) {
    const { title, version } = body
    const workshop = await this.workshops.update(params.id, { title }, { version })
    if (!workshop) throw new NotFoundException('No such workshop')
    return workshop
  }

  @Post(':id/bookings', book)
  book({ params, body }: Input<typeof book>) {
    return this.bookings.book(params.id, body.email)
  }
}

/** Without an adapter the jobs are in memory: once sent, a restart loses them. */
export const options = (adapter?: QueueAdapter, providers: Provider[] = []) =>
  ({
    controllers: [WorkshopController],
    providers: [BookingService, ...providers],
    plugins: [queues(adapter ? { adapter } : {}), outbox({ database: Database, table: outboxMessages })],
    // The 409 and 503 of the database, and a message of our own for one constraint.
    mapError: databaseErrors({ bookings_workshop_email: 'This address has a seat already' }),
    health: true,
  }) satisfies AppOptions

export const buildApp = (adapter?: QueueAdapter, providers?: Provider[]) =>
  createApp(options(adapter, providers))
```

## examples/sqlite/main.ts

```ts
import { memoryDatabase } from 'hinojs/drizzle/node-sqlite'
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'
import { Database, migrations } from './database.js'

// Without DATABASE_FILE the database is in memory and gone with the process. With it, run
// `drizzle-kit migrate` first: see README.md.
const app = await buildApp(
  undefined,
  process.env.DATABASE_FILE ? [] : [await memoryDatabase(Database, { migrations })],
)

await listen(app, { port: Number(process.env.PORT ?? 3000) })
```

## examples/sqlite/app.test.ts

```ts
import type { App } from 'hinojs'
import { memoryDatabase } from 'hinojs/drizzle/node-sqlite'
import { DatabaseBusyError, InvalidCursorError, StaleRowError } from 'hinojs/drizzle/sqlite'
import { Outbox, testOutbox } from 'hinojs/outbox'
import { memoryQueue } from 'hinojs/queue'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { BookingService, options, WorkshopService } from './app.js'
import { Database, migrations } from './database.js'

// A new database in memory for each app. `testOutbox()` writes the messages and does not send
// them until `flush()`.
async function testApp() {
  const queue = memoryQueue()
  const app = await createTestApp({
    ...options(queue),
    overrides: [await memoryDatabase(Database, { migrations }), testOutbox()],
  })
  return { app, queue }
}

const send = (app: App, method: string, path: string, body: unknown) =>
  app.request(path, {
    method,
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(body),
  })
const open = (app: App, title: string, seats = 10) => send(app, 'POST', '/workshops', { title, seats })
const book = (app: App, email: string) => send(app, 'POST', '/workshops/1/bookings', { email })

test('a booking is stored with its confirmation, which is sent afterwards', async () => {
  const { app, queue } = await testApp()
  await open(app, 'Bread')
  expect((await book(app, 'ada@example.com')).status).toBe(201)

  const box = app.get(Outbox)
  const bookings = app.get(BookingService)
  expect(await box.messages()).toMatchObject([
    { kind: 'job', name: 'confirmations', payload: { bookingId: 1 } },
  ])
  expect(await bookings.getById(1)).toMatchObject({ confirmedAt: null })

  await box.flush()
  await queue.idle()
  expect(await box.messages()).toEqual([])
  expect((await bookings.getById(1)).confirmedAt).toBeInstanceOf(Date)
  await app.close()
})

test('the last seat goes to one of two who ask at the same time', async () => {
  const { app } = await testApp()
  await open(app, 'Bread', 1)
  const answers = await Promise.all([book(app, 'ada@example.com'), book(app, 'bob@example.com')])

  expect(answers.map(({ status }) => status).sort()).toEqual([201, 409])
  expect(await app.get(BookingService).count()).toBe(1)
  // The refused one left no message.
  expect(await app.get(Outbox).messages()).toHaveLength(1)
  await app.close()
})

test('one seat for each address, with a message that names it', async () => {
  const { app } = await testApp()
  await open(app, 'Bread')
  await book(app, 'ada@example.com')

  const again = await book(app, 'ada@example.com')
  expect(again.status).toBe(409)
  expect(await again.json()).toMatchObject({ detail: 'This address has a seat already' })
  expect((await send(app, 'POST', '/workshops/2/bookings', { email: 'ada@example.com' })).status).toBe(404)
  await app.close()
})

test('an edit of an old version is refused', async () => {
  const { app } = await testApp()
  await open(app, 'Bread')

  expect((await send(app, 'PATCH', '/workshops/1', { title: 'Rye bread', version: 0 })).status).toBe(200)
  expect((await send(app, 'PATCH', '/workshops/1', { title: 'White bread', version: 0 })).status).toBe(409)
  await expect(app.get(WorkshopService).update(1, { title: 'Cake' }, { version: 0 })).rejects.toThrow(
    StaleRowError,
  )
  await app.close()
})

test('a page goes on from its cursor, and a made-up cursor is a 400', async () => {
  const { app } = await testApp()
  await open(app, 'Jam')
  await open(app, 'Bread')

  const first = (await (await app.request('/workshops?limit=1')).json()) as { nextCursor: string }
  expect(first).toMatchObject({ items: [{ title: 'Bread' }] })
  const second = await app.request(`/workshops?limit=1&cursor=${first.nextCursor}`)
  expect(await second.json()).toMatchObject({ items: [{ title: 'Jam' }], nextCursor: null })

  expect((await app.request('/workshops?cursor=nope')).status).toBe(400)
  await expect(app.get(WorkshopService).paginate({ limit: 1, cursor: 'nope' })).rejects.toThrow(
    InvalidCursorError,
  )
  await app.close()
})

test('what comes while a transaction has the database waits, and then is a 503', async () => {
  const { app } = await testApp()
  let begun!: () => void
  let end!: () => void
  const hasBegun = new Promise<void>((resolve) => (begun = resolve))
  const mayEnd = new Promise<void>((resolve) => (end = resolve))
  // A transaction that waits for something that is not the database: do not do this.
  const slow = app.get(Database).transaction(() => {
    begun()
    return mayEnd
  })
  await hasBegun

  const [query, request] = await Promise.all([
    app
      .get(WorkshopService)
      .count()
      .catch((error: Error) => error),
    app.request('/workshops'),
  ])
  // The error of a query is Drizzle's own, with Hino's as its cause.
  expect((query as Error).cause).toBeInstanceOf(DatabaseBusyError)
  expect(request.status).toBe(503)

  end()
  await slow
  expect((await app.request('/workshops')).status).toBe(200)
  await app.close()
})
```

## examples/sqlite/database.ts

```ts
// One call makes the `Database` provider and the `Repository` base class, here for SQLite: the
// `node:sqlite` of Node 22.16, 24 or Bun. No package and no server is needed.
import { fileURLToPath } from 'node:url'
import { createConfig, inject } from 'hinojs'
import { nodeSqlite } from 'hinojs/drizzle/node-sqlite'
import { defineDatabase, queryLogger } from 'hinojs/drizzle/sqlite'
import { z } from 'zod'
import { relations } from './schema.js'

export const migrations = fileURLToPath(new URL('./migrations', import.meta.url))

export const Env = createConfig(z.object({ DATABASE_FILE: z.string().min(1) }), { name: 'environment' })

export const { Database, Repository } = defineDatabase(
  relations,
  // Every query is written to the debug log of the app, without its parameters.
  () => nodeSqlite({ path: inject(Env).DATABASE_FILE, relations, logger: queryLogger() }),
  // While a transaction has the database, every other query waits. After 2 seconds it is a 503
  // (the default is 10).
  { wait: 2000 },
)
```

## examples/sqlite/drizzle.config.ts

```ts
// Read by Drizzle Kit only (`drizzle-kit generate`, `migrate`, `check`, `studio`), never by
// the application. Run Drizzle Kit from this folder.
import { defineConfig } from 'drizzle-kit'

export default defineConfig({
  dialect: 'sqlite',
  schema: './schema.ts',
  out: './migrations',
  dbCredentials: { url: process.env.DATABASE_FILE! },
})
```

## examples/sqlite/schema.ts

```ts
// The tables, and nothing else from the application. Drizzle Kit loads this file by itself to
// write migrations, without the application's tsconfig.json, so it imports no service and no path
// alias. `hinojs/outbox` is an installed package for it, like `drizzle-orm`.
import { defineRelations } from 'drizzle-orm'
import { integer, sqliteTable, text, unique } from 'drizzle-orm/sqlite-core'
import { sqliteOutboxTable } from 'hinojs/outbox'

export const workshops = sqliteTable('workshops', {
  id: integer().primaryKey({ autoIncrement: true }),
  title: text().notNull(),
  seats: integer().notNull(),
  // One more with each edit, so that two edits cannot undo each other.
  version: integer().notNull().default(0),
})

export const bookings = sqliteTable(
  'bookings',
  {
    id: integer().primaryKey({ autoIncrement: true }),
    workshopId: integer('workshop_id')
      .notNull()
      .references(() => workshops.id),
    email: text().notNull(),
    // Written by the consumer of the confirmation.
    confirmedAt: integer('confirmed_at', { mode: 'timestamp_ms' }),
  },
  // One seat for each address. databaseErrors() knows it by this name.
  (t) => [unique('bookings_workshop_email').on(t.workshopId, t.email)],
)

// The messages that are not sent yet. The columns are Hino's; the migration is this app's.
export const outboxMessages = sqliteOutboxTable()

export const relations = defineRelations({ workshops, bookings, outboxMessages })
```
