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
- **For another account, such as a service with a token,** make a client from this one: `serverApi().create({ headers: { authorization }, credentials: 'omit' })`. Its answers are kept apart from the visitor's and are not handed over with them. Without `credentials: 'omit'` the visitor's cookie goes along too. See [A call as somebody else](cache.md#a-call-as-somebody-else).
- **What it keeps is this request's alone.** It needs no `scope`, and a `store` in its options is left out.
- It takes the other options of `createClient`, such as `headers`. With `openapi-typescript`, `requestClient<paths>(options)` is typed by the paths.

- **A cookie that the API sets does not reach the visitor.** An API that renews a session does so with any answer, and a Server Component can set no cookie: Next.js has no way for it, so torioki cannot pass it on as it does in Nuxt and Angular. Renew the session in `proxy.ts`, which runs before the page and may set cookies, or let the browser make the call that renews it.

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

- **Of a call that fails only [a status that stays](server-rendering.md#a-failure-is-handed-over-as-its-status) is handed over**, such as a `404`. After any other failure the browser asks again. Catch what the page can do without, such as a `401` of a visitor who is not signed in.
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

A write that a Server Action makes happens on the server, so the client in the browser does not know of it and drops nothing. A `useQuery` can then go on with the answer from before the write. With `actionDrops`, the client of the request tells the browser what its writes have dropped:

```ts file=lib/server.ts
import { requestClient } from 'torioki/next'

export const serverApi = requestClient({
  origin: process.env.ORIGIN ?? 'http://localhost:3000',
  actionDrops: true,
})
```

```ts no-check file=app/actions.ts
'use server'

export async function add(state: State, form: FormData) {
  await serverApi().post('/api/todos', { title: form.get('title') })
  redirect('/todos')
}
```

And `useActionDrops` of `torioki/next/client` drops the same in the browser when the action has ended:

```tsx file=app/add-form.tsx
'use client'

import { useActionState } from 'react'
import { useActionDrops } from 'torioki/next/client'

export function AddForm() {
  const [state, run, pending] = useActionState(add, {})
  useActionDrops(api, pending)
  return <form action={run}>…</form>
}
```

- **It works for an action that leads to another page** too, as with `redirect()`: the form goes while it is pending, and the drop is made then. An action that is called by hand is followed by `await takeActionDrops(api)`.
- **It is every drop of the action**: of each write by the rules of [`invalidates`](invalidation.md), also of a library that was given `serverApi().fetch`, and of `serverApi().invalidate()`. Where an action has several clients with `actionDrops`, also with another `baseURL` or `namespace`, it is the drops of all of them. A sign-in is a drop of everything: `await serverApi().invalidate()`.
- **It goes in a cookie** of the answer to the action, which ends after a minute: only the answer to that visitor has it. A page that takes longer than that to render after the action does not hear of the drop. It has the paths and the names of `tags`, and nothing of an answer, so give a tag no name that the visitor must not read. The page's own scripts have to read it, so it is not `HttpOnly`. What is too long for a cookie is a drop of everything, and so are the drops of an action that follows many others within that minute.
- **Next.js renders the page again** after an action that sets a cookie, as after `revalidatePath`. That is why it is not on by default.
- **Next.js also forgets the pages it has prefetched**, as after any action that sets a cookie: the links that are on screen are prefetched again after each such action. On a page with many links this is many more requests, and more calls of the API by the pages that are prefetched. Turn it on where an action's drops matter more than that, or give those links `prefetch={false}`.
- **Only paths of the site itself are told**, those of `origin` or of the origin of `baseURL`. A write to another origin says nothing: the page need not learn which addresses the server calls. Drop what depends on it by a path or a tag of `invalidates`.
- **What is shown is asked for again**, also when the page that the action led to has brought it: the browser cannot tell which of the two is newer.
- `followChanges` alone is not enough: a feed that does not deliver leaves the old answers.
- **With `followChanges` as well, a page asks twice after its own action.** The write is made on the server, so the browser has no `writeId` to know its own change by when the feed tells of it: what is shown is asked for once for the action and once for the feed.

The [example](https://github.com/pavlovt/torioki/tree/main/examples/next/app/actions) has both kinds of action.

## With `cacheComponents`

Tried with Next.js 16.5.3, in a build and with two visitors at once: a component in `<Suspense>` that awaits `serverApi()('/api/me')`, the same through `serverApi().create({ headers: { authorization }, credentials: 'omit' })`, or a call with those options. The page around it is made ahead, and the component is rendered for each request.

## Not tried

- `<Suspense>` and streaming, other than that.
- Route Handlers. In them, as in Server Actions, where React's `cache()` keeps nothing, each call of the function gives a new client, so nothing is shared, and nothing is joined either.
- The Pages Router, which has no Server Components: carry [`dehydrate()` and `hydrate()`](server-rendering.md) in the props of `getServerSideProps`.
