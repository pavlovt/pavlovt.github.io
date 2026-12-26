# Example: validation

Validation: one set of schemas per route checks body, params, query and cookies, types the handler, filters the response, and limits the size.

## examples/validation/app.ts

```ts
/**
 * Validation: one set of schemas per route checks body, params, query and cookies, types the
 * handler, filters the response, and limits the size.
 *
 * Guide: docs/validation.md
 *
 * Not like Nest: no `ValidationPipe`, no `ParseIntPipe`, no DTO classes with
 * class-validator decorators. The schemas are the route decorator's second argument, and
 * the handler's `input` is typed from them with `Input<typeof schemas>`. Any Standard
 * Schema library works; this example uses zod.
 */
import {
  type AppOptions,
  BodyLimit,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  Post,
  reply,
} from 'hinojs'
import { z } from 'zod'

const Task = z.object({
  id: z.number(),
  title: z.string(),
  tags: z.array(z.string()),
  done: z.boolean(),
})

// Each route's schemas are a constant, so the handler can name their type.
const listTasks = {
  // Query values arrive as strings: coerce them, and give defaults.
  query: z.object({
    limit: z.coerce.number().int().min(1).max(100).default(20),
    tag: z.string().optional(),
  }),
  response: z.array(Task),
}
const createTask = {
  body: z.object({ title: z.string().min(1).max(120), tags: z.array(z.string()).default([]) }),
  response: Task,
}
const getTask = { params: z.object({ id: z.coerce.number().int().positive() }), response: Task }
const importTasks = {
  headers: z.object({ 'x-import-key': z.string().min(8) }),
  body: z.array(createTask.body).min(1),
}
// A route with more than one answer declares each status, and reads a cookie.
const exportTasks = {
  cookies: z.object({ session: z.string().min(8) }),
  body: z.object({ format: z.enum(['json', 'csv']) }),
  responses: {
    200: z.object({ tasks: z.array(Task) }),
    202: z.object({ jobId: z.string() }),
  },
}

type StoredTask = z.infer<typeof Task> & { ownerEmail: string }

@Injectable()
export class TaskStore {
  private tasks: StoredTask[] = []

  add(input: { title: string; tags: string[] }): StoredTask {
    const task = { id: this.tasks.length + 1, done: false, ownerEmail: 'ada@example.com', ...input }
    this.tasks.push(task)
    return task
  }

  list = (limit: number, tag?: string) =>
    this.tasks.filter((task) => !tag || task.tags.includes(tag)).slice(0, limit)
  find = (id: number) => this.tasks.find((task) => task.id === id)
}

@Controller('tasks')
export class TaskController {
  private tasks = inject(TaskStore)

  @Get('', listTasks)
  list({ query }: Input<typeof listTasks>) {
    return this.tasks.list(query.limit, query.tag) // query.limit is a number
  }

  @Post('', createTask)
  create({ body }: Input<typeof createTask>) {
    // The stored task has `ownerEmail`. The response schema does not, so it is not sent.
    return this.tasks.add(body)
  }

  @Get(':id', getTask)
  get({ params }: Input<typeof getTask>) {
    return this.tasks.find(params.id) // params.id is a number
  }

  @Post('import', importTasks)
  import({ body, headers }: Input<typeof importTasks>) {
    for (const task of body) this.tasks.add(task)
    return { imported: body.length, key: headers['x-import-key'] }
  }

  @Post('export', exportTasks)
  @BodyLimit(1024) // this route's own limit, in bytes; the app's is in `options` below
  exportAll({ body, cookies }: Input<typeof exportTasks>) {
    // reply() says which of the declared statuses this is. Its value is checked against the
    // schema of that status, by the compiler and when it is sent.
    if (body.format === 'csv') return reply(202, { jobId: `export-for-${cookies.session}` })
    return reply(200, { tasks: this.tasks.list(100) })
  }
}

// A body over 100 KB is a 413 before anything of the route runs.
export const options = {
  controllers: [TaskController],
  bodyLimit: 100 * 1024,
  // The default, written out: a result goes through the route's `response` schema, which drops
  // the fields that are not in it. With `false` it goes out as the handler returned it.
  validateResponses: true,
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/validation/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/validation/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options } from './app.js'

const post = (body: unknown, headers: Record<string, string> = {}) => ({
  method: 'POST',
  headers: { 'content-type': 'application/json', ...headers },
  body: JSON.stringify(body),
})

test('a valid request is coerced, defaulted, and its response is filtered', async () => {
  const app = await createTestApp(options)

  const created = await app.request('/tasks', post({ title: 'Ship it' }))
  expect(created.status).toBe(201)
  // `tags` got its default, and `ownerEmail` is not in the response schema.
  expect(await created.json()).toEqual({ id: 1, title: 'Ship it', tags: [], done: false })

  await app.request('/tasks', post({ title: 'Tagged', tags: ['home'] }))
  const listed = await app.request('/tasks?tag=home&limit=5')
  expect(await listed.json()).toEqual([{ id: 2, title: 'Tagged', tags: ['home'], done: false }])

  expect(await (await app.request('/tasks/1')).json()).toMatchObject({ id: 1 })
})

test('an invalid request is a 400 that lists every problem', async () => {
  const app = await createTestApp(options)

  const response = await app.request('/tasks/import', post([{ title: '' }], { 'x-import-key': 'short' }))
  expect(response.status).toBe(400)
  expect(response.headers.get('content-type')).toBe('application/problem+json')
  const problem = (await response.json()) as { detail: string; errors: Array<{ in: string; path: string }> }
  expect(problem.detail).toBe('Request validation failed')
  expect(problem.errors.map((issue) => `${issue.in}:${issue.path}`)).toEqual([
    'headers:x-import-key',
    'body:0.title',
  ])

  expect((await app.request('/tasks/not-a-number')).status).toBe(400)
  expect((await app.request('/tasks?limit=1000')).status).toBe(400)
})

test('cookies are validated, and a route with `responses` answers with the status of its reply', async () => {
  const app = await createTestApp(options)
  await app.request('/tasks', post({ title: 'Ship it' }))
  const session = { cookie: 'session=0123456789' }

  const now = await app.request('/tasks/export', post({ format: 'json' }, session))
  expect(now.status).toBe(200)
  expect(await now.json()).toEqual({ tasks: [{ id: 1, title: 'Ship it', tags: [], done: false }] })

  const later = await app.request('/tasks/export', post({ format: 'csv' }, session))
  expect(later.status).toBe(202)
  expect(await later.json()).toEqual({ jobId: 'export-for-0123456789' })

  const noCookie = await app.request('/tasks/export', post({ format: 'json' }))
  expect(noCookie.status).toBe(400)
  expect(((await noCookie.json()) as { errors: Array<{ in: string }> }).errors[0]?.in).toBe('cookies')
})

test('a body of another content type is a 415, and one over the limit a 413', async () => {
  const app = await createTestApp(options)

  const text = await app.request('/tasks', {
    method: 'POST',
    headers: { 'content-type': 'text/plain' },
    body: 'hi',
  })
  expect(text.status).toBe(415)

  const large = post({ format: 'json', padding: 'x'.repeat(2000) }, { cookie: 'session=0123456789' })
  expect((await app.request('/tasks/export', large)).status).toBe(413)
  // The app's limit is 100 KB, so the same size is fine on a route without its own.
  expect((await app.request('/tasks', post({ title: 'x'.repeat(2000) }))).status).toBe(400)
})
```
