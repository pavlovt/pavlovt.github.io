# `resource`

`resource` is server data as state. Give it what to fetch for, and read `current`, `loading` and `error` where you show them. It keeps the answer of each value it was asked for, so going back to an earlier filter shows that list at once.

- [What it is](#what-it-is)
- [Quick start](#quick-start)
- [The two forms](#the-two-forms)
- [Reading the result](#reading-the-result)
- [Options](#options)
- [Caching in practice](#caching-in-practice)
- [Writing data](#writing-data)
- [Dependent and conditional fetches](#dependent-and-conditional-fetches)
- [Lists, search and pagination](#lists-search-and-pagination)
- [Errors and retries](#errors-and-retries)
- [Server rendering](#server-rendering)
- [Lifetime and the frameworks](#lifetime-and-the-frameworks)
- [When to use `resource`](#when-to-use-resource)
- [When `resource` is not enough](#when-resource-is-not-enough)
- [`resource` and TanStack Query compared](#resource-and-tanstack-query-compared)

The quick start is the demo of the Vite example app, which is tested in the browser with React Compiler on. The Vue and Angular example apps have the same demo, with a source that reads Vue's and Angular's state. The other samples are type-checked with the docs, not run in a browser.

## What it is

`resource()` is a plain function that gives back an object, as [`persisted`](reactivity.md#kept-in-the-browser-persisted) and `createSubscriber` do. There is no `$resource`, because it needs nothing from the transform. It is in `@re-runes/react/reactivity`, `@re-runes/vue/reactivity` and `@re-runes/angular/reactivity`, and works the same in the three.

It is a fetch that follows state, with a cache. There is no client, no provider and no key to write: the value that your first function gives is the key. It is small on purpose. It does not retry, page, poll or send writes. [When `resource` is not enough](#when-resource-is-not-enough) lists what it leaves to that library, which works beside it.

## Quick start

The filter is shared state. The resource in the rune file reads it in its first function, so a change of the filter fetches the other list, and every component that reads the resource shows it.

```ts file=api.ts
export type Todo = { id: number; title: string; done: boolean };

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init);
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  return response.json() as Promise<T>;
}

export const fetchTodos = (status: 'all' | 'open', signal?: AbortSignal) =>
  request<Todo[]>(`/api/todos?status=${encodeURIComponent(status)}`, { signal });
export const fetchTodo = (id: number, signal?: AbortSignal) => request<Todo>(`/api/todos/${encodeURIComponent(id)}`, { signal });
export const addTodo = (todo: { title: string }) =>
  request<Todo>('/api/todos', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(todo),
  });
export const updateTodo = (id: number, change: Partial<Todo>) =>
  request<Todo>(`/api/todos/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(change),
  });
```

```ts file=todos.rune.ts
import { $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';
import { fetchTodos } from './api';

export const filter = $state({ status: 'all' as 'all' | 'open' });

export const todos = resource(
  () => filter.status,
  (status, { signal }) => fetchTodos(status, signal),
  { staleTime: 5000 },
);
```

```tsx file=todo-list.tsx
import { filter, todos } from './todos.rune';

export function TodoList() {
  if (todos.loading && !todos.current) return <p>loading</p>;
  return (
    <section>
      <button onClick={() => (filter.status = filter.status === 'all' ? 'open' : 'all')}>showing {filter.status}</button>
      {todos.error ? (
        <p>
          failed <button onClick={() => todos.refetch()}>retry</button>
        </p>
      ) : null}
      <ul>
        {todos.current?.map((todo) => (
          <li key={todo.id}>{todo.title}</li>
        ))}
      </ul>
    </section>
  );
}
```

Nothing is fetched until a component reads the resource. Reading it never throws: a failed request is in `error`. Switching the filter back and forth shows each list from the cache for five seconds, with no request.

## The two forms

With a **source**, only the source is followed, and its value is the key of the answer. Prefer this form. The source is read in an effect, and so is the plain copy of its value that makes the key (as `$state.snapshot` makes it), so a source that gives an object follows changes deep inside it. What the fetcher reads is not followed.

```ts file=details.rune.ts
import { $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';
import { fetchTodo } from './api';

export const picked = $state({ id: undefined as number | undefined });

// `undefined`, `null` and `false` mean "do not fetch yet": nothing is requested, and `loading` is false.
export const details = resource(
  () => picked.id,
  (id, { signal }) => fetchTodo(id, signal),
);
```

With a **fetcher alone**, nothing is followed, and there is one answer, kept in one slot. It is the short form for a fetch that has no arguments. It fetches when it is first read, and again for `refetch`, `invalidate`, a stale answer when a reader comes, or `refetchOnFocus`. State that the fetcher reads is not followed; in development, reading it warns, once a fetch runs. Give that state as the source instead: `resource(() => page.n, (n, { signal }) => fetchPage(n, signal))`.

```ts file=everything.rune.ts
import { resource } from '@re-runes/react/reactivity';
import { fetchTodos } from './api';

export const everything = resource((context) => fetchTodos('all', context.signal));
```

The fetcher gets an `AbortSignal` in its last argument. Pass it to `fetch`. It aborts when the source changes or the last reader goes, unless a `load()` waits for it. A fetcher that ignores it is still safe: only the answer of the newest request is kept.

## Reading the result

| Member | What it is |
|---|---|
| `current` | The data of the current source value. Before the first answer, and for a value that has no answer yet, it is `initial` (`undefined` without it). It is held as it is, not made reactive: an object that the fetcher returned is not a proxy. With `initial`, its type is `T`, not `T` or `undefined`, as long as the `initial` that you give cannot be `undefined`. A field typed `Resource<T>` keeps the `undefined`: write `Resource<T, T>`. |
| `loading` | A request is running, or one will start because the answer is stale. It can be `true` with `error` set: a request runs again after one failed. With no reader, it is what the first reader will see. |
| `error` | What the last request threw, until a later one succeeds or the source changes. The data stays when a refetch fails. A request that rejects with `undefined` gives an `Error` that says so, so `error` is set whenever a request failed. |
| `previous` | With `keepPrevious`: `current` is the data of another source value than the one of now, which has no answer yet. Dim a list with it while another filter loads. `loading` is `true` for a refetch of the same value too, `previous` is not. It is `false` on the server. |
| `refetch()` | Fetches again for the source as it is now, and gives the answer. It waits for a later request that replaces it. It gives `undefined` if nothing came (it failed, was given up, or the source is idle), and never rejects. |
| `ensure()` | Gives a fresh answer as it is, or waits for the request that runs, and sends one only if there is neither. Two parts of an app that need the same data make one request. It takes `{ throw: true }` as `load()` does, which always sends a request and gives up the one that runs. |
| `invalidate()` | Marks every kept answer stale. If something reads the resource, the current one is fetched again, just after the code that called it. The promise ends with the answer, or at once if another `invalidate()` in the same moment replaced the request, and never rejects. |
| `clear()` | Drops every kept answer and the request that is running, and shows `initial` (`undefined` without it). If something reads the resource, the current source value is fetched again. Call it on sign-out: see [Data that belongs to a user](#data-that-belongs-to-a-user). |
| `set(value, { for })` | Writes the answer of the current source value, as fresh as one of the server, and drops a request that is running. With `for`, the answer of that source value: see [Writing data](#writing-data). |
| `update(fn, { for })` | Changes the answer that is kept, with a function that gets it and returns the next one. The answer keeps its age, and a request that is running goes on and replaces it. Without an answer it does nothing. `for` is as in `set`. |
| `patch(fn, { for })` | `update()` that also writes before the first answer: `fn` is then given `initial`, or `undefined`. A request that is running goes on and replaces it. See [Writing data](#a-part-of-the-answer-update). |
| `begin()` | Call it before the request of a write: it gives an object whose `set()` refuses an answer that is late. See [Answers that come late](#answers-that-come-late-begin). |
| `load()` | Fetches on the server too: see [Server rendering](#server-rendering). It gives the data, or `undefined` if the request failed. `load({ throw: true })` rejects with what the request threw. A `clear()` while it runs gives no answer. |
| `dehydrate()` | The answer as plain data for the page: see [Server rendering](#server-rendering). |

The reads (`current`, `loading`, `error` and `previous`) are state like any other: a component, a `$derived` and an `$effect` that read them update when they change. They share one version: what reads only `current` runs again when `loading` or `error` changes, so a refetch runs it twice even when the data is the same. A `$derived` of `current` changes only when `current` does, so what reads that `$derived` does not run again. A common check is `loading && !current`: the first load, with nothing to show yet. Once there is data, `loading` means "fetching again behind it". With `staleTime: 0`, `loading` is `true` after a `load()` of a resource that nothing reads: it says what the first reader's start will do.

## Options

| Option | Default | What it does |
|---|---|---|
| `initial` | `undefined` | `current` before the first answer, for a source value with no answer, and on the server. It counts as data: it is also the answer for the first source value, so with a `staleTime` above `0`, `initial: []` means that the first fetch is not made. Use it for data that you have, not as a placeholder (TanStack Query's `initialData` and `placeholderData` are the two). `dehydrate()` does not carry it: it is not an answer of the server. |
| `staleTime` | `0` | For how long, in milliseconds, an answer is shown without fetching again. |
| `keepPrevious` | `false` | While a new source value has no answer, show the data of the previous one. `previous` is `true` then. |
| `when` | | A function: ask only while it gives `true`. See [Only on its page](#only-on-its-page-when). |
| `max` | `50` | How many source values are kept. The least recently used go first. |
| `refetchOnFocus` | `false` | Fetch again, if stale, when the tab is shown again or the network returns. |
| `refetchOnReconnect` | as `refetchOnFocus` | Fetch again, if stale, when the network returns. |
| `refetchInterval` | | Fetch again every so many milliseconds while something reads the resource: see [Caching in practice](#caching-in-practice). |
| `hydrate` | | What `dehydrate()` gave on the server. |
| `name` | the name of the source function | Names the resource in a message. |
| `groups` | `[]` | What it is invalidated and cleared with: see [Several resources at once](#several-resources-at-once). |
| `follow` | | A function that runs while the resource is read, to hear what makes its answers old: see [Hearing a change from outside](#hearing-a-change-from-outside-follow). |

## Caching in practice

The answers are kept in a `Map`, by the source value as JSON with the keys in order. `{ a: 1, b: 2 }` and `{ b: 2, a: 1 }` are the same key. A source value must be plain JSON data, in production as in development: a function, a `Map`, a `Set`, a symbol, a cycle or a `BigInt` throws, naming the resource. So does a value that JSON writes as `{}` whatever it holds: a `RegExp` (give `regex.source`), a `URLSearchParams` (give `params.toString()`), an `Error`, or an object of a plain JS class that has no own data (`#` private fields, or accessors on the prototype only). Do not use an instance of a rune class as a source value as a whole: put the fields that matter into the source, as an object of those values (`() => ({ id: user.id, page: user.page })`). Give ids and strings, and let the fetcher look up the rest. A source value that cannot be keyed throws from the write that changed it, in production too. Values that JSON writes the same still have keys of their own: `NaN`, `Infinity` and `null` are three keys, and so are `{ a: undefined }` and `{}` (`-0` and `0` are one).

- **A change of source** aborts the request that runs, and shows the answer kept for the new value at once, in the same render. If that answer is stale, it is fetched again behind it, with `loading` true. The `error` of the old value is not shown for the new one.
- **No kept answer.** `current` is `initial`, so that data of one filter is never shown under another. With `keepPrevious: true` it is the data of the previous value instead, which avoids a flash of the loading state in a list that is paged or searched, and `previous` is `true` while it is. If the source has the user's id, that data is another user's until you call [`clear()`](#data-that-belongs-to-a-user).
- **`staleTime`.** With `0` an answer is stale as soon as it comes: it is shown when its value is read again, and fetched again behind it. A number is a time in milliseconds, and `Infinity` never fetches again unless `refetch` or `invalidate` says so. Reading it again with the same value changes nothing, whatever the time is.
- **`max`** limits the kept values. The least recently used go first. The default `50` is enough for a filter or a page number; lower it for large answers.
- **`invalidate()`** marks all of the kept answers stale. Use it after a write. The current one is fetched again if something reads the resource, and the others when their value is read. `loading` is `true` at once, and the request is sent in a microtask, just after the code that called it: several calls make one request, a `set()` that follows makes none, and nothing is sent if the last reader has gone by then, as with [`clear()`](#data-that-belongs-to-a-user).
- **`refetchOnFocus`** fetches again, if the answer is stale, when the tab becomes visible and when the browser comes back online. It listens only while something reads the resource.
- **`refetchOnReconnect`** does the second of these alone: `{ refetchOnReconnect: true }` fetches when the browser comes back online and not when the tab is shown. `refetchOnFocus: true` turns it on too, unless you give `refetchOnReconnect: false`.
- **`refetchInterval`** asks again every so many milliseconds, whatever `staleTime` is, with one timer for the resource however many readers it has, and none when it has no reader. It skips a turn while a request still runs, so a slow server is not asked twice. In a hidden tab it asks for nothing, and once when the tab is shown again if a turn was missed. For [`pages`](#a-list-that-grows-pages) each turn asks for every page that is shown.
- **One request per value.** A start that finds a request running for the same value joins it, instead of making another.
- **StrictMode and swaps.** When the last reader goes, the request is aborted only after a microtask. A reader that comes in the same commit keeps it, so StrictMode mounting twice, or one component replacing another that shows the same resource, makes one request.

```ts file=search.rune.ts
import { $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';
import { fetchTodos } from './api';

export const view = $state({ status: 'all' as 'all' | 'open' });

export const searched = resource(
  () => view.status,
  (status, { signal }) => fetchTodos(status, signal),
  { staleTime: 30_000, keepPrevious: true, max: 20, refetchOnFocus: true, name: 'todos' },
);
```

## Data that belongs to a user

The answers are kept by the source value only. If the data is one user's, a second user who signs in on the same page, within `staleTime`, finds the first user's answer under the same key and sees it. Two things prevent that:

- **Put the user's id in the source**, so that another user is another key: `() => session.userId`, or `() => ({ userId, page })`. While nobody is signed in the source is `undefined`, and nothing is fetched.
- **Call `clear()` on sign-out.** It drops every kept answer and the request that is running, so that the data of the user who left is neither shown nor kept in memory.

```ts file=orders.rune.ts
import { $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';

export const session = $state({ userId: undefined as number | undefined });

export const orders = resource(
  () => session.userId,
  (userId, { signal }) => fetch(`/api/users/${encodeURIComponent(userId)}/orders`, { signal }).then((r) => r.json() as Promise<string[]>),
  { staleTime: 60_000, name: 'orders' },
);

export function signOut() {
  session.userId = undefined;
  orders.clear();
}
```

`clear()` also forgets `initial` as the answer for the first source value and what `load()` or `hydrate` gave. If something reads the resource when it is called, the current source value is fetched again; with the source `undefined` there is nothing to fetch. That request is sent in a microtask, just after the code that called `clear()`. If the last component that reads the resource is gone by then, nothing is sent. In React that is so when the route is changed just before `clear()` and is rendered at once; in a transition (`startTransition`, as many routers do), or with a router that changes the route later, the old page is still there and its request is sent. In Vue it is so for a resource made in the `setup` of the page that is left. In Angular, which renders in a later task, and for a resource made at module level in Vue, the request is sent. To be sure, wait until the next page is shown before you call `clear()`, or give the resource a source that is `undefined` when nobody is signed in. On the server it empties the cache and fetches nothing.

### Another tab, and the Back button

`clear()` acts in the page that calls it. Two pages may still show the data of a user who has gone: another tab of the same site, and a page that the browser restores from its back/forward cache, which comes back with the memory that it had. A group of what belongs to the user takes care of both:

```ts file=visitor.rune.ts
import { resource, resourceGroup } from '@re-runes/react/reactivity';

export const visitor = resourceGroup('visitor', { clearOnRestore: true, tabs: 'my-shop/visitor' });

export const invoices = resource(
  ({ signal }) => fetch('/api/invoices', { signal }).then((r) => r.json() as Promise<string[]>),
  { groups: [visitor] },
);

export async function leave() {
  await fetch('/api/session', { method: 'DELETE' });
  // Here, and in every other tab that has the shop open.
  visitor.clear();
}
```

- **`clearOnRestore: true`** clears the group when the page comes back from the back/forward cache (the `pageshow` event with `persisted`). What is on the screen is fetched again. A page that is loaded in the usual way is not touched. The other tabs are not told.
- **`tabs`** passes each `clear()` of the group on to the groups with the same `tabs` name in the other tabs, through a [`BroadcastChannel`](https://developer.mozilla.org/docs/Web/API/BroadcastChannel). A tab that hears it does not pass it on again. Only `clear()` of the group is passed on: not `invalidate()`, and not `clear()` of one resource.
- **The name is heard by the whole origin**, so by every app at that address: begin it with the name of your app. That is why it is not taken from the name of the group.
- A page in the back/forward cache hears nothing from other tabs, so `tabs` clears on restore too, with or without `clearOnRestore`.
- Call `clear()` when the server has ended the session, or has begun the next one: the other tabs ask at once.
- It hears what calls `clear()`, and nothing else. When a session ends or changes in another way (it expires, or another app on the origin signs in), compare the user in the answer of your fetcher.
- On a server the two options do nothing. In a browser without `BroadcastChannel`, `tabs` does no more than `clearOnRestore`.

## Writing data

A write is a plain async function. Send it, and then tell the resource. `invalidate()` fetches the lists again, `refetch()` the current one, and `set()` shows what you already know. Nothing else is needed: there is no mutation object.

An **optimistic update** is `set()` before the request. The rollback is yours: keep what was there, and put it back if the request fails. Do both with the `set()` that [`begin()`](#answers-that-come-late-begin) gives: it does not put back the list of a user who has signed out meanwhile, or undo a newer write that began with `begin()` too. It does undo an `update()` or a plain `set()` that came meanwhile, such as an item that the server pushed: the `invalidate()` at the end below brings that back. Without one, take back only your own change: `if (!write.cleared) todos.update((now) => now.map((item) => (item.id === todo.id ? todo : item)), list)`.

```ts file=toggle.ts
import { updateTodo, type Todo } from './api';
import { filter, todos } from './todos.rune';

export async function toggle(todo: Todo) {
  const write = todos.begin();
  // The list that is shown now: another may be when the request has failed.
  const list = { for: filter.status };
  const before = todos.current;
  // Shown at once.
  write.set((before ?? []).map((item) => (item.id === todo.id ? { ...item, done: !item.done } : item)), list);
  try {
    await updateTodo(todo.id, { done: !todo.done });
  } catch (error) {
    // The request failed: put back what was shown before.
    if (before) write.set(before, list);
    throw error;
  } finally {
    // Either way, fetch the lists again: the server is right.
    await todos.invalidate();
  }
}
```

When you need no rollback, it is shorter: add the item, send it, and fetch again.

```ts file=add-todo.ts
import { addTodo } from './api';
import { todos } from './todos.rune';

export async function add(title: string) {
  todos.set([...(todos.current ?? []), { id: -1, title, done: false }]);
  await addTodo({ title });
  await todos.invalidate();
}
```

With GraphQL it is the same: see [GraphQL](graphql.md).

If the write is a form, keep a `pending` flag in your own `$state`. There is no mutation lifecycle (`onMutate`, `onError`, `onSettled`): the function above is all of it.

### A part of the answer: `update()`

`set()` says "this is the answer": it is fresh, and a request that runs is dropped. Often you know only a part: a price that the server pushed, or a stock count that came back with an order. `update()` changes that part in the answer that is kept. The answer stays as old as it was, so it is fetched again when it would have been, and a request that is running goes on and replaces it. Return a new object, as for `$state.raw`: do not change the one you are given. With no answer for the source value there is nothing to change, and the function is not called.

`patch()` is the same, and also writes before the first answer: `messages.patch((list = []) => [...list, pushed])`. What it wrote then is not an answer: the next reader asks for one, and `dehydrate()` does not give it. Like `update()` it leaves a running request alone, and the answer replaces what you wrote with what the server knew when it was asked. So use it for what that answer has as well, and `set()` for what is newer than every request.

### The answer of another source value: `for`

A write takes time, and the user may have gone to another page before it answers. `set()` would then write the answer of one product as the data of another. `for` names the source value that the data belongs to. It is what the source gives, and TypeScript checks it. The answer is kept for that value, and shown only if it is the current one. A value that means "do not fetch" (`undefined`, `null` or `false`) writes nothing, but the types leave it out, so check an id that may be missing first. A field whose value is `undefined` makes another key than a missing field: give `for` the same shape as the source.

```ts file=product.rune.ts
import { $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';

export interface Product {
  id: string;
  price: number;
  stars: number;
}

export const route = $state({ product: 'shirt' });

export const product = resource(
  () => route.product,
  (id, { signal }) => fetch(`/api/products/${id}`, { signal }).then((r) => r.json() as Promise<Product>),
  { staleTime: 60_000 },
);

/** The answer is the whole product, and `id` may no longer be the one that is shown. */
export async function rate(id: string, stars: number) {
  const response = await fetch(`/api/products/${id}/stars`, { method: 'POST', body: JSON.stringify({ stars }) });
  product.set((await response.json()) as Product, { for: id });
}

/** A message of the server has the price alone. Does nothing for a product that was never fetched. */
export function priceChanged(id: string, price: number) {
  product.update((current) => ({ ...current, price }), { for: id });
}
```

### Answers that come late: `begin()`

`set()` writes whatever it is given. Two things can go wrong when what it is given is the answer of a request:

- **Two writes overlap.** The user clicks twice, and the answer of the first click comes last. It lacks what the second did, and replaces it.
- **The user has gone.** `clear()` drops the answers and the requests of a resource, but not a write that is under way. Its answer would be shown to the next user.

`begin()` takes a place in the order before the request is sent. The `set()` of what it gives is the same `set()`, with an answer: `true` if it has written, and `false` if it has written nothing, because a write that began later has already written, or because the resource was cleared since. Then ask what is true now.

```ts file=basket.rune.ts
import { resource, resourceGroup } from '@re-runes/react/reactivity';

interface Basket {
  lines: string[];
}
interface Profile {
  name: string;
  itemCount: number;
}

export const visitor = resourceGroup('visitor');

const json = async <T>(response: Promise<Response>) => (await response).json() as Promise<T>;

export const basket = resource(({ signal }) => json<Basket>(fetch('/api/basket', { signal })), { groups: [visitor] });
export const profile = resource(({ signal }) => json<Profile>(fetch('/api/profile', { signal })), { groups: [visitor] });

/** The answer is the whole basket. */
export async function add(product: string) {
  const write = basket.begin();
  const answer = await json<Basket>(fetch('/api/basket', { method: 'POST', body: product }));
  if (!write.set(answer)) void basket.invalidate();
}

/** The answer has what two resources show: one `begin()` of the group. */
export async function empty() {
  const write = visitor.begin();
  const answer = await json<{ basket: Basket; profile: Profile }>(fetch('/api/basket', { method: 'DELETE' }));
  if (!write.set(basket, answer.basket)) void basket.invalidate();
  if (!write.set(profile, answer.profile)) void profile.invalidate();
  // Nothing of it is for the one who is here now.
  if (write.cleared) return;
  document.title = 'Your basket is empty';
}
```

What counts, and what does not:

- **The order is the order of `begin()`.** An older write is refused only once a newer one has written. While the newer one is under way, the older answer is shown, and then replaced.
- **A write that failed counts for nothing.** It never calls `set()`, so an older answer that comes after it is written. If the failed one may have been done all the same (the connection was lost), call `invalidate()` where you catch the error. An older answer that comes before that request has ended still takes its place.
- **Resources and groups share one order.** A write that began with `basket.begin()` and one that began with `visitor.begin()` are compared by when they began. What is compared is what each has written: in a group, each resource on its own.
- **Each source value has its own order.** An answer for one product never refuses that of another. A resource with a source needs `for` here, and TypeScript asks for it: the source may have moved while the request ran. `for` with a value that means "do not fetch" writes nothing and gives `false`.
- **`clear()` refuses every write that began before it**, of the resource, and of the group when the group was cleared. A write of the group can go to a resource that is not a member: it is refused with the rest after `clear()` of the group. `cleared` says that this happened, for what is not in a resource: a message, a change of page, an `update()`. `clear()` of one member does not set it for a write of the group; only that member refuses.
- **`set()` and `update()` of the resource itself have no place in the order.** They are written as ever, and refuse nothing: a `set()` of an older write, also one that puts back what was there before, replaces what they wrote. For an optimistic update, call `set()` of the write before the request and again with the answer: the late answer of an older write then does not undo what is shown.
- **`invalidate()` refuses nothing.** `set()` after it stands, and no request is made.

It is the order in which you sent them, not the order in which the server did the work. If the server can do two writes that overlap in the other order, send the second after the first has answered, or call `invalidate()` after the last.

### Several resources at once

One write often makes several resources old, and a sign-out clears all that belong to the visitor. `resourceGroup(name)` gives a group, and each resource names its groups where it is made. A resource that is added later joins there, so no list of names has to be kept up to date.

```ts file=account.rune.ts
import { resource, resourceGroup } from '@re-runes/react/reactivity';

/** All that belongs to the visitor. */
export const visitor = resourceGroup('visitor');
/** What an order changes. */
export const ordered = resourceGroup('ordered');

const get = async <T>(url: string, signal: AbortSignal) => (await (await fetch(url, { signal })).json()) as T;

export const orders = resource(({ signal }) => get<{ id: string }[]>('/api/orders', signal), { groups: [visitor, ordered] });
export const stock = resource(({ signal }) => get<Record<string, number>>('/api/stock', signal), { groups: [ordered] });

export async function order(product: string) {
  await fetch('/api/orders', { method: 'POST', body: JSON.stringify({ product }) });
  // Those that something reads are fetched again now, and the others when they are read.
  await ordered.invalidate();
}

export async function signOut() {
  await fetch('/api/session', { method: 'DELETE' });
  visitor.clear();
}
```

- `resourceGroup(name, options)` can also clear its members in other tabs, and when the browser restores the page: see [Another tab, and the Back button](#another-tab-and-the-back-button).
- `resourceGroup(name, { onError })` hears each failed request of its members: see [Errors and retries](#errors-and-retries).
- `invalidate()` and `clear()` call the same method of each member. The promise of `invalidate()` ends when all of the requests have (a request that was replaced meanwhile is not waited for).
- To keep the answer that a write gave for one member, call `set()` on it after `invalidate()` of the group: no request is made for that one.
- A group is an object that you import, not a name: `groups: ['visitor']` is a TypeScript error and throws. Two groups with the same name are two groups.
- It does not keep its members in memory: a resource that a component made goes with the component.
- On the server a group has no members, since a module is shared by every request there. Call `clear()` on the resource itself if you need it.

## Dependent and conditional fetches

A source that gives `undefined`, `null` or `false` means "do not fetch yet". It replaces an `enabled` option. Nothing is requested, and `loading` is false.

A second resource can wait for a first one by reading its `current` in its source.

```ts file=owner.rune.ts
import { resource } from '@re-runes/react/reactivity';
import { details as todo } from './details.rune';

// Waits until the todo is there, then asks for what depends on it.
export const related = resource(
  () => (todo.current ? { title: todo.current.title } : undefined),
  ({ title }, { signal }) => fetch(`/api/related?title=${encodeURIComponent(title)}`, { signal }).then((r) => r.json() as Promise<string[]>),
);
```

`details` is the resource of the page above, shared: reading `related` starts it too, so nothing runs for the two until a component reads `related`.

### Only on its page: `when`

A query with no variables has no source to be `undefined`. `when` says when it may ask: while the page that shows it is open, while the user is signed in, while a panel is unfolded. It is followed like a source, and it can stand beside one.

```ts file=saved.rune.ts
import { $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';

export const router = $state({ path: '/' });

export const saved = resource(
  ({ signal }) => fetch('/api/saved', { signal }).then((r) => r.json() as Promise<string[]>),
  { when: () => router.path === '/saved' },
);

/** From any page: the answer of a write is kept for when the page is opened. */
export async function save(id: string) {
  const write = saved.begin();
  const response = await fetch('/api/saved', { method: 'POST', body: id });
  if (!write.set((await response.json()) as string[])) void saved.invalidate();
}
```

- **While it gives `false`** nothing is requested, by `refetch()` and `load()` neither. The request that runs is aborted, and `loading` is `false`. The answer that is kept is still shown, with its `error` if there is one.
- **When it turns `true`** it is as if a first reader came: a stale answer is shown and fetched again behind it, and a fresh one (`staleTime`) is shown alone.
- `set()`, `update()`, `invalidate()` and `clear()` work as ever, and need no `for` where there is no source. `invalidate()` and `clear()` send nothing: the answer is fetched when `when` turns `true`.
- **With a source**, both must hold. The source is followed while `when` is `false` too, so `set()` writes for the source value of now. An idle source has no answer to show, and one that `when` holds back has: that is the difference between the two.

It matters most where a resource is followed though its page is not open: at [module level in Vue and Angular](#lifetime-and-the-frameworks), and in a class in React, whose resources start when a component reads the class.

## Lists, search and pagination

Put the page and the search in the source, as one object. Each page and query is a key of its own, so a page you have seen is shown at once when you go back.

```ts file=paged.rune.ts
import { $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';
import type { Todo } from './api';

export const query = $state({ page: 1, text: '' });

export const page = resource(
  () => ({ page: query.page, text: query.text }),
  async (params, { signal }) => {
    const response = await fetch(`/api/todos?page=${params.page}&q=${encodeURIComponent(params.text)}`, { signal });
    return (await response.json()) as { items: Todo[]; pages: number };
  },
  // Keep the page that is shown while the next one loads.
  { keepPrevious: true, staleTime: 10_000 },
);
```

`previous` says that the rows are those of the page before, so they can be dimmed:

```tsx file=paged.tsx
import { page } from './paged.rune';

export function Page() {
  return (
    <ul aria-busy={page.previous} style={{ opacity: page.previous ? 0.5 : 1 }}>
      {page.current?.items.map((todo) => (
        <li key={todo.id}>{todo.title}</li>
      ))}
    </ul>
  );
}
```

### A list that grows: `pages`

For a list that shows more as you scroll, or behind a "more" button, `pages` asks for one page after another and keeps them together. `current` is the pages so far, and `more()` asks for the next one.

```ts file=feed.rune.ts
import { $state } from '@re-runes/react';
import { pages } from '@re-runes/react/reactivity';
import type { Todo } from './api';

interface TodoPage {
  items: Todo[];
  nextCursor?: string;
}

export const search = $state({ text: '' });

export const feed = pages(
  () => search.text,
  async (text, { cursor, signal }): Promise<TodoPage> => {
    const query = new URLSearchParams({ q: text, ...(cursor && { cursor }) });
    return (await fetch(`/api/todos?${query}`, { signal })).json();
  },
  // The cursor of the page after `last`, or `undefined` when there is none.
  { next: (last: TodoPage) => last.nextCursor },
);

export const remove = (id: number) =>
  feed.update((all) => all.map((page) => ({ ...page, items: page.items.filter((todo) => todo.id !== id) })));
```

```tsx file=feed.tsx
import { feed } from './feed.rune';

export function Feed() {
  if (feed.error && !feed.current) return <p>Could not load the list.</p>;
  return (
    <>
      <ul>
        {feed.current?.flatMap((page) => page.items).map((todo) => (
          <li key={todo.id}>{todo.title}</li>
        ))}
      </ul>
      {feed.hasMore && (
        <button disabled={feed.loadingMore} onClick={() => void feed.more()}>
          {feed.loadingMore ? 'loading' : 'more'}
        </button>
      )}
    </>
  );
}
```

It is a resource whose answer is the list of pages, so every option and member on this page is there. What it adds:

| Name | What it is |
|---|---|
| `next(last, source, pages)` | An option, and required. It gives the cursor of the page after `last`, or `undefined` at the end. `pages` is the list up to `last`, for an API that takes an offset and gives bare arrays: `(last, _, pages) => (last.length === 20 ? pages.flat().length : undefined)`. The fetcher gets it as `cursor`, which is `undefined` for the first page. A cursor is whatever your server needs: a string, or a page number. It runs on each read of `hasMore`, so it only computes. |
| `all` | An option. With `true` every request reads to the end, and `more()` does nothing. |
| `more()` | Asks for the next page and adds it. A second call while it runs joins the first. It does nothing while `hasMore` is `false`, and never rejects. |
| `hasMore` | The list has a page after it. |
| `loadingMore` | A request that `more()` started is running. `loading` is `true` then too, so the first load is `current === undefined && loading`. |
| `moreError` | What the last `more()` threw, until a request succeeds or the source changes: put "try again" under the last row with it. `error` has it too, and what a failed `refetch()` threw is in `error` alone. |

- **Each source value keeps its own list**, with as many pages as it had. When you go back to an earlier search, its pages show at once.
- **A refetch asks for every page that is shown**, in order, each with the cursor of the new page before it, and shows them together at the end. So `refetch()`, `invalidate()` and a stale start cost one request for each page. If the list has become shorter, it stops early.
- **`more()` on a list that was invalidated, or while the list is asked for,** asks for the whole list and one page more, so old and new pages are never mixed. A `refetch()`, an `invalidate()` or a `load()` while `more()` runs does the same, and the promise of `more()` ends with that request.
- **`update()` and `set()` are given all the pages.** An `update()` made while `more()` runs stays when the page comes. A `set()` drops that page.
- **When `more()` fails**, `error` and `moreError` are set and the pages stay. The next `more()` asks for the same page.
- **A state that the source gives is copied**, so that a later page is asked for with the values that the first page was asked for with.
- **On a server** `load()` asks for the first page (or all of them with `all`), `dehydrate()` gives every page that is kept, and in the browser `more()` goes on from the last.

With an [HTTP client](#with-an-http-client), `bindPages(client)` gives a `pages` with no fetcher. The cursor is then the call of the next page, and one constant says where the cursor goes in your API:

```ts file=http-pages.ts
import { bindPages, fetchClient, type FetchCall } from '@re-runes/react/reactivity';

export const pages = bindPages(fetchClient({ baseURL: '/api' }));

export interface Paged<T> {
  items: T[];
  nextCursor?: string;
}

/** Where the cursor of this API goes. `first` is the call that the source gave. */
export const CURSOR = {
  next: (last: Paged<unknown>, first: string | FetchCall): FetchCall | undefined => {
    if (!last.nextCursor) return undefined;
    const call = typeof first === 'string' ? { url: first } : first;
    return { ...call, query: { ...call.query, cursor: last.nextCursor } };
  },
};
```

```ts file=messages.rune.ts
import { CURSOR, pages, type Paged } from './http-pages';

export const messages = pages<Paged<{ id: number; text: string }>>(() => ({ url: '/messages', query: { limit: 20 } }), CURSOR);
```

There is no window of pages and no page before the first. For those, and for a list of which only the last pages are asked for again, use [TanStack Query](tanstack-query.md).

### Waiting until the user stops typing

There is no option for it. Keep two values: what is typed, and what is asked for, which follows it after a pause. The source reads the second. An `$effect` starts a timer for each change, and what it returns stops the timer of the change before.

```ts file=search-box.rune.ts
import { $effect, $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';
import type { Todo } from './api';

export class SearchBox {
  /** What is in the input. */
  text = $state('');
  /** What is asked for. */
  #asked = $state('');

  readonly results = $state.raw(
    resource(
      // Nothing is fetched for an empty search.
      () => this.#asked || undefined,
      async (text, { signal }) => {
        const response = await fetch(`/api/todos?q=${encodeURIComponent(text)}`, { signal });
        return (await response.json()) as Todo[];
      },
      // The results of the text before stay while the next ones load.
      { keepPrevious: true, staleTime: 10_000 },
    ),
  );

  constructor() {
    $effect(() => {
      const next = this.text.trim();
      // An empty input is empty at once.
      const timer = setTimeout(() => (this.#asked = next), next ? 300 : 0);
      return () => clearTimeout(timer);
    });
  }

  type(text: string) {
    this.text = text;
  }

  /** The user typed, and it has not been asked for yet or is being fetched. */
  get pending() {
    return this.text.trim() !== this.#asked || this.results.loading;
  }
}
```

```tsx file=search-page.tsx
import { useFactory } from '@re-runes/react';
import { SearchBox } from './search-box.rune';

export function SearchPage() {
  const search = useFactory(() => new SearchBox());
  return (
    <>
      <input aria-label="Search" value={search.text} onChange={(event) => search.type(event.target.value)} />
      <ul aria-busy={search.pending}>
        {search.results.current?.map((todo) => (
          <li key={todo.id}>{todo.title}</li>
        ))}
      </ul>
    </>
  );
}
```

The timer runs while the component is shown, and stops with it. To have the search in the address bar too, assign a [`searchParam`](reactivity.md#state-in-the-url-searchparam) in the timer in place of `#asked`.

## A resource for each key: `keyed`

A resource has one source value at a time. When a component needs the data of a prop, or two components show two ids at once, make one resource for each id. `keyed` keeps them:

```ts file=user.rune.ts
import { keyed, resource } from '@re-runes/react/reactivity';

export interface User {
  id: string;
  name: string;
}

export const userOf = keyed((id: string) =>
  resource(async ({ signal }) => (await (await fetch(`/api/users/${id}`, { signal })).json()) as User, { staleTime: 60_000 }),
);

export async function rename(id: string, name: string) {
  await fetch(`/api/users/${id}`, { method: 'PATCH', body: JSON.stringify({ name }) });
  // Only if somebody asked for this user: a write makes no resource.
  userOf.get(id)?.update((user) => ({ ...user, name }));
}
```

```tsx file=user-name.tsx
import { userOf } from './user.rune';

export function UserName({ id }: { id: string }) {
  const user = userOf.of(id);
  return <b>{user.current?.name ?? (user.loading ? '…' : 'unknown')}</b>;
}

/** It is no hook, so it may be called on a condition, and in a hook of your own. */
export function useUserName(id: string | undefined) {
  return id === undefined ? undefined : userOf.of(id).current?.name;
}
```

| Name | What it does |
|---|---|
| `of(key)` | The resource of a key. It is made the first time, and the same one is given after that. It may be called while a component renders. |
| `get(key)` | The resource of a key if it was made, or `undefined`. For a write or an event that should make none. |
| `values()` | Every resource that is kept, for a write that reaches them all. |
| `keys()` | The key of each of them, in the same order. |
| `delete(key)` | Forgets what a key has: its answers go, and a running request is aborted. One that is still read stays the resource of its key and asks anew, as with `clear()`, so leave the page of a thing before you delete it here. Any other leaves the family. |

- **Two components with one key share one request.** A list of a hundred comments by ten people asks for ten.
- **A new key never shows the data of the key before.** It is `loading` from its first render, and a key that was read before shows its answer at once. So `keepPrevious` does nothing across keys. In React, [`useKeepPrevious`](#the-answer-of-the-key-before-react) keeps the answer of the key before on the screen.
- **The key is plain data**, as a source value is: `of({ space, page })` needs no joined string, and the order of the properties does not matter.
- **What the function makes is any resource**: `resource`, `pages`, or one of an [HTTP client](#with-an-http-client). The options are the same for every key. What differs between two reads belongs in the key.
- **`max`** (the second argument, `keyed(make, { max: 200 })`, default `50`) is how many resources that nothing uses are kept. The least recently asked for goes first. One that is read, that has a request running, or that was asked for within the last second is in use: it is never dropped and does not count, so a page can show more than `max` and pushes out nothing by that. One that was dropped in a render that took longer is back once the component reads it.
- **`max: 0`** keeps none that nothing reads. One goes as soon as its last reader has gone, so a list of [`pages`](#a-list-that-grows-pages) starts at its first page, and as `loading`, each time it is opened. A component that takes the place of another in the same render keeps the resource. One that was never read, such as one that you loaded ahead with `load()`, waits for its reader until a new key is asked for more than a second later.
- **To ask for several at once** use `load()`: `await Promise.all(ids.map((id) => userOf.of(id).load()))` gives each its own answer. One shared resource whose source you move from id to id gives the last answer to every caller.
- **At sign-out**, give each resource a [group](#data-that-belongs-to-a-user) in the function. `group.clear()` then reaches all of them.
- **On a server nothing is kept.** `of(key)` makes a new resource at each call there, so that no visitor sees the data of another, and a component shows its fallback until the browser asks.
- **In Vue and Angular** the resources belong to no component, and nothing says when the last reader of one has gone. So one that was read is never dropped, also with `max: 0`, and development warns when there are more than `max` of them. There, a component often needs no family: make the resource in the component, with the prop in its source.

### The answer of the key before (React)

`useKeepPrevious(family.of(key))` gives the resource of the key. While that has no answer yet, `current` is what the component showed last and `previous` is `true`, as with `keepPrevious` of one resource:

```ts file=projects.rune.ts
import { keyed, resource } from '@re-runes/react/reactivity';

export const projects = keyed((filter: string) =>
  resource(
    () => filter,
    (filter, { signal }) => fetch(`/projects?filter=${filter}`, { signal }).then((answer) => answer.json() as Promise<string[]>),
  ),
);
```

```tsx file=project-list.tsx
import { useKeepPrevious } from '@re-runes/react';
import { projects } from './projects.rune';

export function ProjectList({ filter }: { filter: string }) {
  const list = useKeepPrevious(projects.of(filter));
  if (list.error) return <p>Could not load.</p>;
  return (
    <ul style={{ opacity: list.previous ? 0.5 : 1 }}>
      {list.current?.map((name) => <li key={name}>{name}</li>)}
    </ul>
  );
}
```

It is a hook, so one call is for one place on the screen. Everything else of the resource is that of the new key: `loading`, `error`, `set()`, `refetch()`, and `more()` of a list of pages. A first request that failed shows its `error`, and not the old answer. `undefined` may be given (`on ? projects.of(filter) : undefined`). In Vue and Angular, a source follows a prop: use one `resource` with `keepPrevious: true`.

## Errors and retries

A failed request sets `error` and keeps the data. The next successful answer clears it. `refetch()` is the retry button. A retry with backoff is a function that wraps the fetcher:

```ts file=retrying.ts
export async function retrying<T>(attempt: () => Promise<T>, signal: AbortSignal, tries = 3): Promise<T> {
  for (let n = 1; ; n++) {
    try {
      return await attempt();
    } catch (error) {
      if (n >= tries || signal.aborted) throw error;
      await new Promise((resolve) => setTimeout(resolve, 2 ** n * 250));
    }
  }
}
```

```ts file=reliable.rune.ts
import { resource } from '@re-runes/react/reactivity';
import { fetchTodos } from './api';
import { retrying } from './retrying';

export const reliable = resource((context) => retrying(() => fetchTodos('all', context.signal), context.signal));
```

An abort that the resource does not cause, such as a timeout of your own, is an error like any other.

To show a message or write a log in one place, give a group an `onError`, and name the group in each resource:

```ts file=heard.rune.ts
import { $state } from '@re-runes/react';
import { resource, resourceGroup } from '@re-runes/react/reactivity';
import { fetchTodos } from './api';

export const failed = $state({ message: '' });

export const app = resourceGroup('app', {
  onError: (error, name) => {
    failed.message = `Could not load ${name}: ${error instanceof Error ? error.message : error}`;
  },
});

export const heard = resource((context) => fetchTodos('all', context.signal), { name: 'the todos', groups: [app] });
```

It is called with what the request threw and the `name` of the resource, for each request that failed, so a retry that fails again is heard again. `error` is set before. It is not called for a request that was replaced or given up, nor for a write, which your own code sends. On a server it is never called: use `load({ throw: true })` in the loader. What the handler throws is reported with `console.error`, and the resource goes on.

To sign the user out on a 401 there, empty what the sources read first, and only then `clear()` the group. A cleared resource that is still read asks again at once, so without that each refusal leads to the next:

```ts file=signed-out.rune.ts
import { $state } from '@re-runes/react';
import { resource, resourceGroup, type ResourceGroup } from '@re-runes/react/reactivity';
import { fetchTodos } from './api';

export const session = $state({ user: undefined as string | undefined });

export const account: ResourceGroup = resourceGroup('account', {
  onError: (error) => {
    if ((error as { status?: number }).status !== 401) return;
    session.user = undefined; // the resources of the group are idle now
    account.clear();
  },
});

export const todosOfUser = resource(
  () => session.user,
  (_user, { signal }) => fetchTodos('all', signal),
  { groups: [account] },
);
```

## Server rendering

A resource never fetches on the server, and while a component hydrates it shows what the server showed, so that the HTML matches. By default that is `initial` and `loading`: the browser fetches after the page is hydrated. The server is whatever has no `document`: in a web worker, or a Node unit test without a DOM (no jsdom or happy-dom), a resource never fetches either, and stays `loading`. Give the test a DOM, or call `load()`.

To have the data in the HTML, **fetch it on the server and send it to the browser**:

- `load()` fetches for the current source value, on the server too, keeps the answer, and gives the data. It gives `undefined` if the source is idle or the request failed, and never rejects. What is rendered after it shows the data, with `loading` false. A `clear()` while it runs, as at sign-out, ends it without an answer: it gives `undefined`, and `load({ throw: true })` rejects with an `AbortError`, so a caller from before a `clear()` never gets what was asked for after it. A change of source is not a `clear()`: where the source says who is signed in, call `clear()` too. If a later `load()`, `refetch()` or change of source replaced its request, it waits for the newest one and gives its data, so a `refetch()` on a timer that is faster than the request keeps `load()` waiting: call it where nothing else refetches (a loader, a Server Component).
- **A request that failed on the server** is not shown by `error` there, and `loading` stays `true`: the server renders what the browser shows while it hydrates, which is `initial` and loading, and the browser then makes its own request. To see the failure in the loader or the Server Component, call `await todos.load({ throw: true })`: it rejects with what the fetcher threw (an `HttpError` from `fetchClient`), so the code can log it, answer with an error page, or tell it from an idle source, for which it gives `undefined`. The error is not carried by `dehydrate()`.
- `dehydrate()` gives the answer as plain data, `{ key, data }`, which the page carries to the browser in the way the framework passes data. It gives the answer of a fetch, of `load()`, of `set()` or of `hydrate`, and nothing that is only `initial`: that is `undefined`, so a browser whose server never fetched makes its own first request.
- The browser gives it back as the `hydrate` option.

```tsx file=server-page.tsx
import { resource } from '@re-runes/react/reactivity';
import { fetchTodos } from './api';
import { TodoView } from './todo-view';

// A Server Component: the resource is made for this request.
export default async function Page() {
  const todos = resource(
    () => 'all' as const,
    (status, { signal }) => fetchTodos(status, signal),
  );
  await todos.load();
  return <TodoView hydrate={todos.dehydrate()} />;
}
```

```tsx file=todo-view.tsx
'use client';
import { useFactory } from '@re-runes/react';
import { resource, type ResourceDehydrated } from '@re-runes/react/reactivity';
import { fetchTodos, type Todo } from './api';

export function TodoView({ hydrate }: { hydrate?: ResourceDehydrated<Todo[]> }) {
  const todos = useFactory(() =>
    resource(
      () => 'all' as const,
      (status, { signal }) => fetchTodos(status, signal),
      { hydrate },
    ),
  );
  return (
    <ul>
      {todos.current?.map((todo) => (
        <li key={todo.id}>{todo.title}</li>
      ))}
    </ul>
  );
}
```

The server rendered the list, the browser shows the same list while it hydrates, and **makes no request** for it: data from `hydrate` counts as fresh for the first start, whatever `staleTime` is. After that the resource is like any other: a change of source, `refetch()` and `invalidate()` fetch. A `hydrate` for another source value than the one the resource starts with is ignored, and development warns, naming the resource.

- **Make the resource for the request.** A resource at module level on the server is shared by every request, so what one user loaded would be shown to another. `load()` of such a resource in a Server Component is refused, as any write to shared state while rendering is. **A module-level resource that a loader or a route handler loads is not caught: never do that.** A resource in a rune file stays a browser resource: it fetches in the browser, as above. Make the one that you `load()` in the Server Component, the loader or the route's handler, as above.
- **The data must be JSON.** `dehydrate()` gives what the fetcher returned. A `Date` becomes text if the data goes through JSON, and stays a `Date` as a Next.js prop.
- **How to carry it** depends on the framework: a prop, as above, in Next.js; the payload of `useAsyncData` in Nuxt; `TransferState` in Angular; or JSON in a script tag, with `<` written as `\u003c` so that the data cannot close the tag (or use the serializer of the framework).
- **Vue and Angular** have the same three members. Make the resource in `setup` or in a resolver for the request, call `load()`, put `dehydrate()` in the payload or the transfer state, and pass it back as `hydrate` in the browser.

## With an HTTP client

Most resources of an app ask the same server in the same way. `bindResource(client)` gives a `resource` for one client: the source gives the call, and there is no fetcher. Name the client once, in a file of the app:

```ts file=http.ts
import { bindResource, fetchClient } from '@re-runes/react/reactivity';

export const resource = bindResource(fetchClient({ baseURL: '/api' }));
```

A rune file imports that `resource`. (In React the compiler finds a bound resource by the import of `http.ts`, which must be a `.ts` or `.js` file of the app, not a `.tsx` file and not a package: see [Shared modules](shared-modules.md).)

```ts file=tasks.rune.ts
import { $state } from '@re-runes/react';
import { resource } from './http';

export interface Task {
  id: number;
  title: string;
  done: boolean;
}

export const shown = $state({ done: false, picked: undefined as number | undefined });

// GET /api/tasks?done=false, and again when `shown.done` changes.
export const tasks = resource<Task[]>(() => ({ url: '/tasks', query: { done: shown.done } }), { initial: [] });

// A URL alone is a call too. `undefined`, `null` and `false` still mean "do not fetch yet".
export const task = resource<Task>(() => shown.picked !== undefined && `/tasks/${shown.picked}`);
```

What it gives is a resource like any other: every option and every member on this page is there, and `for` takes a call (`tasks.set(list, { for: { url: '/tasks', query: { done: true } } })`). The call is the source value, so it is the key of its answer and must be plain data: a URL, or an object of strings, numbers, booleans, lists and plain objects.

### `fetchClient`

`fetchClient(options)` is the client for plain `fetch`. It does what every app writes around `fetch`, and no more.

| Option | What it does |
|---|---|
| `baseURL` | Goes before every URL that has no scheme: `/api`, or `https://api.example.com/v1`. |
| `headers` | Sent with every call. An object, or a function that is asked at each call (it may be `async`), for a token that changes. |
| `credentials` | The `credentials` of `fetch`: `'include'` sends cookies to another origin. |
| `fetch` | The `fetch` to use: one of a test, or the one of the request on a server. |

A call is a URL, or an object:

| Part of a call | What it is |
|---|---|
| `url` | Where it goes, after `baseURL`. |
| `query` | The query as an object. `undefined` and `null` are left out, and a list is repeated: `{ tag: ['a', 'b'] }` is `tag=a&tag=b`. |
| `method` | `GET`, or `POST` when there is a `body`. |
| `headers` | Over those of the client. |
| `body` | Sent as JSON. A string is sent as it is. For a read that is a `POST`, such as a search. |

The answer is parsed by its `content-type`: JSON, or text; an empty answer is `undefined`. An answer that is not ok (not 2xx) throws an `HttpError`, which is then the `error` of the resource, with its `status`, `statusText`, `url` and the parsed `body`:

```tsx file=task-list.tsx
import { HttpError } from '@re-runes/react/reactivity';
import { tasks } from './tasks.rune';

export function TaskList() {
  const error = tasks.error;
  if (error instanceof HttpError && error.status === 401) return <p>Sign in to see your tasks.</p>;
  if (error) return <p>Could not load the tasks.</p>;
  return (
    <ul>
      {tasks.current.map((task) => (
        <li key={task.id}>{task.title}</li>
      ))}
    </ul>
  );
}
```

- **It keeps nothing and tries once.** The cache is the resource's. For retries see [Errors and retries](#errors-and-retries); for a cache that several resources share and that hears its writes, see [getby](#getby) below.
- **It has no writes.** A write is a plain function with `fetch`, as in [Writing data](#writing-data), which then calls `invalidate()`, `set()` or a [group](#several-resources-at-once).
- **On a server, make the client for the request**, with the `fetch` and the headers of that request, as the resource is made for it. A client of a module has no cookie of the visitor, and with a function for `headers` that reads one it could have another visitor's.
- **In a class a bound resource is in a rune field**, as `resource` is: `tasks = $state.raw(resource<Task[]>(() => '/tasks'))`.

### Another client

A client is an object with `send(call, { signal })`, which gives the parsed answer. Any library fits in a few lines, and the call is whatever that library takes, as long as it is plain data:

```ts file=ky-http.ts
import { bindResource } from '@re-runes/react/reactivity';
import ky from 'ky';

type Call = string | { url: string; searchParams?: Record<string, string | number | boolean> };

export const resource = bindResource({
  send(call: Call, { signal }) {
    const { url, ...options } = typeof call === 'string' ? { url: call } : call;
    return ky(url, { ...options, prefixUrl: '/api', signal }).json();
  },
});
```

```ts file=axios-http.ts
import { bindResource } from '@re-runes/react/reactivity';
import axios from 'axios';

const http = axios.create({ baseURL: '/api' });

export const resource = bindResource({
  send: async (call: { url: string; params?: Record<string, string | number | boolean> }, { signal }) =>
    (await http.request({ ...call, signal })).data,
});
```

The type of an answer is the one you name, `resource<Task[]>(…)`. A call that carries its type needs no name: a typed client marks a call that is not sent yet with a `'~data'` property that exists only for the compiler, as the `request()` of [Hino](https://github.com/pavlovt/hino)'s client does, and the resource reads it there.

```ts file=typed-call.ts
import { resource } from './http';
import type { Task } from './tasks.rune';

/** What a typed client gives for a call that is not sent yet. */
interface Call<T> {
  url: string;
  method: string;
  '~data'?: T;
}
declare const listTasks: (query: { done: boolean }) => Call<Task[]>;

// A resource of `Task[]`, with no type written here.
export const open = resource(() => listTasks({ done: false }));
```

### getby

[getby](https://pavlovt.github.io/projects/getby/docs/re-runes/) is an HTTP client with a cache of its own, by the same author. Its `bind(api)` gives a `resource` that is built on `bindResource` and a `pages` that is built on `bindPages`, beside its own `query`, `action` and `stream`:

```ts file=getby-http.ts
import { createClient } from 'getby.js';
import { bind } from 'getby.js/re-runes/react';

export const api = createClient({ baseURL: '/api' });
export const { resource, action } = bind(api);
```

```ts file=notes.rune.ts
import { action, api, resource } from './getby-http';

export const notes = resource<string[]>(() => '/notes', { initial: [] });

// The POST drops `/notes` in getby, and `notes` hears it: no `refetch()` and no `invalidate()` here.
export const add = action(async (text: string) => {
  await api.post('/notes', { text });
});
```

With getby a resource hears a write, because getby knows which answers a write made old and tells the resources that show them. Its answers can also survive a reload and reach other tabs, and a failed call can be tried again. With `fetchClient` a write says itself what it made old.

### Hearing a change from outside: `follow`

`follow` is the option that getby uses for that, and it is there for any resource. It is a function that runs while something reads the resource. It is given the resource, and returns what ends it. Use it to listen to whatever says that the answer is old, or carries a new one: a WebSocket, an event stream, a `BroadcastChannel`.

```ts file=prices.rune.ts
import { resource } from '@re-runes/react/reactivity';

interface Price {
  id: string;
  amount: number;
}

export const prices = resource(({ signal }) => fetch('/api/prices', { signal }).then((r) => r.json() as Promise<Price[]>), {
  initial: [],
  follow(prices) {
    const feed = new EventSource('/api/prices/feed');
    // A message has one price: change that part, and leave the answer as old as it was.
    feed.addEventListener('price', (event) => {
      const next = JSON.parse(event.data) as Price;
      prices.update((list) => list.map((price) => (price.id === next.id ? next : price)));
    });
    // The feed was away, and may have missed something: ask again.
    feed.addEventListener('open', () => void prices.invalidate());
    return () => feed.close();
  },
});
```

- **It starts with the first reader and ends just after the last**, as the request does. It runs during a `load()` in the browser too, so that a reader that comes meanwhile joins the request, also when `follow` said at its start that the kept answer is old. In React's `StrictMode`, and when one component replaces another that shows the same resource, it runs once. In Vue and Angular a resource made at module level is followed for ever from its first read, and so is this.
- **It runs while [`when`](#only-on-its-page-when) gives `false` too.** What it marks old then is asked for when `when` holds again.
- **It never runs on a server.**
- **What it throws is written to the console**, and the resource goes on with what it has.
- A client of `bindResource` or `bindPages` may have a `follow(old, shown)` of its own: `old()` marks the answers of a resource old, and `shown()` gives the call that it shows now (for a list of pages, the call of the first). That is all a client with a cache needs to implement.
- **An answer that was dropped while nothing read it** is known to such a client, and `follow` only runs once the first component shows it. So that component's first render has the old answer with `loading: false`, and `true` right after. With `isOld(call, at)` beside `follow` the client says it in time: whether the answer of `call`, which was asked for (or written) at `at`, is old. `at` is a time as `Date.now()` gives it.

```ts file=client.ts
import type { ResourceClient } from '@re-runes/react/reactivity';

const dropped = new Map<string, number>();

/** Call it after a write to `url`. */
export const drop = (url: string) => void dropped.set(url, Date.now());

export const client: ResourceClient<string> = {
  send: (url, { signal }) => fetch(url, { signal }).then((response) => response.json()),
  isOld: (url, at) => (dropped.get(url) ?? 0) >= at,
};
```

`isOld` is asked while a component renders, so it only answers: it changes nothing and opens nothing. It is asked again when the source comes back to a call whose answer is kept, and never on a server or while hydrating. It does not replace `follow`: nobody is told of a drop by it, so an answer that is on the screen is asked for again only when `old()` is called. For a list of pages `call` is that of the first page.

## Lifetime and the frameworks

It is lazy. Nothing is fetched until something reads it: a component, a `$derived`, an `$effect`. When the last reader goes, the request that runs is aborted and the answers are kept. `loading` stays `true` if the last reader left while a request ran, until a reader starts it again.

A resource in a rune file is shared by every component that reads it. One made with [`useFactory`](use-factory.md) belongs to its component, and stops with it.

```tsx file=todo-details.tsx
import { $state, useFactory } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';
import { fetchTodo } from './api';

export function TodoDetails() {
  const view = $state({ id: 1 });
  const todo = useFactory(() => resource(() => view.id, (id, { signal }) => fetchTodo(id, signal)));
  return (
    <p>
      <button onClick={() => view.id++}>next</button> {todo.loading ? 'loading' : todo.current?.title}
    </p>
  );
}
```

Do not write `resource(...)` in a component's body, as for any state: it would be made again on every render. The [ESLint plugin](eslint.md) reports it.

- **React.** The source reads `$state` and anything else that runes follow. A module-level resource stops with its last reader.
- **Vue.** The source may read `$state`, refs and `reactive` objects: Vue's own `watch` tells the resource when the source may have a new value, while the resource runs. A resource made in `setup` stops with the component.
- **Angular.** The source may read signals and `$state`. A resource made in a component or a service stops with it. `@angular/core` has a `resource()` of its own, with another meaning: check that your editor imports it from `@re-runes/angular/reactivity`.
- **A resource in a class is started through the class, with two limits.** A component that reads a class instance also starts the resources that the instance holds in rune fields (`$state` or `$state.raw`), and those that they hold in turn, though it reads them only through it. A resource in a `#private` rune field starts when a component first reads it while rendering, through a getter, a method or a `$derived` field of the class. In an array or a plain object it is not found this way: it starts when a component reads it, as `products.current`. In a plain field of a class (`#products = resource(…)`) it never starts for a component in React, and development warns: write `#products = $state.raw(resource(…))`.
- **A resource made at module level in Vue or Angular is never stopped.** Nothing tells it that its last reader has gone, so it keeps following its source, and keeps its last request running, for as long as the page lives. So `invalidate()` and `clear()` send its request again though no page shows it. Give it [`when`](#only-on-its-page-when), or make the resource in `setup` or in a component if you need it to stop.

## When to use `resource`

Use it when:

- the data comes from a request that depends on state you already have: a filter, a page, an id, a search;
- you want it to show in several components without a provider or a client;
- loading, error, a cache for what was seen and a refetch after a write are all you need;
- you want the same code in React, Vue and Angular.

## Tests without a DOM

Code with no `document` is taken for a server's. There a `resource` shows what its first `load()` got and nothing that comes later: after a `set()`, an `update()` or another `load()`, `current` is `initial`, and no reader makes it fetch. In a test that runs in plain Node, say that it is a browser, in a setup file (`setupFiles` of Vitest) that runs before anything imports re-runes:

```ts file=test-setup.ts
import { testAsBrowser } from '@re-runes/core/testing';

testAsBrowser();
```

Each answer and each write then shows, a reader starts the resource, a group and `keyed` have their members, and `persisted` keeps its value (with no storage to write it to). What needs a real browser does not change: `MediaQuery` and the values of `window` show their fallback. `testAsBrowser(false)` takes it back, for a test of the server's side.

It throws when `NODE_ENV` is `production`: on a server it would show what one visitor loaded to the next. `@re-runes/core` is installed with the package of your framework. If your package manager does not let you import it (pnpm), add it to `devDependencies`. getby reads the same switch.

## When `resource` is not enough

[getby](https://pavlovt.github.io/projects/getby/docs/re-runes/) is an HTTP client with a cache. A resource can be [bound to it](#getby), and it then has what the first three points name. getby also has a `query` and an `action` of its own for rune files in React, Vue and Angular. Use it when you need:

- **Retries with backoff** as an option. With `resource` and `fetch` it is a function that you write, as above.
- **A persisted cache** that survives a reload, with drops that reach the other tabs.
- **A cache that resources and queries share**, with no key to write: the URL says what an answer is, and a write drops what it made old.
- **Writes with rollback**, and the `pending` and `error` of a write: its `query` has `change()`, and its `action` has the two.

[TanStack Query](tanstack-query.md) works beside runes too, and is the one for what neither has:

- **A window of pages**, and pages before the first (`maxPages` and `fetchPreviousPage` of `useInfiniteQuery`). A list that grows at its end is [`pages`](#a-list-that-grows-pages).
- **Suspense and transitions**, with `useSuspenseQuery`.
- **Offline support**, with writes that wait for the network.
- **Prefetching on the server with a cache for each request** for modules that are shared, with `dehydrate` and `HydrationBoundary`. A resource is made for the request instead.
- **Devtools** of its own.

The two work together in one app. Use `resource` for the lists that follow a filter, and TanStack Query where you need one of the above. To move a `resource` to TanStack Query, the source becomes the `queryKey`, the fetcher becomes the `queryFn`, `staleTime` and `keepPrevious` (as `placeholderData`) carry over, and `set` (or `update`) and `invalidate` become `setQueryData` and `invalidateQueries`. To move the other way, do the same backwards.

To see both in one place, [the online shop, twice](shop-comparison.md) is the same app built with each, with the same browser tests: [`examples/shop-resource`](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource) and [`examples/shop-tanstack`](https://github.com/pavlovt/re-runes/tree/main/examples/shop-tanstack). The first is also built for [Vue](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource-vue) and [Angular](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource-angular).

[re-runes and getby](https://pavlovt.github.io/projects/hino/docs/re-runes/), a guide of Hino, shows an app with React, Vue and Angular on one set of rune files that reads with getby's `query` and keeps who is signed in with `resource`.

## `resource` and TanStack Query compared

| | `resource` | TanStack Query |
|---|---|---|
| Setup | None | A client and a provider |
| Cache key | The value of the source, as JSON | An array that you write |
| Sharing | Share the resource: one in a rune file is shared by every component, and [`keyed`](#a-resource-for-each-key-keyed) has one for each key | By key, from anywhere |
| Loading states | `loading`, `error` and `previous` beside `current` | `isPending`, `isFetching`, `isError` and more, and Suspense |
| Mutations | A plain async function with `set`, `update` and `invalidate` | `useMutation` with its own state and rollback helpers |
| Invalidating several | A group that each resource names | By the start of the key |
| Server rendering | `load()`, `dehydrate()` and `hydrate`, for a resource made per request | A client for each request, `dehydrate` and `HydrationBoundary` |
| Polling | `refetchInterval` | `refetchInterval`, also as a function |
| One place for errors | `onError` of a group | `onError` of the `QueryCache` |
| Retries | By hand | An option, three retries with exponential backoff |
| Infinite and paged | [`pages`](#a-list-that-grows-pages), or the page in the source | `useInfiniteQuery`, also with a window of pages |
| Devtools | None of its own | A panel of its own |
| Frameworks | React, Vue and Angular, with the same code | One adapter for each (`@tanstack/react-query`, `@tanstack/vue-query`, `@tanstack/angular-query-experimental`); `@re-runes/react/query` for a query read like state in React |

The same todo list, with the filter in state. With `resource`, it is the sample above:

```ts file=compare-resource.rune.ts
import { $state } from '@re-runes/react';
import { resource } from '@re-runes/react/reactivity';
import { fetchTodos } from './api';

export const filter = $state({ status: 'all' as 'all' | 'open' });
export const todos = resource(
  () => filter.status,
  (status, { signal }) => fetchTodos(status, signal),
);
// In a component: `todos.current`, `todos.loading` and `todos.error`.
```

With TanStack Query's hook, in a component, under a `QueryClientProvider`:

```tsx file=compare-query.tsx
import { useQuery } from '@tanstack/react-query';
import { $state } from '@re-runes/react';
import { fetchTodos } from './api';

export function TodoListQuery() {
  const view = $state({ status: 'all' as 'all' | 'open' });
  const todos = useQuery({
    queryKey: ['todos', view.status],
    queryFn: ({ signal }) => fetchTodos(view.status, signal),
  });
  return (
    <section>
      <button onClick={() => (view.status = view.status === 'all' ? 'open' : 'all')}>showing {view.status}</button>
      {todos.isPending ? <p>loading</p> : null}
      {todos.error ? <p>{todos.error.message}</p> : null}
      <ul>
        {todos.data?.map((todo) => (
          <li key={todo.id}>{todo.title}</li>
        ))}
      </ul>
    </section>
  );
}
```

The `resource` list is state in a rune file that every component can read. The query is a hook in one component, and is shared through the client. Pick the first when the data follows state that your app holds, and the second when you need what is in the list above.
