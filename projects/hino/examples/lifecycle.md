# Example: lifecycle

Lifecycle: code that runs at startup and shutdown, health endpoints for liveness and readiness, a graceful shutdown, and logs with the request id.

## examples/lifecycle/app.ts

```ts
/**
 * Lifecycle: code that runs at startup and shutdown, health endpoints for liveness and
 * readiness, a graceful shutdown, and logs with the request id.
 *
 * Guide: docs/lifecycle.md
 *
 * Not like Nest: only `OnApplicationBootstrap` and `OnApplicationShutdown` exist; there is
 * no `OnModuleInit` or `OnModuleDestroy`, because there are no modules. There is no
 * `app.enableShutdownHooks()` and no `@nestjs/terminus`: `listen()` handles the signals,
 * and any provider with `checkHealth()` is part of the health endpoints. The logger is not
 * tied to a request by itself: `logger.forRequest(c)` gives the one that carries its id.
 */
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  type HealthIndicator,
  Injectable,
  type Input,
  inject,
  Logger,
  type OnApplicationBootstrap,
  type OnApplicationShutdown,
} from 'hinojs'
import type { Context } from 'hono'
import { requestId } from 'hono/request-id'

@Injectable()
export class Database implements OnApplicationBootstrap, OnApplicationShutdown, HealthIndicator {
  // child() adds its fields to every line this class writes.
  private logger = inject(Logger).child({ part: 'database' })
  connected = false

  // Runs once every provider exists. A provider starts before the ones that inject it.
  async onApplicationBootstrap() {
    this.connected = true
    this.logger.info('Database connected')
  }

  // Runs on app.close(), in reverse order: after the providers that inject this one.
  async onApplicationShutdown(signal?: string) {
    this.connected = false
    this.logger.info('Database closed', { signal })
  }

  // Throw or return false when down. An object is shown as detail.
  checkHealth() {
    if (!this.connected) throw new Error('not connected')
    return { connections: 1 }
  }
}

@Injectable()
export class Cache implements OnApplicationBootstrap, OnApplicationShutdown {
  private database = inject(Database) // so Database starts first and stops last
  entries = 0

  onApplicationBootstrap() {
    this.entries = this.database.connected ? 3 : 0
  }

  onApplicationShutdown() {
    this.entries = 0
  }
}

@Controller('cache')
export class CacheController {
  private cache = inject(Cache)
  private logger = inject(Logger)

  @Get()
  show(_input: Input, c: Context) {
    // The line carries `requestId`, like the access log's line for the same request.
    this.logger.forRequest(c).info('Cache read', { entries: this.cache.entries })
    return { entries: this.cache.entries }
  }
}

export const options = {
  controllers: [CacheController],
  // GET /health/live: 200 while the process answers; it runs no check. For a liveness probe.
  // GET /health/ready: every checkHealth(), and 503 once the app starts to close. For a
  // readiness probe. `health: true` is one endpoint, GET /health, that runs the checks.
  health: { live: true, ready: true },
  middleware: [requestId()], // gives each request an id, from X-Request-Id or a new one
  // One line per request: method, path, status, duration. Probes are left out.
  accessLog: { skip: (c) => c.req.path.startsWith('/health') },
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/lifecycle/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

// On SIGTERM or SIGINT, listen() first makes GET /health/ready answer 503 and waits
// `shutdownDelay`, so the load balancer stops sending requests. Then it stops accepting
// connections, lets running requests finish for up to `shutdownTimeout`, and calls
// app.close(), which runs the shutdown hooks.
// Only this machine can call it, behind a proxy on the same one; and a request has a minute to
// arrive, so that a slow sender does not hold a connection.
await listen(await buildApp(), {
  port: 3000,
  hostname: '127.0.0.1',
  requestTimeout: 60_000,
  shutdownDelay: 5_000,
  shutdownTimeout: 10_000,
})
```

## examples/lifecycle/app.test.ts

```ts
import { type LogFields, Logger } from 'hinojs'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Cache, Database, options } from './app.js'

test('hooks run at boot and on close, and the health endpoints report', async () => {
  const app = await createTestApp(options)

  // Bootstrap hooks have run, in dependency order: the cache saw a connected database.
  expect(await (await app.request('/cache')).json()).toEqual({ entries: 3 })

  expect((await app.request('/health/live')).status).toBe(200)
  const ready = await app.request('/health/ready')
  expect(ready.status).toBe(200)
  expect(await ready.json()).toEqual({
    status: 'ok',
    checks: { Database: { status: 'up', detail: { connections: 1 } } },
  })

  // A check that throws means down: not ready, but still alive.
  app.get(Database).connected = false
  const down = await app.request('/health/ready')
  expect(down.status).toBe(503)
  expect(await down.json()).toMatchObject({ status: 'error', checks: { Database: { status: 'down' } } })
  expect((await app.request('/health/live')).status).toBe(200)
  app.get(Database).connected = true

  await app.close('SIGTERM')
  expect(app.get(Database).connected).toBe(false)
  expect(app.get(Cache).entries).toBe(0)

  // A closing app is not ready, whatever the checks would say.
  const closing = await app.request('/health/ready')
  expect(closing.status).toBe(503)
  expect(await closing.json()).toEqual({ status: 'closing', checks: {} })
})

class Lines extends Logger {
  lines: Array<{ message: string; fields: LogFields | undefined }> = []
  debug() {}
  info(message: string, fields?: LogFields) {
    this.lines.push({ message, fields })
  }
  warn() {}
  error() {}
}

test('the lines of one request carry its id, and probes are not in the access log', async () => {
  const logger = new Lines()
  const app = await createTestApp({ ...options, logger })
  logger.lines = [] // drop the lines of the boot

  await app.request('/health/live')
  await app.request('/cache', { headers: { 'x-request-id': 'req-1' } })

  expect(logger.lines).toEqual([
    { message: 'Cache read', fields: { requestId: 'req-1', entries: 3 } },
    {
      message: 'Request',
      fields: {
        requestId: 'req-1',
        method: 'GET',
        path: '/cache',
        status: 200,
        duration: expect.any(Number),
      },
    },
  ])
  expect(app.get(Database)).toBeDefined()
})
```
