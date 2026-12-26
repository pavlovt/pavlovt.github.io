# Example: middleware

Middleware: CORS, security headers, request ids and ETags from Hono, a middleware class that uses a service, and secrets kept out of the log.

## examples/middleware/app.ts

```ts
/**
 * Middleware: CORS, security headers, request ids and ETags from Hono, a middleware class that
 * uses a service, and secrets kept out of the log.
 *
 * Guide: docs/middleware.md
 *
 * Not like Nest: no `helmet` or `app.enableCors()`, and no `configure(consumer)` in a
 * module. Hino builds none of these: Hono has the middleware, and `@Use()` or
 * `createApp({ middleware })` attaches it. An interceptor becomes a
 * middleware class with `use(c, next)`.
 */
import {
  type AppOptions,
  BodyLimit,
  ConsoleLogger,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  Logger,
  type Middleware,
  Post,
  Use,
} from 'hinojs'
import type { Context, Next } from 'hono'
import { cors } from 'hono/cors'
import { etag } from 'hono/etag'
import { requestId } from 'hono/request-id'
import { secureHeaders } from 'hono/secure-headers'

@Injectable()
export class AuditLog {
  readonly lines: string[] = []
}

// Middleware as a class can inject. Code after `next()` runs once the handler has answered.
@Injectable()
export class Audit implements Middleware {
  private log = inject(AuditLog)
  private logger = inject(Logger)

  async use(c: Context, next: Next) {
    await next()
    this.log.lines.push(`${c.req.method} ${c.req.path} ${c.res.status} ${c.get('requestId')}`)
    // Fields with a name that says secret are written as `[redacted]`, at any depth.
    this.logger.info('upload', { from: c.req.header('x-user-email'), status: c.res.status })
  }
}

// Order: app middleware, then the controller's, then the route's, then guards and the handler.
@Controller('uploads')
@Use(etag()) // every route of this controller
export class UploadController {
  @Get()
  list() {
    return []
  }

  @Post()
  @Use(Audit) // this route only
  @BodyLimit(1024) // not middleware: Hino's own limit, answered with a 413 problem document
  async upload(_input: Input, c: Context) {
    return { bytes: (await c.req.text()).length }
  }
}

export const options = {
  controllers: [UploadController],
  // A list of names of your own takes the place of the default one, so it names secrets too.
  logger: new ConsoleLogger({ redact: /password|secret|token|authorization|cookie|from|email/i }),
  // Every request the app answers, also a 404. CORS belongs here and not on a controller:
  // the browser's preflight is an OPTIONS request, which matches no controller route.
  middleware: [requestId(), secureHeaders(), cors({ origin: 'https://app.example.com' })],
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/middleware/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/middleware/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test, vi } from 'vitest'
import { AuditLog, options } from './app.js'

const upload = (text: string) => ({
  method: 'POST',
  headers: { 'content-length': String(text.length), 'x-request-id': 'request-1' },
  body: text,
})

test('app, controller and route middleware all run', async () => {
  const app = await createTestApp(options)

  const response = await app.request('/uploads', upload('hello'))
  expect(await response.json()).toEqual({ bytes: 5 })
  expect(response.headers.get('x-request-id')).toBe('request-1') // requestId(), on the app
  expect(response.headers.get('x-frame-options')).toBe('SAMEORIGIN') // secureHeaders(), on the app
  expect(app.get(AuditLog).lines).toEqual(['POST /uploads 201 request-1']) // Audit, on the route

  const list = await app.request('/uploads')
  expect(list.headers.get('etag')).toBeTruthy() // etag(), on the controller

  const preflight = await app.request('/uploads', {
    method: 'OPTIONS',
    headers: { origin: 'https://app.example.com', 'access-control-request-method': 'POST' },
  })
  expect(preflight.headers.get('access-control-allow-origin')).toBe('https://app.example.com')

  // App middleware also runs when no route matches.
  expect((await app.request('/nowhere')).headers.get('x-frame-options')).toBe('SAMEORIGIN')
})

test('a body over the limit is a 413 problem document', async () => {
  const app = await createTestApp(options)

  const response = await app.request('/uploads', upload('x'.repeat(2000)))
  expect(response.status).toBe(413)
  expect(response.headers.get('content-type')).toBe('application/problem+json')
  expect(await response.json()).toMatchObject({ detail: 'The request body may be 1024 bytes at most' })
})

test('a field on the list is not written to the log', async () => {
  const write = vi.spyOn(console, 'log').mockImplementation(() => {})
  const app = await createTestApp(options)
  await app.request('/uploads', { method: 'POST', body: 'x', headers: { 'x-user-email': 'ada@example.com' } })
  const written = write.mock.calls.map(([line]) => String(line)).join('')
  write.mockRestore()
  expect(written).toContain('[redacted]')
  expect(written).not.toContain('ada@example.com')
})
```
