# Next.js

`torioki/next` has the client of a request, for Server Components of the App Router. With `<ToriokiProvider>` and `<Hydrate>` of [`torioki/react`](react.md#on-a-server), the HTML of the server has the data, and the browser asks for nothing while it takes the page over. The [example](https://github.com/pavlovt/torioki/tree/main/examples/next) is a whole app.

It needs Next.js 16 and React 19. Only the App Router is served.

## The client of a request

`requestClient` gives a function. Called in a Server Component, the function gives the client of the present request: the same one in the layout and the page of that request, through React's `cache()`, and another for the next request.

```ts file=lib/server.ts
import { requestClient } from 'torioki/next'

export const serverApi = requestClient({ origin: process.env.ORIGIN ?? 'http://localhost:3000' })
```

- **`origin` is where the server reaches the site itself.** A path is resolved against it. You say it, in a setting of the server: the `Host` of a request is the visitor's word, and torioki does not read it.
- **The visitor's cookies go to that origin and to no other.** A call to a URL of another origin, or with a `baseURL` elsewhere, is sent without them. Nothing else of the visitor's request is passed on. A `cookie` header that a call sets itself is left as it is.
- **What it keeps is this request's alone.** It needs no `scope`, and a `store` in its options is left out.
- It takes the other options of `createClient`, such as `headers`. With `openapi-typescript`, `requestClient<paths>(options)` is typed by the paths.

A redirect of the site to another origin is followed without the cookies: Node's `fetch` takes them off.

## The provider

The Client Components use the client of the app, which a module exports. On a server that client serves every visitor, so `<ToriokiProvider>` gives each render one of its own in its place. A client cannot be a prop of a Client Component, so the provider is rendered in a `'use client'` file:

```tsx file=app/providers.tsx
'use client'

import type { ReactNode } from 'react'
import { ToriokiProvider } from 'torioki/react'

export function Providers({ children }: { children: ReactNode }) {
  return <ToriokiProvider client={api}>{children}</ToriokiProvider>
}
```

```tsx file=app/layout.tsx
import type { ReactNode } from 'react'

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Providers>{children}</Providers>
      </body>
    </html>
  )
}
```

## A page

A Server Component awaits the calls of its page, and gives `api.dehydrate()` to `<Hydrate>`. The answers cross to the Client Components as props:

```tsx file=app/page.tsx
import { Hydrate } from 'torioki/react'

export default async function Page() {
  const api = serverApi()
  await api('/api/todos', { query: { status: 'open' } })
  return (
    <Hydrate data={api.dehydrate()}>
      <TodoList />
    </Hydrate>
  )
}
```

```tsx file=app/todo-list.tsx
'use client'

import { useQuery } from 'torioki/react'

export function TodoList() {
  const todos = useQuery<Todo[]>(api, { url: '/api/todos', query: { status: 'open' } })
  return (
    <ul>
      {todos.current?.map((todo) => (
        <li key={todo.id}>{todo.title}</li>
      ))}
    </ul>
  )
}
```

Write the call in the page as the query has it: a call is known by its URL, its query and its body. The client of the request is not the client of the provider, so nothing else joins the two.

- **A call that fails is not handed over.** Catch what the page can do without, such as a `401` of a visitor who is not signed in.
- **`<Hydrate>` can be in a layout and in a page.** Each gives what the client of the request knew when it was rendered.
- **A page that Next.js brings again**, after a link to it was followed, comes with new answers, and the queries that are shown take them.
- **A part of the address is the visitor's.** Check a `params` value before it becomes a part of a path: the call is made with their cookies.

```tsx file=app/todos/[id]/page.tsx
import { Hydrate } from 'torioki/react'

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params
  if (!/^\d+$/.test(id)) return <p>Not found</p>
  const api = serverApi()
  await api(`/api/todos/${id}`)
  return (
    <Hydrate data={api.dehydrate()}>
      <TodoList />
    </Hydrate>
  )
}
```

## What Next.js does to fetch

Next.js replaces `fetch` on the server. Read in Next.js 16.5.3:

- **It gives a second `GET` of one render the answer of the first**, when the URL and the headers are the same. A signal in the options of `fetch` turns that off, and the client of a request always gives one: torioki decides by itself what is asked again, so a call after a write reaches the server.
- **It keeps an answer for other requests only where it is told to**: `cache: 'force-cache'` or `next: { revalidate }` of a call, or `fetchCache` of a route. The client of a request sends `cache: 'no-store'` with every call that names neither, so a `fetchCache` that makes keeping the default does not reach a visitor's answer. A call that names one is passed as it is: `api('/api/prices', { cache: 'force-cache' })`. Next.js then keeps the answer by the URL and the headers, the cookie among them. `fetchCache = 'force-cache'` overrules `no-store`, and with `'only-cache'` Next.js refuses the call.
- **A page that asks for the client is rendered for each request.** `serverApi()` reads the headers of the request, which is what tells Next.js that the page cannot be made ahead.

## Signing in and out

As in [React](react.md#signing-out): after the visitor has signed in or out, `api.invalidate()` in the browser drops everything, and the queries that are shown ask again.

## Server Actions

A write that a Server Action makes happens on the server, so the client in the browser does not know of it and drops nothing. A `useQuery` can then go on with the answer from before the write. When the action has returned, drop what it changed in the browser, with [`api.invalidate()`](invalidation.md). `followChanges` alone is not enough: a feed that does not deliver leaves the old answers.

## Not tried

- `<Suspense>` and streaming, and `cacheComponents`.
- Route Handlers. In them, and in Server Actions, where React's `cache()` keeps nothing, each call of the function gives a new client, so nothing is shared, and nothing is joined either.
- The Pages Router, which has no Server Components: carry [`dehydrate()` and `hydrate()`](server-rendering.md) in the props of `getServerSideProps`.
