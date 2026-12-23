# Example: config

Configuration: environment variables checked against a schema at boot, then injected with their types.

## examples/config/app.ts

```ts
/**
 * Configuration: environment variables checked against a schema at boot, then injected
 * with their types.
 *
 * Guide: docs/configuration.md
 *
 * Not like Nest: no `ConfigModule.forRoot()` and no `configService.get<string>('KEY')`
 * with a type you promise by hand. `createConfig(schema)` returns a token; `inject(Env)`
 * gives the validated object, and a wrong variable stops the boot with every problem listed.
 */
import { type AppOptions, Controller, createApp, createConfig, Get, Injectable, inject } from 'hinojs'
import { z } from 'zod'

export const EnvSchema = z.object({
  // Environment variables are strings: coerce, and give defaults where there is a safe one.
  PORT: z.coerce.number().int().default(3000),
  PAGE_SIZE: z.coerce.number().int().min(1).max(100).default(20),
  LOG_LEVEL: z.enum(['debug', 'info', 'warn', 'error']).default('info'),
  // No default: the app must not start without it.
  PUBLIC_URL: z.url(),
})

// Reads process.env, once, when the first provider that injects it is created at boot.
export const Env = createConfig(EnvSchema, { name: 'environment' })

@Injectable()
export class Links {
  private env = inject(Env) // { PORT: number; PAGE_SIZE: number; LOG_LEVEL: ...; PUBLIC_URL: string }

  to = (path: string) => new URL(path, this.env.PUBLIC_URL).href
}

@Controller('settings')
export class SettingsController {
  private env = inject(Env)
  private links = inject(Links)

  @Get()
  show() {
    return { pageSize: this.env.PAGE_SIZE, logLevel: this.env.LOG_LEVEL, self: this.links.to('/settings') }
  }
}

export const options = { controllers: [SettingsController] } satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/config/main.ts

```ts
import { parseConfig } from 'hinojs'
import { listen } from 'hinojs/node'
import { buildApp, EnvSchema } from './app.js'

// Start it with: PUBLIC_URL=http://localhost:3000 pnpm tsx examples/config/main.ts
// Without PUBLIC_URL the app does not start, and the error names the variable.
const app = await buildApp()

// Outside a class there is no inject(): read the value from the app, or parse it again.
await listen(app, { port: parseConfig(EnvSchema).PORT })
```

## examples/config/app.test.ts

```ts
import { ConfigError, parseConfig } from 'hinojs'
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Env, EnvSchema, options } from './app.js'

test('a test gives the configuration as a value', async () => {
  const app = await createTestApp({
    ...options,
    overrides: [
      {
        provide: Env,
        useValue: { PORT: 0, PAGE_SIZE: 5, LOG_LEVEL: 'error', PUBLIC_URL: 'https://api.example.com' },
      },
    ],
  })

  expect(await (await app.request('/settings')).json()).toEqual({
    pageSize: 5,
    logLevel: 'error',
    self: 'https://api.example.com/settings',
  })
})

test('values are coerced and defaulted, and every wrong variable is reported at once', () => {
  const env = parseConfig(EnvSchema, { source: { PUBLIC_URL: 'https://example.com', PAGE_SIZE: '50' } })
  expect(env).toEqual({ PORT: 3000, PAGE_SIZE: 50, LOG_LEVEL: 'info', PUBLIC_URL: 'https://example.com' })

  let error: unknown
  try {
    parseConfig(EnvSchema, { name: 'environment', source: { PAGE_SIZE: '500', LOG_LEVEL: 'loud' } })
  } catch (caught) {
    error = caught
  }
  expect(error).toBeInstanceOf(ConfigError)
  expect((error as ConfigError).issues.map((issue) => issue.path)).toEqual([
    'PAGE_SIZE',
    'LOG_LEVEL',
    'PUBLIC_URL',
  ])
})
```
