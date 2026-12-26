# Example: deployment

Deployment: one image that runs as a server, as a worker and as a migration, with a Dockerfile and Kubernetes manifests.

## examples/deployment/app.ts

```ts
/**
 * Deployment: one image that runs as a server, as a worker and as a migration, with a Dockerfile
 * and Kubernetes manifests.
 *
 * Guide: docs/deployment.md
 *
 * Not like Nest: no `NestFactory.createMicroservice()` for the worker and no `@nestjs/terminus`. The
 * server and the worker are two apps made from the same files: one lists the controllers, the other
 * the consumers.
 */
import { eq } from 'drizzle-orm'
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  HttpCode,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
} from 'hinojs'
import { Consume, createQueue, Queues, queues } from 'hinojs/queue'
import { bullmq } from 'hinojs/queue/bullmq'
import { z } from 'zod'
import { type Environment, readEnvironment } from './config.js'
import { Database } from './database.js'
import { texts } from './schema.js'

export const WordCount = createQueue('word-count', z.object({ id: z.uuid() }), { attempts: 5 })

const addText = {
  body: z.object({ text: z.string().max(10_000) }),
  response: z.object({ id: z.uuid() }),
}
const getText = {
  params: z.object({ id: z.uuid() }),
  response: z.object({ id: z.uuid(), words: z.number().nullable() }),
}

// Open to everyone, to keep the example small: an id cannot be guessed, and the text is not given back.
@Controller('texts')
export class TextController {
  private db = inject(Database).db
  private queues = inject(Queues)

  @Post('', addText)
  @HttpCode(202)
  async add({ body }: Input<typeof addText>) {
    const [row] = await this.db.insert(texts).values(body).returning({ id: texts.id })
    // A process that dies between these two lines leaves a text that nobody counts. Where that
    // matters, the outbox stores the job in the transaction of the data: docs/outbox.md. Without it the
    // request also fails while Redis is gone, though the text is stored.
    await this.queues.add(WordCount, { id: row!.id })
    return { id: row!.id }
  }

  @Get(':id', getText)
  async get({ params }: Input<typeof getText>) {
    const [row] = await this.db.select().from(texts).where(eq(texts.id, params.id))
    if (!row) throw new NotFoundException('No such text')
    return row
  }
}

@Injectable()
export class Counter {
  private db = inject(Database).db

  // A job may run twice, when its worker is killed before it could say that the job is done. This
  // one then writes the same number again.
  @Consume(WordCount, { concurrency: 5 })
  async count({ id }: { id: string }) {
    const [row] = await this.db.select().from(texts).where(eq(texts.id, id))
    if (!row) return
    const words = row.text.split(/\s+/).filter(Boolean).length
    await this.db.update(texts).set({ words }).where(eq(texts.id, id))
  }
}

/** Both have the two endpoints that the probes ask: GET /health/live and GET /health/ready. */
const health = { live: true, ready: true, timeout: 2_000 }

/** The server: it adds jobs and runs none. */
export const options = {
  controllers: [TextController],
  providers: [Database],
  health,
} satisfies AppOptions

/** The worker: it runs jobs, and has no routes but the health endpoints. */
export const workerOptions = {
  providers: [Database, Counter],
  health,
} satisfies AppOptions

const queue = (env: Environment) => queues({ adapter: bullmq({ connection: { url: env.REDIS_URL } }) })

export const buildApp = (env = readEnvironment()) =>
  createApp({ ...options, trustProxy: env.TRUST_PROXY, plugins: [queue(env)] })

export const buildWorker = (env = readEnvironment()) => createApp({ ...workerOptions, plugins: [queue(env)] })
```

## examples/deployment/main.ts

```ts
// The server. In the image: node dist/main.js
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'
import { untilListening } from './boot.js'
import { readEnvironment } from './config.js'

const env = readEnvironment()

await untilListening(async () =>
  listen(await buildApp(env), {
    port: env.PORT,
    // Longer than the balancer keeps an idle connection: 60 seconds for an AWS Application Load Balancer.
    keepAliveTimeout: 65_000,
    // k8s/web.yaml gives these three, together, less than its terminationGracePeriodSeconds.
    shutdownDelay: 5_000, // the balancer stops sending requests; they are served meanwhile
    shutdownTimeout: 10_000, // requests in flight finish
    closeTimeout: 10_000, // the app closes: connections of the queue and the database
  }),
)
```

