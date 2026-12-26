# Example: own-server

Beside plain Hono, on your own server: routers that you already have are mounted behind the guards, and main.ts starts the server itself with Hino's graceful shutdown.

## examples/own-server/app.ts

```ts
/**
 * Beside plain Hono, on your own server: routers that you already have are mounted behind the
 * guards, and `main.ts` starts the server itself with Hino's graceful shutdown.
 *
 * Guides: docs/guards.md (mounted routers) and docs/lifecycle.md (your own server)
 *
 * Not like Nest: no `app.use()` of an Express router that the guards do not see. A router in
 * `mount` is behind the app's guards, unless it says that it is `public`.
 */
import {
  All,
  type AppOptions,
  type CanActivate,
  Controller,
  createApp,
  type ExecutionContext,
  Get,
  Injectable,
  inject,
  Options,
  Public,
  UnauthorizedException,
} from 'hinojs'
import { Hono } from 'hono'

@Injectable()
export class Visits {
  count = 0
}

export class KeyGuard implements CanActivate {
  canActivate({ c }: ExecutionContext) {
    // A development default would be a key that everyone knows: without the variable, nobody gets in.
    const key = process.env.API_KEY
    if (!key || c.req.header('x-api-key') !== key) throw new UnauthorizedException('Send x-api-key')
    return true
  }
}

// Stands for the router of an old service or of a library. It needs a provider, so it is made
// by a function, which Hino calls at boot.
const reports = () => {
  const visits = inject(Visits)
  return new Hono().get('/visits', (c) => c.json({ visits: visits.count }))
}

@Controller('pages')
export class PageController {
  private visits = inject(Visits)

  @Public()
  @Get()
  read() {
    this.visits.count++
    return { title: 'Hello' }
  }

  // HEAD comes with GET. For OPTIONS, and for any method, there are decorators too.
  @Public()
  @Options()
  allowed() {
    return { methods: ['GET', 'HEAD', 'OPTIONS'] }
  }

  @Public()
  @All('echo')
  echo() {
    return { ok: true }
  }
}

export const options = {
  controllers: [PageController],
  providers: [Visits],
  // For the controllers and the mounted routers: /api/pages, /api/reports/visits.
  prefix: 'api',
  guards: [KeyGuard],
  mount: [
    { path: 'reports', router: reports },
    { path: 'ping', router: new Hono().get('/', (c) => c.text('pong')), public: true },
  ],
  // A path without a route asks the guards first, so a stranger cannot tell which routes exist.
  guardUnknownPaths: true,
  requireGuards: true,
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/own-server/main.ts

```ts
import { serve } from '@hono/node-server'
import { gracefulShutdown, websocket } from 'hinojs/node'
import { buildApp } from './app.js'

const app = await buildApp()
// `listen()` does all of this. Use it unless you have to set up the server yourself.
const ws = await websocket(app) // nothing, when no route is a WebSocket
const server = serve({
  fetch: app.fetch,
  port: Number(process.env.PORT ?? 3000),
  hostname: '127.0.0.1',
  ...(ws ? { websocket: ws } : {}),
})
gracefulShutdown(app, server, { shutdownDelay: 1_000, shutdownTimeout: 10_000, closeTimeout: 5_000 })
```

## examples/own-server/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { afterEach, expect, test, vi } from 'vitest'
import { options } from './app.js'

afterEach(() => vi.unstubAllEnvs())

const key = { headers: { 'x-api-key': 'a-key-for-tests' } }

test('mounted routers are behind the guards, unless public', async () => {
  vi.stubEnv('API_KEY', 'a-key-for-tests')
  const app = await createTestApp(options)

  await app.request('/api/pages')
  expect((await app.request('/api/reports/visits')).status).toBe(401)
  expect(await (await app.request('/api/reports/visits', key)).json()).toEqual({ visits: 1 })
  expect(await (await app.request('/api/ping')).text()).toBe('pong')
})

test('OPTIONS and any method', async () => {
  const app = await createTestApp(options)
  expect((await app.request('/api/pages', { method: 'OPTIONS' })).status).toBe(200)
  expect((await app.request('/api/pages/echo', { method: 'PUT' })).status).toBe(200)
})

test('a path that has no route is not told apart for a stranger', async () => {
  vi.stubEnv('API_KEY', 'a-key-for-tests')
  const app = await createTestApp(options)
  expect((await app.request('/api/nothing')).status).toBe(401)
  expect((await app.request('/api/nothing', key)).status).toBe(404)
})
```
