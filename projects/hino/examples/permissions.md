# Example: permissions

Permissions: who may do what, and to which record. One function of the application decides, and is asked twice: @Permission('order', 'update') asks before the handler whether the caller may update any order at all, and the handler asks about this order, once it is loaded.

## examples/permissions/app.ts

```ts
/**
 * Permissions: who may do what, and to which record. One function of the application decides, and
 * is asked twice: `@Permission('order', 'update')` asks before the handler whether the caller may
 * update any order at all, and the handler asks about this order, once it is loaded.
 *
 * Guide: docs/permissions.md
 *
 * Not like Nest: no `PoliciesGuard`, no `@CheckPolicies()` and no ability factory. The decorator
 * brings its own guard. The rule is a plain function here; CASL or another engine goes behind it.
 */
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
import { auth, definePermissions } from 'hinojs/auth'
import type { Context } from 'hono'
import { z } from 'zod'

export interface User {
  id: number
  role: 'admin' | 'member'
}
export interface Order {
  id: number
  owner: number
  note: string
  refunded: boolean
}

// The kinds of things, what can be done to them, and what one of them is. All of it is types:
// `@Permission('order', 'udpate')` does not compile, and neither does a check without its order.
type Can = {
  order: { actions: 'read' | 'update' | 'refund'; subject: Order }
  report: { actions: 'read' }
}
export const { Permission, Access, decide } = definePermissions<Can>()

/**
 * The rule, in one place. `decide` gives `need` its type. Without a `subject` the question is about
 * some order, not about this one.
 */
export const permits = (user: User) =>
  decide((need) => {
    if (user.role === 'admin') return true
    // What a user may do, by name. All else is refused, also an action that is added next year.
    if (need.resource === 'order' && (need.action === 'read' || need.action === 'update')) {
      return need.subject === undefined || need.subject.owner === user.id
    }
    return false
  })

@Injectable()
export class Orders {
  private rows: Order[] = [
    { id: 1, owner: 2, note: '', refunded: false },
    { id: 2, owner: 3, note: '', refunded: false },
  ]

  all() {
    return this.rows
  }

  get(id: number): Order {
    const order = this.rows.find((row) => row.id === id)
    if (!order) throw new NotFoundException()
    return order
  }
}

const one = { params: z.object({ id: z.coerce.number() }) }
const edit = { ...one, body: z.object({ note: z.string() }) }

@Controller('orders')
export class OrderController {
  private orders = inject(Orders)
  private access = inject(Access)

  // A list has no one record to ask about. With a database, put the rule in the query.
  @Permission('order', 'read')
  @Get()
  async list(_input: Input, c: Context) {
    const may = await this.access.of(c)
    return this.orders.all().filter((order) => may.can('order', 'read', order))
  }

  @Permission('order', 'read')
  @Get(':id', one)
  read({ params }: Input<typeof one>, c: Context) {
    return this.order(c, params.id, 'read')
  }

  @Permission('order', 'update')
  @Patch(':id', edit)
  async update({ params, body }: Input<typeof edit>, c: Context) {
    const order = await this.order(c, params.id, 'update')
    order.note = body.note
    return order
  }

  @Permission('order', 'refund')
  @Post(':id/refund', one)
  async refund({ params }: Input<typeof one>, c: Context) {
    const order = await this.order(c, params.id, 'refund')
    order.refunded = true
    return order
  }

  /** The one way to an order in this controller: loaded and asked about, so no route can forget. */
  private async order(c: Context, id: number, action: Can['order']['actions']): Promise<Order> {
    const order = this.orders.get(id)
    const may = await this.access.of(c)
    may.require('order', action, order)
    return order
  }
}

@Controller('reports')
export class ReportController {
  @Permission('report', 'read')
  @Get()
  sales() {
    return { sold: 2 }
  }
}

// In place of a table of users: the token is the name. See the example auth-jwt for real tokens.
// A Map, and not an object: every object has a `constructor`, which would be a user too.
const users = new Map<string, User>([
  ['ada', { id: 1, role: 'admin' }],
  ['bob', { id: 2, role: 'member' }],
])

export const options = {
  controllers: [OrderController, ReportController],
  plugins: [
    auth<User>({
      authenticator: () => ({
        challenge: 'Bearer',
        authenticate: (c) => users.get(c.req.header('authorization')?.replace('Bearer ', '') ?? ''),
      }),
      // This function runs at boot, where it can inject, and `permits` once for a request.
      permissions: () => permits,
    }),
  ],
  requireGuards: true,
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/permissions/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/permissions/app.test.ts

```ts
import { signedInAs } from 'hinojs/auth'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options, permits, type User } from './app.js'

const as = (user: User | null) => createTestApp({ ...options, overrides: [signedInAs(user)] })
const admin: User = { id: 1, role: 'admin' }
const bob: User = { id: 2, role: 'member' }
const stranger: User = { id: 9, role: 'member' }

const patch = {
  method: 'PATCH',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ note: 'Ring twice' }),
}

test('the owner may update an order, and nobody else but an admin', async () => {
  const app = await as(bob)
  expect((await app.request('/orders/1', patch)).status).toBe(200)
  expect((await app.request('/orders/2', patch)).status).toBe(403)
  expect(await (await app.request('/orders')).json()).toMatchObject([{ id: 1 }])

  expect((await (await as(admin)).request('/orders/2', patch)).status).toBe(200)
  expect((await (await as(null)).request('/orders/1', patch)).status).toBe(401)
})

test('what a member may do to no order is refused before the handler', async () => {
  const app = await as(bob)
  expect((await app.request('/orders/1/refund', { method: 'POST' })).status).toBe(403)
  // Not a 404: the handler, which looks for the order, has not run.
  expect((await app.request('/orders/99/refund', { method: 'POST' })).status).toBe(403)
  expect((await app.request('/reports')).status).toBe(403)
  expect((await (await as(admin)).request('/orders/1/refund', { method: 'POST' })).status).toBe(201)
})

// The mistake to look for: a route that has the decorator and does not ask about its record.
test('no route gives an order to a stranger', async () => {
  const app = await as(stranger)
  const routes = app.routes().filter((route) => route.path.includes(':id'))
  expect(routes).toHaveLength(3)
  for (const { method, path } of routes) {
    const init = method === 'GET' ? {} : { ...patch, method }
    expect((await app.request(path.replace(':id', '1'), init)).status, `${method} ${path}`).toBe(403)
  }
})

test('the rule is a function, so it is tested without an app', () => {
  const order = { id: 1, owner: 2, note: '', refunded: false }
  expect(permits(bob)({ resource: 'order', action: 'read' })).toBe(true)
  expect(permits(bob)({ resource: 'order', action: 'read', subject: order })).toBe(true)
  expect(permits(stranger)({ resource: 'order', action: 'read', subject: order })).toBe(false)
})

test('a token is a name of the table, and nothing else', async () => {
  const app = await createTestApp(options)
  const status = async (token: string) =>
    (await app.request('/orders', { headers: { authorization: `Bearer ${token}` } })).status
  expect(await status('bob')).toBe(200)
  for (const token of ['constructor', '__proto__', 'toString']) expect(await status(token), token).toBe(401)
})
```
