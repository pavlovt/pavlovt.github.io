# Example: tasks

Tasks from the command line: a seed, a one-off script and a console that run with the app's services, without a server, consumers or schedules.

## examples/tasks/app.ts

```ts
/**
 * Tasks from the command line: a seed, a one-off script and a console that run with the app's
 * services, without a server, consumers or schedules.
 *
 * Guide: docs/tasks.md
 *
 * Not like Nest: no `createApplicationContext()` and no nest-commander. `runCommands()` boots the
 * same options that the server boots, and a command is a function with a schema.
 */
import { type AppOptions, createApp, Injectable } from 'hinojs'
import { events, OnEvent } from 'hinojs/events'

export interface User {
  id: number
  email: string
}

/** Stands for a repository over a database. */
@Injectable()
export class Users {
  readonly rows: User[] = []

  async add(email: string): Promise<User> {
    const user = { id: this.rows.length + 1, email }
    this.rows.push(user)
    return user
  }
}

@Injectable()
export class Welcomes {
  readonly sent: string[] = []

  // Runs in the process that emits, a task's too.
  @OnEvent('user.added')
  welcome(user: User) {
    this.sent.push(user.email)
  }
}

export const options = {
  providers: [Users, Welcomes],
  plugins: [events()],
  health: true,
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/tasks/main.ts

```ts
// node examples/tasks/main.js
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: Number(process.env.PORT ?? 3000) })
```

## examples/tasks/app.test.ts

```ts
import { runCommand, UsageError } from 'hinojs/tasks'
import { createTestApp } from 'hinojs/testing'
import { afterEach, expect, test, vi } from 'vitest'
import { options, Users, Welcomes } from './app.js'
import { commands } from './commands.js'

afterEach(() => vi.restoreAllMocks())

const app = () => createTestApp({ ...options, serve: false })

test('seed adds users, and the listeners of the app hear it', async () => {
  vi.spyOn(console, 'log').mockImplementation(() => {})
  const testApp = await app()
  await runCommand(testApp, commands.seed, ['--count', '2', 'example.org'])
  expect(testApp.get(Users).rows.map((user) => user.email)).toEqual([
    'user1@example.org',
    'user2@example.org',
  ])
  expect(testApp.get(Welcomes).sent).toHaveLength(2)
  await testApp.close()
})

test('a number that is not one is refused', async () => {
  const testApp = await app()
  await expect(runCommand(testApp, commands.seed, ['--count', 'many'])).rejects.toThrow(UsageError)
  expect(testApp.get(Users).rows).toEqual([])
  await testApp.close()
})
```

## examples/tasks/commands.ts

```ts
import { inject } from 'hinojs'
import { EventBus } from 'hinojs/events'
import { command, consoleCommand } from 'hinojs/tasks'
import { z } from 'zod'
import { Users } from './app.js'

export const commands = {
  seed: command({
    description: 'Adds users to try the app with',
    options: { count: { type: 'string' }, dry: { type: 'boolean' } },
    positionals: ['domain'],
    args: z.object({
      count: z.coerce.number().int().positive().default(3),
      dry: z.boolean().default(false),
      domain: z.string().default('example.com'),
    }),
    async run({ count, dry, domain }, { signal }) {
      // Before the first await, as in a factory.
      const users = inject(Users)
      const bus = inject(EventBus)
      for (let n = 1; n <= count; n++) {
        signal.throwIfAborted()
        const email = `user${n}@${domain}`
        if (!dry) await bus.emit('user.added', await users.add(email))
        console.log(email)
      }
      return count
    },
  }),
  console: consoleCommand,
}
```

## examples/tasks/task.ts

```ts
// Work that runs once and ends: a backfill, a repair. `npx tsx examples/tasks/task.ts`.
import { runTask } from 'hinojs/tasks'
import { options, Users } from './app.js'

// The app is made from the options without serving: no port, no consumers, no schedules.
await runTask(options, async ({ app, signal }) => {
  const users = app.get(Users)
  for (const email of ['ada@example.com', 'bob@example.com']) {
    signal.throwIfAborted()
    await users.add(email)
  }
  console.log(`${users.rows.length} users`)
})
```

## examples/tasks/tasks.ts

```ts
// npx tsx examples/tasks/tasks.ts seed --count 5 example.org
import { runCommands } from 'hinojs/tasks'
import { options } from './app.js'
import { commands } from './commands.js'

await runCommands(options, commands)
```
