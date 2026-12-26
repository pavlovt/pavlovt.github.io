# Example: events

Events: one provider says that something happened and others react with @OnEvent(), without importing each other. In one process only.

## examples/events/app.ts

```ts
/**
 * Events: one provider says that something happened and others react with @OnEvent(), without
 * importing each other. In one process only.
 *
 * Guide: docs/events.md
 *
 * Not like Nest: no `EventEmitterModule.forRoot()` and no `EventEmitter2`. `createEvent`
 * gives an event a payload type, so the compiler checks what is emitted and what a
 * listener accepts. `emit` returns a promise for all listeners. For work that must
 * survive a restart, use a queue (examples/queues).
 */
import { type AppOptions, Controller, createApp, Injectable, type Input, inject, Post } from 'hinojs'
import { createEvent, EventBus, events, OnEvent } from 'hinojs/events'
import { z } from 'zod'

interface User {
  id: number
  email: string
}

export const UserCreated = createEvent<User>('user.created')

@Injectable()
export class UserService {
  private bus = inject(EventBus)
  private nextId = 1

  async create(email: string) {
    const user = { id: this.nextId++, email }
    // Awaited: the request waits for the listeners. `void this.bus.emit(...)` would not.
    await this.bus.emit(UserCreated, user)
    return user
  }
}

@Injectable()
export class WelcomeMailer {
  readonly sent: string[] = []

  @OnEvent(UserCreated)
  async welcome(user: User) {
    this.sent.push(user.email)
  }
}

@Injectable()
export class Statistics {
  users = 0

  @OnEvent(UserCreated)
  count() {
    this.users += 1
    // A listener that throws is logged. The others still run, and emit() does not reject.
    if (this.users === 2) throw new Error('statistics are down')
  }
}

const createUser = { body: z.object({ email: z.email() }) }

@Controller('users')
export class UserController {
  private users = inject(UserService)

  @Post('', createUser)
  create({ body }: Input<typeof createUser>) {
    return this.users.create(body.email)
  }
}

export const options = {
  controllers: [UserController],
  plugins: [events()],
  // Nothing injects a class that only listens, so list it.
  providers: [WelcomeMailer, Statistics],
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/events/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/events/app.test.ts

```ts
import { EventBus } from 'hinojs/events'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options, Statistics, UserCreated, WelcomeMailer } from './app.js'

const create = (email: string) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({ email }),
})

test('every listener runs before the request is answered', async () => {
  const app = await createTestApp(options)

  const response = await app.request('/users', create('ada@example.com'))
  expect(await response.json()).toEqual({ id: 1, email: 'ada@example.com' })
  expect(app.get(WelcomeMailer).sent).toEqual(['ada@example.com'])
  expect(app.get(Statistics).users).toBe(1)
})

test('a listener that throws does not break the others or the emitter', async () => {
  const app = await createTestApp(options)
  await app.request('/users', create('ada@example.com'))

  const second = await app.request('/users', create('bob@example.com'))
  expect(second.status).toBe(201)
  expect(app.get(WelcomeMailer).sent).toEqual(['ada@example.com', 'bob@example.com'])
})

test('a test can emit an event itself, or listen for one', async () => {
  const app = await createTestApp(options)
  const seen: number[] = []
  const off = app.get(EventBus).on(UserCreated, (user) => void seen.push(user.id))

  await app.get(EventBus).emit(UserCreated, { id: 42, email: 'eve@example.com' })
  off()
  expect(seen).toEqual([42])
  expect(app.get(WelcomeMailer).sent).toEqual(['eve@example.com'])
})
```
