# TanStack Query

TanStack Query and re-runes do different jobs. TanStack Query keeps data that lives on a server: it fetches, caches, refetches and shares it. Runes keep the state that lives in the browser: what the user typed, which filter is on, what is open. Use them together.

## Which one

For the common case, a fetch that follows state, with a cache, [`resource`](resource.md) is enough and needs no setup: no client, no provider, no key, and the same in React, Vue and Angular. For retries with backoff, a persisted cache, writes with rollback or a cache that several queries share, [torioki](https://pavlovt.github.io/projects/torioki/docs/re-runes/) has `query` and `action` for rune files. Use TanStack Query when you need what neither has, such as infinite and paged queries, Suspense or devtools, or when the app already uses it. [The list](resource.md#when-resource-is-not-enough) is on the `resource` page, and they work in the same app. [The online shop, twice](shop-comparison.md) builds one app with each, so that the code can be read side by side.

There are two ways to use TanStack Query with runes. TanStack Query's own hooks work beside runes as in any React app, and are where to start. `@re-runes/react/query` adds queries that are read like state, with no hook, for a query that is shared or lives in a rune file.

The examples here are taken from the Vite example app, where they are tested in the browser with React Compiler on.

## TanStack Query's hooks

`useQuery` and `useMutation` need nothing from re-runes. Runes hold what the user does, and the hooks get it as plain values: a key built from `$state` changes when the state does, and TanStack Query fetches for the new key. What the hooks return is read in render like any other value, also in a `$derived`.

The example below is a small todo app: a list with a filter that the server applies and a search that the browser applies, a form that adds a todo, and a panel that renames the one picked.

### Setup

```powershell
npm install @tanstack/react-query
```

The examples use this `api.ts`, a stand-in for your server. `queryOptions` is TanStack Query's own: it keeps a key and its fetch together, so they are written once. `setQueryClient` is only for [`@re-runes/react/query`](#re-runesreactquery); the hooks do not need it.

```ts file=api.ts
import { QueryClient, queryOptions } from '@tanstack/react-query';
import { setQueryClient } from '@re-runes/react/query';

export type Todo = { id: number; title: string; done: boolean };

const get = async <T>(url: string): Promise<T> => (await fetch(url)).json();
const send = async <T>(url: string, body: unknown): Promise<T> =>
  (await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })).json();

export const fetchTodos = (status: 'all' | 'open') => get<Todo[]>(`/api/todos?status=${status}`);
export const fetchTodo = (id: number) => get<Todo>(`/api/todos/${id}`);
export const addTodo = (todo: { title: string }) => send<Todo>('/api/todos', todo);
export const renameTodo = (id: number, title: string) => send<Todo>(`/api/todos/${id}`, { title });

export const todosQuery = (status: 'all' | 'open') =>
  queryOptions({ queryKey: ['todos', status], queryFn: () => fetchTodos(status) });
export const todoQuery = (id: number) => queryOptions({ queryKey: ['todo', id], queryFn: () => fetchTodo(id) });

export const queryClient = new QueryClient();
setQueryClient(queryClient);
```

Give the client to a `QueryClientProvider` at the root, as TanStack Query's own guide says.

```tsx file=main.tsx
import { QueryClientProvider } from '@tanstack/react-query';
import { createRoot } from 'react-dom/client';
import { queryClient } from './api';
import { TodoApp } from './todo-app';

createRoot(document.getElementById('root')!).render(
  <QueryClientProvider client={queryClient}>
    <TodoApp />
  </QueryClientProvider>,
);
```

### A list that follows state

The filter, the search and the todo that is picked are the component's own `$state`. The filter goes into the key, so switching it fetches the other list, and switching back shows the cached one at once. The search does not go to the server: a `$derived` filters what the query returned.

```tsx file=todo-app.tsx
import { useQuery } from '@tanstack/react-query';
import { $derived, $state } from '@re-runes/react';
import { todosQuery } from './api';
import { NewTodo } from './new-todo';
import { TodoDetails } from './todo-details';

export function TodoApp() {
  const view = $state({ status: 'all' as 'all' | 'open', search: '', selected: undefined as number | undefined });
  const todos = useQuery(todosQuery(view.status));
  const shown = $derived(
    todos.data?.filter((todo) => todo.title.toLowerCase().includes(view.search.toLowerCase())) ?? [],
  );

  return (
    <section>
      <button onClick={() => (view.status = view.status === 'all' ? 'open' : 'all')}>showing {view.status}</button>
      <input aria-label="Search" value={view.search} onChange={(event) => (view.search = event.target.value)} />
      {todos.isPending && <p>loading</p>}
      {todos.error && <p>{todos.error.message}</p>}
      <ul>
        {shown.map((todo) => (
          <li key={todo.id}>
            <button onClick={() => (view.selected = todo.id)}>{todo.title}</button>
          </li>
        ))}
      </ul>
      <NewTodo />
      <TodoDetails id={view.selected} />
    </section>
  );
}
```

During render `view` is a [read-only snapshot](what-are-runes.md#the-one-thing-that-differs-most), so `view.status` is a plain string. `todosQuery` builds the key and the fetch from that same string, so the two always agree.

`shown` follows `todos.data` and `view.search`: it is computed again when a refetch brings new data or the user types, and not otherwise.

### A mutation that sends state

The form's draft is `$state`. `useMutation` keeps what `mutate` is given, as `add.variables`, in its cache and in the devtools, so give it `$state.snapshot(draft)`: a plain copy that later changes to the draft do not touch. Here `onSuccess` clears the draft, and `add.variables` still holds the title that was sent.

```tsx file=new-todo.tsx
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { $state } from '@re-runes/react';
import { addTodo } from './api';

export function NewTodo() {
  const draft = $state({ title: '' });
  const queryClient = useQueryClient();
  const add = useMutation({
    mutationFn: addTodo,
    onSuccess: () => {
      draft.title = '';
      return queryClient.invalidateQueries({ queryKey: ['todos'] });
    },
  });

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        add.mutate($state.snapshot(draft));
      }}
    >
      <input aria-label="New todo" value={draft.title} onChange={(event) => (draft.title = event.target.value)} />
      <button disabled={add.isPending}>Add</button>
      {add.error && <p>{add.error.message}</p>}
      {add.variables && <p>last added: {add.variables.title}</p>}
    </form>
  );
}
```

`onSuccess` returns the promise of `invalidateQueries`, so the mutation stays pending until the lists are fetched again, and the button is not enabled while the old list still shows. `['todos']` matches both lists, the one for `all` and the one for `open`.

### A query that waits, and an editor

`TodoDetails` fetches the todo that is picked. Until one is, `enabled` is `false` and the query waits; when `view.selected` changes, the prop changes and so does the key.

```tsx file=todo-details.tsx
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { $state } from '@re-runes/react';
import { renameTodo, todoQuery, type Todo } from './api';

export function TodoDetails({ id }: { id: number | undefined }) {
  const todo = useQuery({ ...todoQuery(id!), enabled: id !== undefined });

  if (id === undefined) return <p>Pick a todo</p>;
  if (!todo.data) return <p>loading</p>;
  return <Rename key={todo.data.id} todo={todo.data} />;
}

function Rename({ todo }: { todo: Todo }) {
  const draft = $state({ title: todo.title });
  const queryClient = useQueryClient();
  const rename = useMutation({
    mutationFn: (title: string) => renameTodo(todo.id, title),
    onSuccess: (saved) => {
      queryClient.setQueryData(todoQuery(saved.id).queryKey, saved);
      return queryClient.invalidateQueries({ queryKey: ['todos'] });
    },
  });

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        rename.mutate(draft.title);
      }}
    >
      <input aria-label="Title" value={draft.title} onChange={(event) => (draft.title = event.target.value)} />
      <button disabled={rename.isPending || draft.title === todo.title}>Save</button>
    </form>
  );
}
```

`$state(value)` takes its value once, so the editor is a component of its own, rendered when the data is there. Its draft starts from the data, and the `key` starts it over when another todo is picked. A refetch of the same todo leaves what the user typed alone.

The draft is compared with `todo.title` in render to enable the button. After a save, `setQueryData` puts what the server returned in the cache, `todo.title` becomes the new title, and the button is disabled again. `mutate` gets `draft.title`, a string, so it needs no snapshot.

### What to keep in mind

- **Build the key and the fetch from the values read in render.** Read state in render and pass the values on, as `todosQuery(view.status)` does. A `queryFn` that reads `view.status` itself reads live state when it runs, which can be later than the render: a retry or a refetch of the old key would fetch for the new state and store it under the old key.
- **Derive from `data`; do not copy it into `$state`.** A copy is a second source that does not follow refetches. Copy it only to edit it, as `Rename` does.
- **Send mutations plain values.** TanStack Query keeps the variables of a mutation. Give `mutate` `$state.snapshot` of state, or values read from it, never the live state.
- **Do not mutate `data`.** It belongs to TanStack Query's cache, and changing it in place changes what every other component sees, without a render. Update the cache with `setQueryData` or invalidate it.
- **Keep a result of a hook out of `$state`.** If you must keep one, use `$state.raw`. Deep state copies it.

### Hooks or `createQuery`

The hooks are enough when a query belongs to a component, as every query in the example above does. Use [`createQuery`](#re-runesreactquery) when a query:

- is shared by components that do not share a parent, without passing it down,
- follows state that lives outside the component, such as a [rune file](shared-modules.md),
- or is read in a `$derived` or `$effect` of a rune file, outside any component.

The two mix: both use the same `QueryClient`, so a `createQuery` and a `useQuery` with the same key share their data.

## `@re-runes/react/query`

`@re-runes/react/query` joins TanStack Query and runes. A query or a mutation takes its options as a function: when state that the function reads changes, the query follows it, with a new key, `enabled` or anything else. Its result is read like any other state, in a component, a `$derived` or an `$effect`, with no hook. Everything else is TanStack Query's own: the cache, the options, the devtools.

It uses the client given to `setQueryClient`, as in the [`api.ts`](#setup) above. It does not need a `QueryClientProvider`. A query or mutation can name another client with a `client` option.

### A shared query

In a [rune file](shared-modules.md), a query is shared by every component that reads it. Its options read `filter.status`, so changing the filter fetches for the new key.

```ts file=todos.rune.ts
import { $state } from '@re-runes/react';
import { createQuery } from '@re-runes/react/query';
import { todosQuery } from './api';

export const filter = $state({ status: 'all' as 'all' | 'open' });

export const todos = createQuery(() => todosQuery(filter.status));
```

The result has the fields of TanStack Query's result: `data`, `isPending`, `error`, `refetch` and the rest. A `$derived` follows them like any other state.

```tsx file=todo-list.tsx
import { $derived } from '@re-runes/react';
import { filter, todos } from './todos.rune';

export function TodoList() {
  const open = $derived(todos.data?.filter((todo) => !todo.done).length ?? 0);

  return (
    <section>
      <button onClick={() => (filter.status = filter.status === 'all' ? 'open' : 'all')}>showing {filter.status}</button>
      {todos.isPending ? <p>loading</p> : <p>{open} open</p>}
      <ul>
        {todos.data?.map((todo) => (
          <li key={todo.id}>{todo.title}</li>
        ))}
      </ul>
    </section>
  );
}
```

A query made at module level lives as long as the module: it keeps its data fresh, also while no component shows it.

### A query of one component

Create it with [`useFactory`](shared-modules.md#usefactory). Its options can read the component's own `$state`, and it stops when the component unmounts. `enabled` waits for state the same way a key follows it.

```tsx file=todo-picker.tsx
import { $state, useFactory } from '@re-runes/react';
import { createQuery } from '@re-runes/react/query';
import { fetchTodos } from './api';

export function TodoPicker() {
  const view = $state({ status: undefined as 'all' | 'open' | undefined });
  const todos = useFactory(() =>
    createQuery(() => {
      const status = view.status; // read here, so the key and the fetch use the same value
      return {
        queryKey: ['todos', status],
        queryFn: () => fetchTodos(status!),
        enabled: status !== undefined,
      };
    }),
  );

  return (
    <section>
      <button onClick={() => (view.status = 'open')}>show open</button>
      <p>{todos.data?.length ?? 'pick one'}</p>
    </section>
  );
}
```

The same goes for a factory in a rune file that creates a query along with its own state: call it with `useFactory`, or at module level to share it. The [ESLint plugin](eslint.md) reports `createQuery` called straight in a component body, which would make a new query on every render. In development a query or mutation made while a component renders, outside `useFactory`, also logs a warning, because none of them would ever stop.

### Mutations

`createMutation` takes its options as a function too. `invalidates` lists the keys of the queries to fetch again when it succeeds; the mutation is pending until they are fetched. `mutate` sends a plain copy of what it is given, so the form's `$state` can be passed as it is.

```tsx file=add-todo.tsx
import { $state, useFactory } from '@re-runes/react';
import { createMutation } from '@re-runes/react/query';
import { addTodo } from './api';

export function AddTodo() {
  const draft = $state({ title: '' });
  const add = useFactory(() =>
    createMutation(() => ({
      mutationFn: addTodo,
      invalidates: [['todos']],
      onSuccess: () => {
        draft.title = '';
      },
    })),
  );

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        add.mutate(draft);
      }}
    >
      <input value={draft.title} onChange={(event) => (draft.title = event.target.value)} />
      <button disabled={add.isPending}>Add</button>
      {add.error && <p>{add.error.message}</p>}
    </form>
  );
}
```

`invalidates` can also be a function of the result and the variables, such as `(todo) => [['todos'], ['todo', todo.id]]`. A failed `mutate` shows in `error`; `mutateAsync` gives a promise that rejects instead.

### Editing server data

As with the hooks, render the editor when the data is there, start its state from it, and give it a `key` so that other data starts it over.

```tsx file=rename.tsx
import { $state, useFactory } from '@re-runes/react';
import { createMutation, createQuery } from '@re-runes/react/query';
import { renameTodo, todosQuery, type Todo } from './api';

function Rename({ todo }: { todo: Todo }) {
  const draft = $state({ title: todo.title });
  const rename = useFactory(() =>
    createMutation(() => ({
      mutationFn: () => renameTodo(todo.id, draft.title),
      invalidates: [['todos']],
    })),
  );

  return (
    <p>
      <input value={draft.title} onChange={(event) => (draft.title = event.target.value)} />
      <button onClick={() => rename.mutate()}>Rename</button>
    </p>
  );
}

export function First() {
  const todos = useFactory(() => createQuery(() => todosQuery('all')));
  const first = todos.data?.[0];
  return first ? <Rename key={first.id} todo={first} /> : null;
}
```

Do not mutate `data` itself, here either.

### Server rendering

On the server a query fetches nothing and keeps nothing: it shows what its client already holds when it is created, and the browser takes over from there. The browser has to show the same thing when it hydrates.

In a Client Component of Next.js, give each query the request's client, the one the `QueryClientProvider` has, and prefetch on the server as TanStack Query's guide on server rendering says. A query created with `useFactory` then shows the prefetched data on the server and in the browser alike.

```tsx file=server-todos.tsx
'use client';
import { useQueryClient } from '@tanstack/react-query';
import { useFactory } from '@re-runes/react';
import { createQuery } from '@re-runes/react/query';
import { todosQuery } from './api';

export function ServerTodos() {
  const client = useQueryClient();
  const todos = useFactory(() => createQuery(() => ({ ...todosQuery('all'), client })));
  return <p>{todos.data?.length ?? 'loading'} todos</p>;
}
```

A query at module level is shared by every request on the server, as all [module state](server-components.md#module-state-is-shared-by-every-request) is. It renders its loading state there, so do not hydrate its data into the browser's client, or the first render in the browser differs. Module-level queries suit apps that render in the browser, such as the Vite example.

The client has the same limit. The one that `setQueryClient` sets is shared by every request, so what one request puts in it can show in the page of another. On the server, make a client for each request and give it as `client` in the options, as above. In development, a server render that reads the shared client logs a warning that says so. `setQueryClient` is for apps that render in the browser.

### Staying close to TanStack Query

The wrapper is thin on purpose, so that TanStack Query can change without breaking it:

- Options go to TanStack Query as they are, apart from `client`, `invalidates`, and a key that holds `$state`, which gets a plain copy. Options that TanStack Query adds work at once, with its own types.
- The result's fields are taken from the result itself, not from a list, so new fields are there too. The whole result is `result`, and what it is built on is `observer`: a `QueryObserver` or `MutationObserver`, for anything the wrapper does not cover.
- It uses only what TanStack Query's own adapters for other frameworks use: the observers, and `invalidateQueries`. It is tested against 5.8.2 and the newest. Down to 5.4.3, the oldest that the peer range allows, the tests pass; before 5.8.2 the type of a `queryOptions()` result does not fit `createQuery`, which is TanStack Query's own typing, so pass the options as an object there.

### What to avoid

- Copying `data` into `$state` to keep it there. There are then two copies, and the one in state does not follow refetches. Derive from `data` instead, or copy it only to edit it.
- Keeping a TanStack Query result of your own in `$state` rather than `$state.raw`. Deep state copies it.
- Mutating `data`.
