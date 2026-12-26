# Example: decorators

Your own decorators: createDecorator() marks a route or a controller with a typed value, and a guard or a middleware reads it.

## examples/decorators/app.ts

```ts
/**
 * Your own decorators: `createDecorator()` marks a route or a controller with a typed value,
 * and a guard or a middleware reads it.
 *
 * Guide: docs/guards.md
 *
 * Not like Nest: `createDecorator<T>()` is Nest's `Reflector.createDecorator()`, and there is
 * no `Reflector` to inject: `context.getMetadata()` reads it. `SetMetadata` sets a value
 * under a key of your own. `routeOf(c)` tells which route a request came to.
 */
import {
  type AppOptions,
  type CanActivate,
  Controller,
  createApp,
  createDecorator,
  type ExecutionContext,
  ForbiddenException,
  Get,
  Injectable,
  IS_PUBLIC_KEY,
  inject,
  Post,
  Public,
  routeOf,
  SetMetadata,
  Use,
} from 'hinojs'
import { createMiddleware } from 'hono/factory'

type Plan = 'free' | 'pro'

// `@RequiresPlan('pro')` on a controller or a route. The value of the route wins.
export const RequiresPlan = createDecorator<Plan>()

// The same thing without the type: a key, and a function that sets it.
export const DEPRECATED = Symbol('deprecated')
export const DeprecatedRoute = () => SetMetadata(DEPRECATED, true)

@Injectable()
export class Plans {
  private byKey = new Map<string, Plan>([
    ['key-of-free', 'free'],
    ['key-of-pro', 'pro'],
  ])

  of = (key: string | undefined) => (key ? this.byKey.get(key) : undefined)
}

export class PlanGuard implements CanActivate {
  private plans = inject(Plans)

  canActivate(context: ExecutionContext) {
    // An app's guards are not run for @Public(). A guard that is also used on one route with
    // @UseGuards() can ask the same question.
    if (context.getMetadata<boolean>(IS_PUBLIC_KEY)) return true
    const needed = context.getMetadata<Plan>(RequiresPlan.KEY)
    if (needed === 'pro' && this.plans.of(context.c.req.header('x-api-key')) !== 'pro') {
      throw new ForbiddenException('This needs the pro plan')
    }
    if (context.getMetadata<boolean>(DEPRECATED)) context.c.header('deprecation', 'true')
    return true
  }
}

// A route's own middleware runs where the route is known, so routeOf() answers.
export const usage = createMiddleware(async (c, next) => {
  await next()
  c.header('x-route', `${routeOf(c)?.method} ${routeOf(c)?.path}`)
})

@Controller('exports')
@Use(usage)
export class ExportController {
  @Public()
  @Get('formats')
  formats() {
    return ['csv']
  }

  @Get()
  list() {
    return []
  }

  @RequiresPlan('pro')
  @Post()
  create() {
    return { started: true }
  }

  @DeprecatedRoute()
  @Get('old')
  old() {
    return []
  }
}

export const options = {
  controllers: [ExportController],
  guards: [PlanGuard],
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/decorators/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: Number(process.env.PORT ?? 3000) })
```

## examples/decorators/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { options } from './app.js'

test('the decorator value decides who may call, and routeOf names the route', async () => {
  const app = await createTestApp(options)
  const create = (key: string) => app.request('/exports', { method: 'POST', headers: { 'x-api-key': key } })

  expect((await create('key-of-free')).status).toBe(403)
  expect((await create('key-of-pro')).status).toBe(201)

  const formats = await app.request('/exports/formats')
  expect(formats.headers.get('x-route')).toBe('GET /exports/formats')
})

test('a value set with SetMetadata is read by its key', async () => {
  const app = await createTestApp(options)
  expect((await app.request('/exports/old')).headers.get('deprecation')).toBe('true')
  expect((await app.request('/exports')).headers.get('deprecation')).toBeNull()
})
```