## examples/deployment/app.test.ts

```ts
import { readdirSync, readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { memoryDatabase } from 'hinojs/drizzle'
import { memoryQueue, queues } from 'hinojs/queue'
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { Counter, options, workerOptions } from './app.js'
import { readEnvironment } from './config.js'
import { Database } from './database.js'

const file = (path: string) => fileURLToPath(new URL(path, import.meta.url))
const database = () => memoryDatabase(Database, { migrations: file('./migrations') })

const post = (text: string) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ text }),
})

// PGlite and the queue in memory belong to one process, so here the two apps are one: the routes of
// the server with the consumer of the worker.
test('a text is stored by a request and counted by a job', async () => {
  const adapter = memoryQueue()
  const app = await createTestApp({
    ...options,
    providers: [Database, Counter],
    plugins: [queues({ adapter })],
    overrides: [await database()],
  })

  const added = await app.request('/texts', post('one two  three'))
  expect(added.status).toBe(202)
  const { id } = (await added.json()) as { id: string }
  await adapter.idle()

  const counted = await app.request(`/texts/${id}`)
  expect(await counted.json()).toEqual({ id, words: 3 })
})

const statuses = async (app: Awaited<ReturnType<typeof createTestApp>>) => [
  (await app.request('/health/live')).status,
  (await app.request('/health/ready')).status,
]

test('server and worker answer both probes, and are not ready once they shut down', async () => {
  for (const part of [options, workerOptions]) {
    const app = await createTestApp({ ...part, plugins: [queues()], overrides: [await database()] })
    expect(await statuses(app)).toEqual([200, 200])
    app.beginShutdown()
    expect(await statuses(app)).toEqual([200, 503])
  }
})

test('the worker has no routes but the probes', async () => {
  const app = await createTestApp({ ...workerOptions, plugins: [queues()], overrides: [await database()] })
  expect((await app.request('/texts', post('one'))).status).toBe(404)
})

test('a variable that is missing stops the start, and is named', () => {
  vi.stubEnv('DATABASE_URL', undefined)
  vi.stubEnv('REDIS_URL', undefined)
  expect(() => readEnvironment()).toThrow(/DATABASE_URL.*\n.*REDIS_URL/)
  vi.unstubAllEnvs()
})

// The two are in different files, and only a kill in the middle of a request would show that they
// no longer fit.
test('the grace period of each manifest is longer than the shutdown of its process', () => {
  const number = (text: string, pattern: RegExp) => Number(pattern.exec(text)?.[1]?.replace('_', '') ?? 0)
  for (const [code, manifest] of [
    ['main.ts', 'web.yaml'],
    ['worker.ts', 'worker.yaml'],
  ]) {
    const source = readFileSync(file(`./${code}`), 'utf8')
    const shutdown =
      number(source, /shutdownDelay: ([\d_]+)/) +
      number(source, /shutdownTimeout: ([\d_]+)/) +
      number(source, /closeTimeout: ([\d_]+)/)
    const grace = number(readFileSync(file(`./k8s/${manifest}`), 'utf8'), /GracePeriodSeconds: (\d+)/)
    const telemetry = 10_000 // docs/opentelemetry.md, "The end"
    expect(shutdown).toBeGreaterThan(0)
    expect(grace * 1000).toBeGreaterThanOrEqual(shutdown + telemetry)
  }
})

test('every manifest starts the same version of the image', () => {
  const images = readdirSync(file('./k8s')).flatMap((name) =>
    [...readFileSync(file(`./k8s/${name}`), 'utf8').matchAll(/image: (texts:\S+)/g)].map(
      ([, image]) => image,
    ),
  )
  expect(images).toHaveLength(3)
  expect(new Set(images).size).toBe(1)
})
```

## examples/deployment/boot.ts

```ts
/**
 * Lets a SIGTERM end the process while the app is still being made. In a container `node` is process
 * 1, and Linux gives process 1 no signal that it does not listen to. `listen()` listens once the app
 * runs; a signal that came before would be lost, and the pod killed when its grace period is over.
 */
export async function untilListening<T>(boot: () => Promise<T>): Promise<T> {
  const stop = () => process.exit(143) // what a process that SIGTERM ended has: 128 + 15
  process.on('SIGTERM', stop)
  try {
    return await boot()
  } finally {
    process.off('SIGTERM', stop)
  }
}
```

