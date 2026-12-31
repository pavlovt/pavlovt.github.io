# Hino examples

Small apps for one feature each, and a few whole projects. No folder needs another, so one
can be copied alone. Each has at least:

- `app.ts`: the code, or for a project its root, with a comment at the top that says what it
  shows, which guide explains it, and what Nest would have had in its place. It exports the
  app's `options` and `buildApp()`.
- `main.ts`: starts it.
- `app.test.ts`: calls its routes through `createTestApp`, so it also shows how to test.

All of them are type-checked and tested with the package, so they match the version they
come with.

```powershell
npx tsx examples/controllers/main.ts
```

## Where do I start

- **My first app:** [basic-api](basic-api.md), the features together in one small API.
  [Getting started](https://pavlovt.github.io/projects/hino/docs/getting-started.md) makes a new project.
- **A whole project:** [shop](shop.md) is an API with a database and payment,
  [helpdesk](helpdesk.md) has pages and live updates, and
  [better-auth](better-auth.md) is a small one with accounts.
- **One feature:** find it below by task, open its `app.ts`, then its test.

## By task

### Whole projects and first app

| I want to                                                       | Example                                        |
| --------------------------------------------------------------- | ---------------------------------------------- |
| see the features together in one small API                      | [basic-api](basic-api.md)                  |
| see a whole API project: orders, payment, database, permissions | [shop](shop.md)                         |
| take a payment: idempotency key, provider, signed webhook, mail | [shop](shop/payments/payments.service.ts)      |
| keep stock right when many order at once                        | [shop](shop/products/products.service.ts)      |
| have one place that loads a record and checks its owner         | [shop](shop/orders/order-access.ts)            |
| choose memory or real servers by the environment                | [shop](shop/adapters.ts)                       |
| see a whole project with pages, forms and live updates          | [helpdesk](helpdesk.md)                 |
| sign in with a cookie on pages and a token for programs         | [helpdesk](helpdesk/accounts/authenticator.ts) |
| refuse forms from other sites (CSRF)                            | [helpdesk](helpdesk.md)                    |
| let an AI agent work with the rights of its user                | [helpdesk](helpdesk/tickets/tickets.api.ts)    |

### Routes, requests and responses

| I want to                                                            | Example                              |
| -------------------------------------------------------------------- | ------------------------------------ |
| write a controller: paths, status codes, headers, redirects          | [controllers](controllers.md)    |
| return `201`, `204` or a redirect                                    | [controllers](controllers.md)    |
| validate a request body, path parameters or a query string           | [validation](validation.md)      |
| remove fields from a response, such as a password hash               | [validation](validation.md)      |
| read and check cookies                                               | [validation](validation.md)      |
| answer with one of several statuses, such as `200` or `202`          | [validation](validation.md)      |
| limit the size of a request body                                     | [validation](validation.md)      |
| keep responses filtered by their schema                              | [validation](validation.md)      |
| keep two versions of an API side by side                             | [versioning](versioning.md)      |
| share routes between controllers, and keep their guards              | [inheritance](inheritance.md)    |
| answer with an error                                                 | [errors](errors.md)              |
| turn my own error classes into HTTP errors (Nest's exception filter) | [errors](errors.md)              |
| see what each built-in exception sends                               | [errors](errors.md)              |
| write problem responses in another shape                             | [errors](errors.md)              |
| take a file from a form, and check its size and type                 | [uploads](uploads.md)            |
| stream a large upload to disk without holding it in memory           | [uploads](uploads.md)            |
| send a file back as a download                                       | [uploads](uploads.md)            |
| keep files on disk or in S3, and give them back                      | [storage](storage.md)            |
| keep files in memory in a test                                       | [storage](storage.md)       |
| add CORS, security headers or a request id                           | [middleware](middleware.md)      |
| write middleware that uses a service (Nest's interceptor)            | [middleware](middleware.md)      |
| keep secrets out of the log                                          | [middleware](middleware.md)      |
| keep a Hono router I already have, behind the guards                 | [own-server](own-server.md)      |
| start the server myself, with graceful shutdown                      | [own-server](own-server/main.ts)     |
| stream a response (server-sent events)                               | [streaming](streaming.md)        |
| let a client that reconnects get what it missed                      | [streaming](streaming.md)        |
| keep a feed of events for each user or tenant                        | [streaming](streaming.md)        |
| keep a connection open that both sides send on (WebSocket)           | [websockets](websockets.md)      |
| send to everyone in a room, from a route or a service                | [websockets](websockets.md)      |
| test a WebSocket without a server                                    | [websockets](websockets.md) |
| offer GraphQL, behind the guards and with my services                | [graphql](graphql.md)            |
| keep the errors of GraphQL resolvers from the client, and log them   | [graphql](graphql.md)            |
| refuse a GraphQL query that is too deep                              | [graphql](graphql.md)            |
| refuse a GraphQL query that costs too much                           | [graphql](graphql.md)            |
| try GraphQL queries on a page while I develop (GraphiQL)             | [graphql](graphql.md)            |
| tell GraphQL clients what happens (subscriptions)                    | [graphql](graphql.md)            |
| ask GraphQL from a front end, with typed answers                     | [graphql](graphql/web/books.ts)      |

### Who may call what, and how often

| I want to                                                          | Example                                |
| ------------------------------------------------------------------ | -------------------------------------- |
| protect routes, and leave some public                              | [guards](guards.md)                |
| check roles                                                        | [guards](guards.md)                |
| pass the signed-in user from a guard to a handler                  | [guards](guards.md)                |
| write my own decorator and read it in a guard                      | [decorators](decorators.md)        |
| sign in with a JWT                                                 | [auth-jwt](auth-jwt.md)            |
| check roles from a token, with the guards of `hinojs/auth`         | [auth-jwt](auth-jwt.md)            |
| test a guarded route without a token                               | [auth-jwt](auth-jwt.md)       |
| accept several kinds of credentials in one app                     | [credentials](credentials.md)      |
| ask who is calling on a public route                               | [credentials](credentials.md)      |
| let a user change only what is theirs (permissions)                | [permissions](permissions.md)      |
| test that no route gives a record to a stranger                    | [permissions](permissions.md) |
| have sign-up, sign-in and sessions done by better-auth             | [better-auth](better-auth.md)      |
| check roles that better-auth keeps, and call its admin endpoints   | [better-auth](better-auth/admin.ts)    |
| see a small project in several files, with a database and accounts | [better-auth](better-auth.md)   |
| use brace-auth for sign-in, API keys and two-factor login          | [brace-auth](brace-auth.md)        |
| limit how many requests a client may send                          | [rate-limiting](rate-limiting.md)  |
| know the client's address behind a proxy                           | [rate-limiting](rate-limiting.md)  |
| let a client send a payment again without paying twice             | [idempotency](idempotency.md)      |
| take a signed webhook from another service                         | [webhooks](webhooks.md)            |
| keep the raw body beside a validated one                           | [webhooks](webhooks.md)            |

### Services, configuration and tests

| I want to                                                         | Example                                             |
| ----------------------------------------------------------------- | --------------------------------------------------- |
| share a service between controllers                               | [dependency-injection](dependency-injection.md) |
| inject a value, a factory or an interface (a token)               | [dependency-injection](dependency-injection.md) |
| collect a list of providers under one token (`multi`)             | [dependency-injection](dependency-injection.md) |
| let two services use each other without a circular dependency     | [dependency-injection](dependency-injection.md) |
| have one object per request                                       | [dependency-injection](dependency-injection.md) |
| read and check environment variables                              | [config](config.md)                             |
| run code at startup and at shutdown                               | [lifecycle](lifecycle.md)                       |
| add health endpoints: liveness and readiness                      | [lifecycle](lifecycle.md)                       |
| log every request, and find the lines of one request by its id    | [lifecycle](lifecycle.md)                       |
| shut down without dropping requests behind a load balancer        | [lifecycle](lifecycle/main.ts)                      |
| keep what is costly to load, in memory or Redis (cache)           | [cache](cache.md)                               |
| drop cached values when a write makes them old (tags)             | [cache](cache.md)                               |
| read rows of a list at once, not one query for each (DataLoader)  | [batching](batching.md)                         |
| test routes without a server, with fakes for services             | [testing](testing.md)                      |
| make Vitest read the decorators                                   | [testing](testing/vitest.config.ts)                 |
| write a plugin: my own decorator, routes, events and a clean stop | [plugin](plugin.md)                             |
| refuse to start when a decorator's plugin is missing              | [plugin](plugin.md)                             |

### Database

| I want to                                                            | Example                              |
| -------------------------------------------------------------------- | ------------------------------------ |
| use a database: tables, queries, a transaction (Drizzle, PostgreSQL) | [drizzle](drizzle.md)            |
| write and apply database migrations                                  | [drizzle](drizzle.md)         |
| test code that uses the database, without a database server          | [drizzle](drizzle.md)       |
| not write `findById`, `insert` and `update` for every table          | [repository](repository.md)      |
| use one transaction across services, and emit an event after commit  | [repository](repository.md)      |
| return a page with a cursor, as a contract                           | [repository](repository.md)      |
| page through results by page number                                  | [repository](repository.md)      |
| give each user only their own records                                | [repository](repository.md)      |
| make test rows and assert what is in the database                    | [repository](repository.md) |
| log the database queries                                             | [repository](repository/database.ts) |
| add a job or emit an event together with the data, and lose neither  | [outbox](outbox.md)              |
| do a job once though it comes twice                                  | [outbox](outbox.md)              |
| list rows with optional filters, newest first, with a cursor         | [orders](orders.md)              |
| read a row with its relations in one query                           | [orders](orders.md)              |
| choose indexes for a filtered list                                   | [orders](orders/schema.ts)           |
| use the database, outbox, cache and rate limit together              | [orders](orders.md)           |
| use SQLite, with repositories and the outbox, without a server       | [sqlite](sqlite.md)              |
| give the last seat to one of two who ask at the same time            | [sqlite](sqlite.md)              |
| use Kysely: a provider, a transaction, the outbox, the errors        | [kysely](kysely.md)              |
| use Prisma: a provider, a transaction, the outbox, the errors        | [prisma](prisma.md)              |

### Work outside a request

| I want to                                                           | Example                               |
| ------------------------------------------------------------------- | ------------------------------------- |
| run a method on a schedule (cron, interval)                         | [jobs](jobs.md)                   |
| tell other parts of the app that something happened                 | [events](events.md)               |
| do work after the response, with retries                            | [queues](queues.md)               |
| be told when a job failed for good                                  | [queues](queues.md)               |
| limit who may make the app send mail                                | [queues](queues.md)               |
| send mail through a queue, over SMTP, and read it in a test         | [mail](mail.md)                   |
| send mail at once, and handle a failure                             | [mail](mail.md)                   |
| run a seed, a script or a console with the app's services           | [tasks](tasks.md)                 |
| run work once and end (a one-off script)                            | [tasks](tasks/task.ts)                |
| run a cron job on one instance when the app runs as several         | [instances](instances.md)         |
| keep two instances from running a slow job at the same time         | [instances](instances.md)         |
| tell every instance of the app that something changed               | [instances](instances.md)         |
| let one caller at a time do a piece of work, over all instances     | [locks](locks.md)                 |
| tell a held, lost and unavailable lock apart                        | [locks](locks.md)                 |
| stop waiting for a lock when the client has gone                    | [locks](locks.md)                 |
| call another service that is slow or away: timeout, retry           | [resilience](resilience.md)       |
| call an API that moves money again without paying twice             | [resilience](resilience.md)       |
| stop calling a service that is down (circuit breaker)               | [resilience](resilience.md)       |
| run the jobs in a process of their own (a worker)                   | [deployment](deployment.md)       |
| put the app in a container (Dockerfile)                             | [deployment](deployment.md)    |
| run server, workers and migrations on Kubernetes                    | [deployment](deployment.md)    |
| run the app on Cloudflare Workers                                   | [cloudflare](cloudflare.md)       |
| trace a request through a queue to its consumer (OpenTelemetry)     | [opentelemetry](opentelemetry.md) |
| answer in the caller's language (translations, validation messages) | [i18n](i18n.md)                   |

### Pages, documents, clients and agents

| I want to                                                    | Example                   |
| ------------------------------------------------------------ | ------------------------- |
| render HTML pages, with a layout, a form and error pages     | [site](site.md)       |
| serve pages and a JSON API from one app                      | [site](site.md)       |
| publish an OpenAPI document and Swagger UI                   | [openapi](openapi.md) |
| leave routes out of the API document, or build it as a value | [openapi](openapi.md) |
| set the security of one route in the API document            | [openapi](openapi.md) |
| call the API from TypeScript with checked types              | [client](client.md)   |
| let an AI agent call routes as tools (MCP)                   | [mcp](mcp.md)         |
| offer MCP resources and prompts                              | [mcp](mcp.md)         |

## By folder

What each one shows, and what it needs to start, is in the guide
[Examples](https://pavlovt.github.io/projects/hino/docs/examples.md).

`auth-jwt`, `basic-api`, `batching`, `better-auth`, `brace-auth`, `cache`, `client`, `cloudflare`, `config`,
`controllers`, `credentials`, `decorators`, `dependency-injection`, `deployment`, `drizzle`,
`errors`, `events`, `graphql`, `guards`, `helpdesk`, `i18n`, `idempotency`, `inheritance`, `instances`,
`jobs`, `kysely`, `lifecycle`, `locks`, `mail`, `mcp`, `middleware`, `openapi`, `opentelemetry`,
`orders`, `outbox`, `own-server`, `permissions`, `plugin`, `prisma`, `queues`, `rate-limiting`, `repository`,
`resilience`, `shop`, `site`, `sqlite`, `storage`, `streaming`, `tasks`, `testing`, `uploads`,
`validation`, `versioning`, `webhooks`, `websockets`.

`opentelemetry` has a `telemetry.ts` that starts the SDK, and needs two more packages,
`@opentelemetry/api` and `@opentelemetry/sdk-node`. The example `graphql` needs one,
`graphql`.

`site` has a `views` folder with its BraceML files beside its other files, and `websockets` has the page
to try it in, `page.ts`.

`cloudflare` is a Worker: `main.ts` is what `wrangler` runs, with `wrangler.jsonc`, and it needs
`wrangler` and `croner`. [Its README](cloudflare.md) says how.

`deployment` is a small project too: its `main.ts` starts the server, `worker.ts` the worker and
`migrate.ts` the migration, and it has a `package.json` of its own for its image. [Its
README](deployment.md) lists the files.

`drizzle`, `repository`, `outbox`, `orders` and `sqlite` have more files: their tables, their
Drizzle Kit configuration and their migrations. Their own READMEs list them
([drizzle](drizzle.md), [repository](repository.md), [outbox](outbox.md),
[orders](orders.md), [sqlite](sqlite.md)).

`kysely` and `prisma` have the files of their database too, which [the Kysely README](kysely.md)
and [the Prisma README](prisma.md) list. They need packages of their own: `kysely`, or
`@prisma/client`, `@prisma/adapter-pg` and `prisma`.

`better-auth` is a small project and not one file: `app.ts` has the account routes and the
options, and the rest is in files of their own, which [its README](better-auth.md)
lists. It needs two more packages, `better-auth` and `@better-auth/drizzle-adapter`.

The guides are in [`docs/`](https://pavlovt.github.io/projects/hino/docs/README.md). If you know Nest, read
[Hino for agents](https://pavlovt.github.io/projects/hino/docs/for-agents.md) first.
