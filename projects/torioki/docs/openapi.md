# OpenAPI

A server that describes itself with an OpenAPI document gives the front end its types. The client then knows every path, what a call takes and what it gives, and a call that no longer fits the server does not compile. The two need not be in one repository or on one server: the document is all that passes between them.

[Hino](hino.md) writes the document from its routes and serves it at `GET /openapi.json`. Any other OpenAPI document does as well.

## A client that knows its API

[openapi-typescript](https://openapi-ts.dev/) writes the types of a document to a file:

```powershell
npx openapi-typescript https://api.example.com/openapi.json -o src/schema.d.ts
```

Give its `paths` to `createClient`:

```ts
import { createClient } from 'torioki'
import type { paths } from './schema.d.ts'

const api = createClient<paths>({ baseURL: 'https://api.example.com', cache: { staleTime: 60_000 } })

const todos = await api.get('/api/todos', { query: { status: 'open' } }) // { id, title, done }[]
const todo = await api.get('/api/todos/{id}', { params: { id: 7 } })
await api.patch('/api/todos/{id}', { done: true }, { params: { id: 7 } })
```

It is the same client: only its types are other ones. Nothing more is installed, and torioki does not read the document while the app runs.

| Of a call | Its type |
|---|---|
| the URL | A path of the document that has the method. |
| `params` | The values of `{id}` and the like. Required when the path has any. See [path parameters](calls.md#path-parameters). |
| `query` | The query the document declares, required when it requires a name. Any query when it declares none. |
| the body | The request body of the document. In `post`, `put` and `patch` it comes before the options. |
| what it gives | The body of the answers from 200 to 299, and `undefined` for one without a body. `unknown` when the document declares no such answer. |

The other options stay as they are. With a `responseType` such as `'text'` or `'blob'` a call gives that, whatever the document says.

A mistake is an error of the compiler, not a `404`:

```ts
import { createClient } from 'torioki'
import type { paths } from './schema.d.ts'

const api = createClient<paths>()

// @ts-expect-error: there is no such path
await api.get('/api/todo')
// @ts-expect-error: `id` is a number
await api.get('/api/todos/{id}', { params: { id: 'seven' } })
// @ts-expect-error: `{id}` needs its value
await api.get('/api/todos/{id}')
// @ts-expect-error: a todo needs a title
await api.post('/api/todos', {})
```

The type of an answer comes from the document, so it is not named in the call: `api.get<Todo>(...)` does not compile here. To name a part of a path elsewhere, such as the type of a variable, there are `DataOf`, `BodyOf`, `QueryOf` and `ParamsOf`:

```ts
import type { DataOf } from 'torioki'
import type { paths } from './schema.d.ts'

type Todo = DataOf<paths, '/api/todos/{id}', 'get'>
```

A URL with a scheme, such as `https://other.example.com/rates`, is another API than the document's. So is a `URL` or a `Request`. It is taken as it is and gives `unknown`.

What a call gives is the type of a good answer. With [`ignoreResponseError`](calls.md#a-status-that-is-not-thrown) the body of a failure comes in its place, and the type does not say so.

## In a query

[`query()`](svelte.md) reads the type of its answer from the path that its source gives, and so does [`useQuery()`](react.md) of React, whose source is the value itself:

```ts
const todos = query(api, () => ({ url: '/api/todos', query: { status: 'open' } }))
// todos.current is { id, title, done }[] | undefined

const todo = query(api, () => (selected.id === null ? null : { url: '/api/todos/{id}', params: { id: selected.id } }))
```

A path that needs no option may be given alone: `query(api, () => '/api/todos')`. A source that gives one path or another has the type of either answer.

The URL, `params` and the `query` are checked as in a call. A name that is not an option, such as `qurey`, is not caught in a source: TypeScript does not look for that in what a function returns.

## The paths in one place

`torioki paths` writes the paths of the document as one object, a level for each segment, to keep in the configuration of an app:

```powershell
npx torioki paths https://api.example.com/openapi.json -o src/api-paths.ts
```

From the paths `/api/sign-in`, `/api/me`, `/api/todos`, `/api/todos/{id}`, `/api/todos/{id}/comments` and `/api/users/{userId}/avatar` it writes:

```ts no-check
// src/api-paths.ts
export const apiPaths = {
  signIn: '/api/sign-in',
  me: '/api/me',
  todos: {
    $: '/api/todos',
    $id: {
      $: '/api/todos/{id}',
      comments: '/api/todos/{id}/comments',
    },
  },
  users: {
    $userId: {
      avatar: '/api/users/{userId}/avatar',
    },
  },
} as const
```

A value keeps its text as its type, so a call through the object is checked as one that writes the path out:

```ts
const config = { apis: apiPaths }

const todos = await api.get(config.apis.todos.$)
const todo = await api.get(config.apis.todos.$id.$, { params: { id: 7 } })
```

- A segment is a level, and `sign-in` is `signIn`.
- `{id}` is `$id`.
- A path with paths below it is under `$`, as `todos.$` and `todos.$id.$` are. One without them is the text itself, as `me` is.
- The segments that every path starts with, here `/api`, are not levels. The values keep them.
- There are no methods in it: one path serves a `GET` and a `POST`, and the method is the call's.

When the server adds a path below one that had none, the text becomes an object: `apis.me` is then `apis.me.$`, and the compiler shows every place that used it.

| Option | What it does |
|---|---|
| `-o`, `--output <file>` | The file to write. Without it the result is printed. |
| `--check` | Writes nothing, and fails when the file is not what would be written. |
| `--name <name>` | The name of the constant. `apiPaths` when left out. |
| `--prefix <path>` | The start of the paths that is not a level, such as `/api`. `''` keeps every segment. |
| `-H`, `--header <line>` | A header for the request of a URL, such as `'authorization: Bearer ...'`, for a document that is [protected](https://pavlovt.github.io/projects/hino/docs/openapi/). |

The document is a JSON file or the URL of one. `groupPaths(document)` and `pathsSource(document)` of `torioki/openapi` do the same in a script of your own.

## Keeping the files up to date

Both files are a copy of the server's document at the moment they were written. Three things keep the copy from getting old without anybody seeing it.

**Write them at every start and build.** A build then always has the present API, and a call that no longer fits fails it:

```json
{
  "scripts": {
    "api": "openapi-typescript https://api.example.com/openapi.json -o src/schema.d.ts && torioki paths https://api.example.com/openapi.json -o src/api-paths.ts",
    "predev": "pnpm api",
    "prebuild": "pnpm api"
  }
}
```

**Check them where the code is checked, and every night.** When the files are committed, write them again and fail if that changed anything: `pnpm api && git diff --exit-code src/schema.d.ts src/api-paths.ts`. For the paths alone, `torioki paths ... -o src/api-paths.ts --check` writes nothing and names what is new and what is gone:

```text
torioki: src/api-paths.ts is behind the document.
  + /api/todos/{id}/comments
  - /api/me
```

A file that a formatter has changed still passes. A run every night finds a change of the server when nobody touches the front end.

**Check the document where it is made.** In the server's own checks, write the document to a file with Hino's `createOpenApiDocument` and compare it with the one of the last release. A path that is gone then shows in the change that removes it, before any front end meets it.

None of this helps a front end that was built last week and meets a server that changed today. That is the server's part: it adds paths and fields, and does not change or remove what is published. For a change that breaks, Hino has [API versions](https://pavlovt.github.io/projects/hino/docs/controllers/).

## What a write drops

`params` are put in the path before the cache sees the request. So the `PATCH` above drops `/api/todos/7` and the lists at `/api/todos`, as [any write](invalidation.md#what-a-write-drops) does, and a call with `/api/todos/{id}` and one with `/api/todos/7` find the same answer.

When a write changes something else, drop it by hand:

```ts
await api.invalidate('/api/stock')
```

## Another typed client

A client that is made from an OpenAPI document by another library works over torioki when it takes a `fetch`. Give it `api.fetch`. [openapi-fetch](https://openapi-ts.dev/openapi-fetch/) is one:

```ts
import createTypedClient from 'openapi-fetch'
import { createClient } from 'torioki'
import type { paths } from './schema.d.ts'

const api = createClient({ baseURL: 'https://api.example.com', cache: { staleTime: 60_000 } })
const typed = createTypedClient<paths>({ baseUrl: 'https://api.example.com', fetch: api.fetch })

const { data, error } = await typed.GET('/api/todos/{id}', { params: { path: { id: 7 } } })
await typed.PATCH('/api/todos/{id}', { params: { path: { id: 7 } }, body: { done: true } })
```

The typed calls get the cache, the shared requests, the time limit and the retries. The types, the path, the query and the body stay those of openapi-fetch. It fills `{id}` before torioki sees the request, so a write drops as above.

`api.fetch` gives a `Response` whatever its status, so a bad status is what the typed client makes of it: openapi-fetch gives it as `error`, and does not throw. An answer with a bad status is not kept. A failure of the network or a [time limit](errors.md#time-limits) is thrown, as `fetch` throws it.

The options of torioki are those of the client that gave the `fetch`. A typed call can change two things. It can give one of [the `cache` strings of `fetch`](cache.md#turning-it-off):

```ts
await typed.GET('/api/todos', { cache: 'reload' }) // asks the server, and keeps the answer
```

And it can give another `fetch`, of a client with other options. `api.create()` makes one that keeps its answers in the same place:

```ts
const patient = api.create({ timeout: 60_000 })
await typed.GET('/api/todos', { fetch: patient.fetch })
```

Only openapi-fetch is tried here. Its [example](examples.md), and that of the client that knows its API, run with every change.

With [Hino](hino.md) on both ends in one repository, Hino's typed client needs no document and no generated file.
