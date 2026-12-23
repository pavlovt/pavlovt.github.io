# Examples

Hino comes with 25 small apps, one per feature, in [`examples`](../examples/README.md).
Each is complete, type-checked and tested with the package, so it matches the version it
comes with. They are in the npm package too, in `node_modules/hinojs/examples`.

A guide explains a feature and shows fragments. The example is the same feature as an app
that starts, with its imports and a test. Read the guide to understand, and copy from the
example to write.

This page says what each example shows. To find one by what you want to do ("return a
`201`", "check roles"), use the [index by task](../examples/README.md).

## What is in an example

Every folder has the same three files, and no folder needs another, so one can be copied
alone:

| File | What it is |
| --- | --- |
| `app.ts` | The code. A comment at the top says what it shows, which guide explains it, and what Nest would have had in its place. It exports the app's `options` and `buildApp()`. |
| `main.ts` | Starts the app with `listen()`, on port 3000. |
| `app.test.ts` | Calls the routes through `createTestApp`, so it also shows how to test the feature. |

Four examples have more files, which the tables below name: `site`, `drizzle`,
`repository` and `better-auth`.

## Run one

From a clone of the repository, after `pnpm install`:

```powershell
npx tsx examples/controllers/main.ts
```

```powershell
pnpm exec vitest run examples/controllers
```

The first starts the app on `http://localhost:3000`, and the second runs its test. No test
needs a server, a database or Redis. Most apps start with nothing else; the ones that need
something say so in the "To start it" column below.

In a project of your own, copy the folder from `node_modules/hinojs/examples` and change it.
The imports are the ones an application writes (`hinojs`, `hinojs/node`, `hinojs/testing`), so
they work as they are.

## Start here

| Example | What it shows |
| --- | --- |
| [basic-api](https://pavlovt.github.io/projects/hino/examples/basic-api.md) | The features together in one small API: configuration, a service, a global guard with a public route, validated routes, a health endpoint, shutdown and OpenAPI. Guide: [Getting started](getting-started.md). |

The other examples show one feature each.

## Routes and requests

| Example | What it shows | Guide |
| --- | --- | --- |
| [controllers](https://pavlovt.github.io/projects/hino/examples/controllers.md) | Paths, what a handler returns, status codes such as `201` and `204`, headers and redirects. | [Controllers and routes](controllers.md) |
| [versioning](https://pavlovt.github.io/projects/hino/examples/versioning.md) | Two versions of a controller side by side, and one route that both share. | [Controllers and routes](controllers.md#api-versions) |
| [validation](https://pavlovt.github.io/projects/hino/examples/validation.md) | One set of schemas per route that checks the body, the path parameters, the query string and the cookies, types the handler and filters the response. Also several response statuses and a limit on the body's size. | [Validation and contracts](validation.md) |
| [errors](https://pavlovt.github.io/projects/hino/examples/errors.md) | Exceptions as RFC 9457 problem documents, and `mapError`, which turns the errors of your own services into HTTP errors in one place. | [Errors](errors.md) |
| [middleware](https://pavlovt.github.io/projects/hino/examples/middleware.md) | Hono's middleware for CORS, security headers, request ids and ETags, and a middleware class of your own that uses a service. | [Middleware](middleware.md) |
| [streaming](https://pavlovt.github.io/projects/hino/examples/streaming.md) | A route that sends server-sent events from an async generator. | [Streaming](streaming.md) |

## Services and configuration

| Example | What it shows | To start it | Guide |
| --- | --- | --- | --- |
| [dependency-injection](https://pavlovt.github.io/projects/hino/examples/dependency-injection.md) | Services, tokens, the four provider shapes, a list of providers under one token, scopes, and two services that need each other. | | [Dependency injection](dependency-injection.md) |
| [config](https://pavlovt.github.io/projects/hino/examples/config.md) | Environment variables checked against a schema at boot and injected with their types. | Set `PUBLIC_URL`. Without it the app does not start, which is the point. | [Configuration](configuration.md) |
| [lifecycle](https://pavlovt.github.io/projects/hino/examples/lifecycle.md) | Code at startup and at shutdown, health endpoints, a graceful shutdown, and logs with the request id. | | [Lifecycle, health and shutdown](lifecycle.md) |
| [testing](https://pavlovt.github.io/projects/hino/examples/testing.md) | The test file is the example: routes called without a server, with a fake for a service, for a value behind a token and for the configuration. | | [Testing](testing.md) |

## Who may call a route

| Example | What it shows | To start it | Guide |
| --- | --- | --- | --- |
| [guards](https://pavlovt.github.io/projects/hino/examples/guards.md) | A guard of your own, public routes, roles, and the signed-in user passed from the guard to the handler. | | [Guards and access rules](guards.md) |
| [auth-jwt](https://pavlovt.github.io/projects/hino/examples/auth-jwt.md) | Sign-in with a JSON Web Token: `jwtAuth()` reads the token, and the guards of `hinojs/auth` decide. Its test calls a guarded route without a token. | | [Authentication](auth.md) |
| [better-auth](https://pavlovt.github.io/projects/hino/examples/better-auth.md) | A small project in several files: accounts, a user's own notes and an admin area. better-auth keeps the users, passwords and sessions. | PostgreSQL with the migrations applied, and `DATABASE_URL`, `BETTER_AUTH_SECRET` and `BETTER_AUTH_URL`. It needs two more packages, `better-auth` and `@better-auth/drizzle-adapter`. | [Sign-in with better-auth](better-auth.md) |

## Database

| Example | What it shows | To start it | Guide |
| --- | --- | --- | --- |
| [drizzle](https://pavlovt.github.io/projects/hino/examples/drizzle.md) | Drizzle on PostgreSQL: a provider for the connection, tables that give the routes their schemas, a transaction, and migrations by Drizzle Kit. | PostgreSQL with the migrations applied, and `DATABASE_URL`. | [Database](database.md) |
| [repository](https://pavlovt.github.io/projects/hino/examples/repository.md) | The same app on `hinojs/drizzle`: services that extend `Repository`, a transaction across services, an event after commit, a page with a cursor, and a note with a version, so two edits cannot undo each other. | PostgreSQL with the migrations applied, and `DATABASE_URL`. | [Repositories](repositories.md), [Concurrency](concurrency.md) |

Each of the two has its tables in `schema.ts`, the connection in `database.ts`, a
`drizzle.config.ts` and a `migrations` folder. Their tests run on PGlite, PostgreSQL in
memory, so they need no database server.

## Work outside a request

| Example | What it shows | To start it | Guide |
| --- | --- | --- | --- |
| [jobs](https://pavlovt.github.io/projects/hino/examples/jobs.md) | Methods that run on a clock (cron, interval), with injected services. | | [Scheduled jobs](jobs.md) |
| [events](https://pavlovt.github.io/projects/hino/examples/events.md) | One provider says that something happened and others react, in one process. | | [Events](events.md) |
| [queues](https://pavlovt.github.io/projects/hino/examples/queues.md) | A handler stores a job and answers, and a consumer runs it afterwards, with retries. | | [Queues](queues.md) |
| [instances](https://pavlovt.github.io/projects/hino/examples/instances.md) | The app as several processes: a cron job that one of them runs, and an event that all of them hear. | Runs as one process as it is. To see two share, set the same `REDIS_URL` and start it on `PORT=3000` and `PORT=3001`. | [More than one instance](instances.md) |

## Pages, documents and clients

| Example | What it shows | Guide |
| --- | --- | --- |
| [site](https://pavlovt.github.io/projects/hino/examples/site.md) | Server-rendered pages with BraceML views (a layout, a form, error pages) beside a JSON API in the same app. The views are in its `views` folder. | [Views](views.md) |
| [openapi](https://pavlovt.github.io/projects/hino/examples/openapi.md) | An OpenAPI document generated from the routes' schemas, with a Swagger UI page. | [OpenAPI](openapi.md) |
| [client](https://pavlovt.github.io/projects/hino/examples/client.md) | The API called from TypeScript through the controllers' own types, with no generated code. | [Typed client](client.md) |
| [mcp](https://pavlovt.github.io/projects/hino/examples/mcp.md) | Routes that an AI agent calls as tools, over the Model Context Protocol, with their guards. The endpoint is `http://localhost:3000/mcp`. | [MCP](mcp.md) |

## Extending Hino

| Example | What it shows | Guide |
| --- | --- | --- |
| [plugin](https://pavlovt.github.io/projects/hino/examples/plugin.md) | A plugin of your own: a decorator, the plugin that collects the decorated methods, an event, a middleware, an error mapper and a clean stop. | [Writing a plugin](plugins.md) |
