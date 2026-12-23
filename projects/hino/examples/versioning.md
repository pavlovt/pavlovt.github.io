# Example: versioning

API versions: two versions of a controller side by side, and one route that both share.

## examples/versioning/app.ts

```ts
/**
 * API versions: two versions of a controller side by side, and one route that both share.
 *
 * Guide: docs/controllers.md, section "API versions"
 *
 * Not like Nest: no `app.enableVersioning()` after the app exists. `versioning` is an option
 * of `createApp`, and the app does not start when a controller has a version without it.
 * The decorators are Nest's: `@Controller({ path, version })` and `@Version()`. The version
 * is a string, and `VERSION_NEUTRAL` is simply a route without one.
 */
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  Injectable,
  inject,
  Version,
  type Versioning,
} from 'hinojs'

@Injectable()
export class UserStore {
  all = () => [{ id: 1, firstName: 'Ada', lastName: 'Lovelace' }]
}

// Version 1 answered with one `name` field. It stays as it is for the clients that use it.
@Controller({ path: 'users', version: '1' })
export class UsersV1Controller {
  private users = inject(UserStore)

  @Get()
  list() {
    return this.users.all().map((user) => ({ id: user.id, name: `${user.firstName} ${user.lastName}` }))
  }
}

@Controller({ path: 'users', version: '2' })
export class UsersV2Controller {
  private users = inject(UserStore)

  @Get()
  list() {
    return this.users.all()
  }
}

@Controller('reports')
export class ReportController {
  // One handler for both versions. `@Version` on a route replaces the controller's version.
  @Get('users')
  @Version(['1', '2'])
  users() {
    return { users: 1 }
  }

  // No version: not versioned. With path versioning it is `/reports/status`, and with a
  // version header it answers whatever the header says, also when there is none.
  @Get('status')
  status() {
    return { ok: true }
  }
}

export const options = {
  controllers: [UsersV1Controller, UsersV2Controller, ReportController],
} satisfies AppOptions

// `{ type: 'path' }`: GET /v1/users and GET /v2/users.
// `{ type: 'header', header: 'x-api-version' }`: GET /users with the header `x-api-version: 2`.
// `{ type: 'media-type' }`: GET /users with `Accept: application/json;v=2`.
export const buildApp = (versioning: Versioning = { type: 'path' }) => createApp({ ...options, versioning })
```

## examples/versioning/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

// Try: curl localhost:3000/v1/users, then curl localhost:3000/v2/users
await listen(await buildApp(), { port: 3000 })
```

## examples/versioning/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options } from './app.js'

test('with path versioning, each version has its own path', async () => {
  const app = await createTestApp({ ...options, versioning: { type: 'path' } })

  expect(await (await app.request('/v1/users')).json()).toEqual([{ id: 1, name: 'Ada Lovelace' }])
  expect(await (await app.request('/v2/users')).json()).toEqual([
    { id: 1, firstName: 'Ada', lastName: 'Lovelace' },
  ])
  expect((await app.request('/v1/reports/users')).status).toBe(200)
  expect((await app.request('/v2/reports/users')).status).toBe(200)
  // A route without a version has none in its path.
  expect((await app.request('/reports/status')).status).toBe(200)
  expect((await app.request('/users')).status).toBe(404)
})

test('with header versioning, one path answers with the version the request names', async () => {
  const app = await createTestApp({ ...options, versioning: { type: 'header', header: 'x-api-version' } })
  const version = (value: string) => ({ headers: { 'x-api-version': value } })

  expect(await (await app.request('/users', version('1'))).json()).toEqual([{ id: 1, name: 'Ada Lovelace' }])
  expect(await (await app.request('/users', version('2'))).json()).toMatchObject([{ firstName: 'Ada' }])
  // No version, or one that no route has: 404, unless a route without a version is there.
  expect((await app.request('/users')).status).toBe(404)
  expect((await app.request('/users', version('3'))).status).toBe(404)
  expect((await app.request('/reports/status')).status).toBe(200)

  // The route table has one row for each version of a route.
  const table = app.routes().map((route) => `${route.path} ${route.version ?? '-'}`)
  expect(table).toEqual(['/users 1', '/users 2', '/reports/users 1', '/reports/users 2', '/reports/status -'])
})
```
