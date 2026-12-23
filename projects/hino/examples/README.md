# Hino examples

One small app per feature. Every folder has the same three files, and no folder needs
another, so one can be copied alone:

- `app.ts`: the code, with a comment at the top that says what it shows, which guide
  explains it, and what Nest would have had in its place. It exports the app's `options`
  and `buildApp()`.
- `main.ts`: starts it with `listen()`.
- `app.test.ts`: calls its routes through `createTestApp`, so it also shows how to test
  the feature.

All of them are type-checked and tested with the package, so they match the version they
come with.

```powershell
npx tsx examples/controllers/main.ts
```

## By task

| I want to                                                            | Example                                             |
| -------------------------------------------------------------------- | --------------------------------------------------- |
| see the features together in one small API                           | [basic-api](basic-api.md)                       |
| write a controller: paths, status codes, headers, redirects          | [controllers](controllers.md)                   |
| return `201`, `204` or a redirect                                    | [controllers](controllers.md)                   |
| validate a request body, path parameters or a query string           | [validation](validation.md)                     |
| remove fields from a response, such as a password hash               | [validation](validation.md)                     |
| read and check cookies                                               | [validation](validation.md)                     |
| answer with one of several statuses, such as `200` or `202`          | [validation](validation.md)                     |
| limit the size of a request body                                     | [validation](validation.md)                     |
| keep two versions of an API side by side                             | [versioning](versioning.md)                     |
| share a service between controllers                                  | [dependency-injection](dependency-injection.md) |
| inject a value, a factory or an interface (a token)                  | [dependency-injection](dependency-injection.md) |
| collect a list of providers under one token (`multi`)                | [dependency-injection](dependency-injection.md) |
| let two services use each other without a circular dependency        | [dependency-injection](dependency-injection.md) |
| have one object per request                                          | [dependency-injection](dependency-injection.md) |
| protect routes, and leave some public                                | [guards](guards.md)                             |
| check roles                                                          | [guards](guards.md)                             |
| pass the signed-in user from a guard to a handler                    | [guards](guards.md)                             |
| sign in with a JWT                                                   | [auth-jwt](auth-jwt.md)                         |
| check roles from a token, with the guards of `hinojs/auth`           | [auth-jwt](auth-jwt.md)                         |
| test a guarded route without a token                                 | [auth-jwt](auth-jwt.md)                    |
| have sign-up, sign-in and sessions done by better-auth               | [better-auth](better-auth.md)                   |
| check roles that better-auth keeps, and call its admin endpoints     | [better-auth](better-auth/admin.ts)                 |
| see a small project in several files, with a database and accounts   | [better-auth](better-auth.md)                |
| add CORS, security headers or a request id                           | [middleware](middleware.md)                     |
| write middleware that uses a service (Nest's interceptor)            | [middleware](middleware.md)                     |
| answer with an error                                                 | [errors](errors.md)                             |
| turn my own error classes into HTTP errors (Nest's exception filter) | [errors](errors.md)                             |
| read and check environment variables                                 | [config](config.md)                             |
| run code at startup and at shutdown                                  | [lifecycle](lifecycle.md)                       |
| add health endpoints: liveness and readiness                         | [lifecycle](lifecycle.md)                       |
| log every request, and find the lines of one request by its id       | [lifecycle](lifecycle.md)                       |
| shut down without dropping requests behind a load balancer           | [lifecycle](lifecycle/main.ts)                      |
| test routes without a server, with fakes for services                | [testing](testing.md)                      |
| run a method on a schedule (cron, interval)                          | [jobs](jobs.md)                                 |
| tell other parts of the app that something happened                  | [events](events.md)                             |
| do work after the response, with retries                             | [queues](queues.md)                             |
| run a cron job on one instance when the app runs as several          | [instances](instances.md)                       |
| tell every instance of the app that something changed                | [instances](instances.md)                       |
| write a plugin: my own decorator, routes, events and a clean stop    | [plugin](plugin.md)                             |
| publish an OpenAPI document and Swagger UI                           | [openapi](openapi.md)                           |
| call the API from TypeScript with checked types                      | [client](client.md)                             |
| use a database: tables, queries, a transaction (Drizzle, PostgreSQL) | [drizzle](drizzle.md)                           |
| write and apply database migrations                                  | [drizzle](drizzle.md)                        |
| test code that uses the database, without a database server          | [drizzle](drizzle.md)                      |
| not write `findById`, `insert` and `update` for every table          | [repository](repository.md)                     |
| use one transaction across services, and emit an event after commit  | [repository](repository.md)                     |
| return a page with a cursor, as a contract                           | [repository](repository.md)                     |
| render HTML pages, with a layout, a form and error pages             | [site](site.md)                                 |
| serve pages and a JSON API from one app                              | [site](site.md)                                 |
| let an AI agent call routes as tools (MCP)                           | [mcp](mcp.md)                                   |
| stream a response (server-sent events)                               | [streaming](streaming.md)                       |

## By folder

What each one shows, and what it needs to start, is in the guide
[Examples](https://pavlovt.github.io/projects/hino/docs/examples.md).

`auth-jwt`, `basic-api`, `better-auth`, `client`, `config`, `controllers`, `dependency-injection`,
`drizzle`, `errors`, `events`, `guards`, `instances`, `jobs`, `lifecycle`, `mcp`, `middleware`, `openapi`, `plugin`,
`queues`, `repository`, `site`, `streaming`, `testing`, `validation`, `versioning`.

`site` has a `views` folder with its BraceML files beside the three.

`drizzle` and `repository` have more files than the three: their tables, their Drizzle Kit
configuration and their migrations. Their own READMEs list them
([drizzle](drizzle.md), [repository](repository.md)).

`better-auth` is a small project and not one file: `app.ts` has the account routes and the
options, and the rest is in files of their own, which [its README](better-auth.md)
lists. It needs two more packages, `better-auth` and `@better-auth/drizzle-adapter`.

The guides are in [`docs/`](https://pavlovt.github.io/projects/hino/docs/README.md). If you know Nest, read
[Hino for agents](https://pavlovt.github.io/projects/hino/docs/for-agents.md) first.
