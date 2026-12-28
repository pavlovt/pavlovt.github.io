# Example: basic-api

A small API that uses the features together: configuration, a service, a global guard with a public route, validated routes, a health endpoint, shutdown and OpenAPI.

## examples/basic-api/app.ts

```ts
/**
 * A small API that uses the features together: configuration, a service, a global guard
 * with a public route, validated routes, a health endpoint, shutdown and OpenAPI.
 *
 * Guides: docs/getting-started.md, then the guide of each feature. The other examples
 * show one feature each.
 *
 * Not like Nest: no `AppModule`. The app is the list of controllers below, and every
 * service is found through `inject()`.
 */
import {
  type AppOptions,
  type CanActivate,
  ConflictException,
  Controller,
  createApp,
  createConfig,
  Delete,
  type ExecutionContext,
  Get,
  type HealthIndicator,
  HttpCode,
  Injectable,
  type Input,
  inject,
  Logger,
  NotFoundException,
  type OnApplicationShutdown,
  Post,
  Public,
  UnauthorizedException,
} from 'hinojs'
import { openapi } from 'hinojs/openapi'
import { requestId } from 'hono/request-id'
import { z } from 'zod'

// Configuration: read from the environment and checked once, at boot.
export const Env = createConfig(
  z.object({
    PORT: z.coerce.number().default(3000),
    API_TOKEN: z.string().min(8).default('change-me-please'),
  }),
  { name: 'environment' },
)

// A service. Any class with @Injectable() can be injected; nothing needs to be registered.
const User = z.object({ id: z.number(), email: z.email(), name: z.string() })
type User = z.infer<typeof User>

@Injectable()
export class UserStore implements HealthIndicator, OnApplicationShutdown {
  private logger = inject(Logger)
  private users = new Map<number, User & { passwordHash: string }>()
  private nextId = 1

  list(): User[] {
    return [...this.users.values()]
  }

  find(id: number) {
    return this.users.get(id)
  }

  create(input: { email: string; name: string }) {
    if (this.list().some((user) => user.email === input.email)) {
      throw new ConflictException({ detail: 'That email is already registered', field: 'email' })
    }
    const user = { id: this.nextId++, ...input, passwordHash: 'never-sent-to-clients' }
    this.users.set(user.id, user)
    return user
  }

  remove(id: number): boolean {
    return this.users.delete(id)
  }

  checkHealth() {
    return { users: this.users.size }
  }

  onApplicationShutdown(signal?: string) {
    this.logger.info('User store closed', { signal })
  }
}

// A guard. Registered globally below, so every route needs a token unless it is @Public().
@Injectable()
export class TokenGuard implements CanActivate {
  private env = inject(Env)

  canActivate(context: ExecutionContext) {
    if (context.c.req.header('authorization') !== `Bearer ${this.env.API_TOKEN}`) {
      throw new UnauthorizedException('Send the API token as a Bearer token', {
        headers: { 'www-authenticate': 'Bearer' },
      })
    }
    return true
  }
}

// Schemas are declared once per route and drive validation, handler types and the response shape.
const byId = { params: z.object({ id: z.coerce.number().int().positive() }), response: User }
const createUser = { body: z.object({ email: z.email(), name: z.string().min(1) }), response: User }
const listUsers = { response: z.array(User) }

@Controller('users')
export class UserController {
  private users = inject(UserStore)

  @Get('', listUsers)
  list() {
    return this.users.list()
  }

  @Get(':id', byId)
  get({ params }: Input<typeof byId>) {
    const user = this.users.find(params.id)
    if (!user) throw new NotFoundException(`No user with id ${params.id}`)
    return user // passwordHash is removed by the response schema
  }

  @Post('', createUser)
  create({ body }: Input<typeof createUser>) {
    return this.users.create(body)
  }

  @Delete(':id', { params: byId.params })
  @HttpCode(204)
  remove({ params }: Input<{ params: typeof byId.params }>) {
    if (!this.users.remove(params.id)) throw new NotFoundException(`No user with id ${params.id}`)
  }
}

@Controller()
export class RootController {
  @Public()
  @Get()
  index() {
    return { name: 'hino basic-api example', docs: 'https://github.com/pavlovt/hino' }
  }
}

export const options = {
  controllers: [RootController, UserController],
  guards: [TokenGuard],
  middleware: [requestId()],
  requireGuards: true,
  health: true,
  plugins: [
    openapi({
      info: { title: 'Hino example API', version: '1.0.0' },
      securitySchemes: { bearer: { type: 'http', scheme: 'bearer' } },
      security: [{ bearer: [] }],
      ui: 'docs',
      // A browser sends no token when it opens a page, so the guard above would refuse everybody.
      public: true,
    }),
  ],
} satisfies AppOptions

export const buildApp = (extra: Partial<AppOptions> = {}) => createApp({ ...options, ...extra })
```

## examples/basic-api/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp, Env } from './app.js'

const app = await buildApp()
await listen(app, { port: app.get(Env).PORT })
```

## examples/basic-api/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Env, options } from './app.js'

const env = { provide: Env, useValue: { PORT: 0, API_TOKEN: 'test-token' } }
const signedIn = { authorization: 'Bearer test-token' }
const json = { ...signedIn, 'content-type': 'application/json' }

test('the public route needs no token, every other route does', async () => {
  const app = await createTestApp({ ...options, overrides: [env] })

  expect((await app.request('/')).status).toBe(200)
  expect((await app.request('/users')).status).toBe(401)
  expect(await (await app.request('/users', { headers: signedIn })).json()).toEqual([])
  await app.close()
})

test('a user is created, read without its password hash, and removed', async () => {
  const app = await createTestApp({ ...options, overrides: [env] })
  const body = JSON.stringify({ email: 'ada@example.com', name: 'Ada' })

  const created = await app.request('/users', { method: 'POST', headers: json, body })
  expect(created.status).toBe(201)
  expect(await created.json()).toEqual({ id: 1, email: 'ada@example.com', name: 'Ada' })

  const again = await app.request('/users', { method: 'POST', headers: json, body })
  expect(again.status).toBe(409)
  expect(await again.json()).toMatchObject({ title: 'Conflict', field: 'email' })

  const invalid = await app.request('/users', { method: 'POST', headers: json, body: '{"email":"nope"}' })
  expect(invalid.status).toBe(400)

  expect((await app.request('/users/1', { method: 'DELETE', headers: signedIn })).status).toBe(204)
  expect((await app.request('/users/1', { headers: signedIn })).status).toBe(404)
  await app.close()
})

test('health and the OpenAPI document are served', async () => {
  const app = await createTestApp({ ...options, overrides: [env] })

  expect(await (await app.request('/health')).json()).toMatchObject({ status: 'ok' })
  const document = (await (await app.request('/openapi.json')).json()) as { paths: object }
  expect(Object.keys(document.paths)).toEqual(expect.arrayContaining(['/users', '/users/{id}']))
  await app.close()
})
```
