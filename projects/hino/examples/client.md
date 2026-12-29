# Example: client

Typed client: call the API through the controllers' own methods, with inputs and results checked by the compiler and no generated code.

## examples/client/app.ts

```ts
/**
 * Typed client: call the API through the controllers' own methods, with inputs and
 * results checked by the compiler and no generated code.
 *
 * Guide: docs/client.md
 *
 * Not like Nest: Nest has no client; a Nest project generates one from the OpenAPI
 * document. Here the client's types are the controller classes themselves, taken with
 * `import type`, so nothing of the server ends up in a browser bundle. The paths come from
 * a small manifest. For another language, generate from OpenAPI (examples/openapi).
 */
import {
  type App,
  type AppOptions,
  Controller,
  createApp,
  Get,
  type Input,
  NotFoundException,
  Post,
} from 'hinojs'
import { type ClientOptions, createClient } from 'hinojs/client'
import { createClientManifest } from 'hinojs/client/manifest'
import { z } from 'zod'

const Todo = z.object({ id: z.number(), title: z.string(), done: z.boolean() })
type Todo = z.infer<typeof Todo>

const listTodos = { query: z.object({ done: z.enum(['true', 'false']).optional() }), response: z.array(Todo) }
const getTodo = { params: z.object({ id: z.coerce.number() }), response: Todo }
const addTodo = { body: z.object({ title: z.string().min(1) }), response: Todo }

@Controller('todos')
export class TodoController {
  private todos: Todo[] = [{ id: 1, title: 'Read the guide', done: true }]

  // The client's result type is the handler's return type, so it is written out here.
  @Get('', listTodos)
  list({ query }: Input<typeof listTodos>): Todo[] {
    return this.todos.filter((todo) => query.done === undefined || String(todo.done) === query.done)
  }

  @Get(':id', getTodo)
  get({ params }: Input<typeof getTodo>): Todo {
    const todo = this.todos.find((entry) => entry.id === params.id)
    if (!todo) throw new NotFoundException(`No todo with id ${params.id}`)
    return todo
  }

  @Post('', addTodo)
  add({ body }: Input<typeof addTodo>): Todo {
    const todo = { id: this.todos.length + 1, title: body.title, done: false }
    this.todos.push(todo)
    return todo
  }
}

export const options = { controllers: [TodoController] } satisfies AppOptions

export const buildApp = () => createApp(options)

// --- What the client needs ---------------------------------------------------------------

// 1. A type: one name for each controller. A client project takes it with `import type`.
export type Api = { todos: typeof TodoController }

// 2. A manifest: the method and path of each route, as plain JSON. Made on the server; write
//    it to a file, or serve it, when the client runs somewhere else.
export const manifestOf = (app: App) => createClientManifest(app, { todos: TodoController })

// 3. The client. In a browser:
// createClient<Api>(manifest, {
//   baseUrl: 'https://api.example.com',
//   headers: () => ({ authorization: `Bearer ${token()}` }), // asked again for every request
// })
export const clientFor = (app: App, clientOptions: ClientOptions = {}) =>
  createClient<Api>(manifestOf(app), clientOptions)
```

## examples/client/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/client/app.test.ts

```ts
import { ClientError, refusalIn, refusalOf } from 'hinojs/client'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { clientFor, manifestOf, options } from './app.js'

test('the manifest is the method and path of each route', async () => {
  const app = await createTestApp(options)
  expect(manifestOf(app)).toEqual({
    todos: {
      list: { method: 'GET', path: '/todos' },
      get: { method: 'GET', path: '/todos/:id' },
      add: { method: 'POST', path: '/todos' },
    },
  })
})

test('calls are typed, and go to the app in-process through its own request()', async () => {
  const app = await createTestApp(options)
  // In a test, `fetch` is the app itself. Outside tests, leave it out and give `baseUrl`.
  const client = clientFor(app, { fetch: (url, init) => app.request(url, init) })

  const added = await client.todos.add({ body: { title: 'Write a test' } })
  expect(added).toEqual({ id: 2, title: 'Write a test', done: false })

  const open = await client.todos.list({ query: { done: 'false' } })
  expect(open.map((todo) => todo.title)).toEqual(['Write a test'])

  expect((await client.todos.get({ params: { id: 1 } })).done).toBe(true)

  // These do not compile:
  // @ts-expect-error the body needs a title
  await client.todos.add({ body: {} }).catch(() => {})
  // @ts-expect-error a todo has no `name`
  void added.name
})

test('an error status is a ClientError that carries the problem document', async () => {
  const app = await createTestApp(options)
  const client = clientFor(app, { fetch: (url, init) => app.request(url, init) })

  const error = await client.todos.get({ params: { id: 99 } }).catch((caught: unknown) => caught)
  expect(error).toBeInstanceOf(ClientError)
  expect(error).toMatchObject({ status: 404, problem: { detail: 'No todo with id 99' } })
  // What a page shows of it. `undefined` for a fault of the server or of the network.
  expect(refusalOf(error)).toEqual({ status: 404, message: 'No todo with id 99', issues: [] })
  // The same for a call that was sent without the client.
  expect(await refusalIn(await app.request('/todos/99'))).toEqual(refusalOf(error))
})
```