## examples/deployment/config.ts

```ts
// The settings of a process are environment variables. The platform gives them: a ConfigMap and a
// Secret in Kubernetes, Secrets Manager or Key Vault behind them in a cloud.
import { createConfig, parseConfig } from 'hinojs'
import { z } from 'zod'

const environment = z.object({
  DATABASE_URL: z.url(),
  REDIS_URL: z.url(),
  PORT: z.coerce.number().int().default(3000),
  /** How many proxies are in front of the app: docs/rate-limiting.md, "The client's address". */
  TRUST_PROXY: z.coerce.number().int().min(0).default(0),
})
export type Environment = z.infer<typeof environment>

/** For the providers. A variable that is missing or wrong stops the boot, and the error names it. */
export const Env = createConfig(environment, { name: 'environment' })

/** For what is needed before there is an app: the port, and the address of Redis. */
export const readEnvironment = () => parseConfig(environment, { name: 'environment' })
```

## examples/deployment/database.ts

```ts
import { drizzle } from 'drizzle-orm/node-postgres'
import { inject } from 'hinojs'
import { defineDatabase } from 'hinojs/drizzle'
import { Env } from './config.js'
import { relations } from './schema.js'

// It has a health check, `select 1`, so a pod whose database is down is not ready.
export const { Database } = defineDatabase(relations, () =>
  drizzle({
    connection: {
      connectionString: inject(Env).DATABASE_URL,
      // Each pod has a pool of its own: all of them together must fit in the server's
      // `max_connections`, also during a rolling update, when there are more pods.
      max: 10,
      // Without it a request waits for ever for a database that does not answer.
      connectionTimeoutMillis: 5_000,
      statement_timeout: 10_000,
    },
    relations,
  }),
)
```

## examples/deployment/drizzle.config.ts

```ts
// Read by Drizzle Kit only (`drizzle-kit generate`, `check`), never by the application. Run it from
// this folder. The image has no Drizzle Kit: there `migrate.ts` applies the migrations.
import { defineConfig } from 'drizzle-kit'

export default defineConfig({
  dialect: 'postgresql',
  schema: './schema.ts',
  out: './migrations',
  dbCredentials: { url: process.env.DATABASE_URL! },
})
```

## examples/deployment/migrate.ts

```ts
// Applies the migrations, before a new version starts. In the image: node dist/migrate.js
import { drizzle } from 'drizzle-orm/node-postgres'
import { migrate } from 'drizzle-orm/node-postgres/migrator'
import { readEnvironment } from './config.js'

// Drizzle Kit is a development dependency, so it is not in the image: this is `drizzle-kit migrate`
// with the ORM alone. It has a connection of its own and not the `Database` of the app, whose
// `statement_timeout` would cut a long migration.
const db = drizzle(readEnvironment().DATABASE_URL)
try {
  await migrate(db, { migrationsFolder: './migrations' })
  console.log('The migrations are applied')
} finally {
  await db.$client.end() // an error goes on from here, and makes the exit code 1
}
```

## examples/deployment/schema.ts

```ts
// The tables. Drizzle Kit reads this file to write the migrations, so it imports nothing of the app.
import { defineRelations } from 'drizzle-orm'
import { integer, pgTable, text, uuid } from 'drizzle-orm/pg-core'

export const texts = pgTable('texts', {
  id: uuid().primaryKey().defaultRandom(),
  text: text().notNull(),
  /** Empty until a worker has counted. */
  words: integer(),
})

export const relations = defineRelations({ texts })
```

## examples/deployment/worker.ts

```ts
// The worker. In the image: node dist/worker.js
import { listen } from 'hinojs/node'
import { buildWorker } from './app.js'
import { untilListening } from './boot.js'
import { readEnvironment } from './config.js'

const env = readEnvironment()

// It listens for the probes alone. No balancer sends it requests, so there is no `shutdownDelay`.
await untilListening(async () =>
  listen(await buildWorker(env), {
    port: env.PORT,
    shutdownTimeout: 5_000,
    // Longer than the longest job takes: after a signal no new job begins, and those that run finish.
    closeTimeout: 30_000,
  }),
)
```
