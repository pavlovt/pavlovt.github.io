# Coming from Redux Toolkit

A Redux Toolkit reducer already changes its state in place, because Immer lets it: `state.items.push(action.payload)`. That is the code re-runes keeps. What goes away is what surrounds it: the store, the `<Provider>`, action creators, `dispatch`, `useSelector` and `createSelector`.

It is not a swap of one for the other. Redux also gives you a log of every action, middleware and RTK Query, and re-runes has no counterpart for some of that. See [What you give up](#what-you-give-up). The way to port is a slice at a time, with Redux and re-runes side by side, starting with the slices that are only client state.

| Redux Toolkit | re-runes |
|---|---|
| `configureStore`, `<Provider>` | nothing |
| a slice's `initialState` | `$state({ … })` in a [`.rune.ts` file](shared-modules.md) |
| a reducer | a function that changes the state: the same body |
| an action creator and `dispatch(…)` | calling that function |
| `useSelector(selector)` | reading the state in the component |
| `createSelector` | a getter, or [`$derived`](derived.md) |
| `createAsyncThunk` | an `async` function that sets `status` and `error` |
| `extraReducers` (a slice reacting to another one) | the function of one slice calls the function of the other |
| `createListenerMiddleware` | `$effect` inside `$effect.root` |
| `createEntityAdapter` | `$state` with an object by id, or a [`ReactiveMap`](reactivity.md) |
| `store.getState()`, `store.subscribe()` | the state object, `$effect` |
| `redux-persist` | [`persisted`](reactivity.md#kept-in-the-browser-persisted) |
| Redux DevTools | [`devtools`](inspect.md#redux-devtools) |
| a store made for each request (Next.js) | [`createContextStore`](server-components.md#for-client-components-createcontextstore) |
| RTK Query | no counterpart in re-runes: see [torioki](https://pavlovt.github.io/projects/torioki/docs/re-runes/) or [TanStack Query](tanstack-query.md) |

## A slice

```ts file=todos-slice.ts
import { createAsyncThunk, createSlice, type PayloadAction } from '@reduxjs/toolkit';

export type Todo = { id: number; title: string; done: boolean };

export const loadTodos = createAsyncThunk('todos/load', async () => {
  const response = await fetch('/api/todos');
  return (await response.json()) as Todo[];
});

const todos = createSlice({
  name: 'todos',
  initialState: {
    items: [] as Todo[],
    status: 'idle' as 'idle' | 'loading' | 'failed',
    error: null as string | null,
  },
  reducers: {
    added(state, action: PayloadAction<Todo>) {
      state.items.push(action.payload);
    },
    toggled(state, action: PayloadAction<number>) {
      const todo = state.items.find((t) => t.id === action.payload);
      if (todo) todo.done = !todo.done;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(loadTodos.pending, (state) => {
        state.status = 'loading';
      })
      .addCase(loadTodos.fulfilled, (state, action) => {
        state.items = action.payload;
        state.status = 'idle';
      })
      .addCase(loadTodos.rejected, (state, action) => {
        state.status = 'failed';
        state.error = action.error.message ?? 'Failed';
      });
  },
});

export const { added, toggled } = todos.actions;
export const todosReducer = todos.reducer;
```

```tsx file=open-todos-redux.tsx
import { useDispatch, useSelector } from 'react-redux';
import { toggled, type Todo } from './todos-slice';

export function OpenTodos() {
  const open = useSelector(
    (state: { todos: { items: Todo[] } }) => state.todos.items.filter((t) => !t.done).length,
  );
  const dispatch = useDispatch();
  return <button onClick={() => dispatch(toggled(1))}>{open} open</button>;
}
```

The same slice as a module. The bodies of `added` and `toggled` are the reducers, with `state` and `action.payload` replaced by the state object and the arguments. The thunk is one function: its three cases are the lines before the `await`, after it, and in `catch`.

```ts file=todos.rune.ts
import { $derived, $state } from '@re-runes/react';

export type Todo = { id: number; title: string; done: boolean };

export const todos = $state({
  items: [] as Todo[],
  status: 'idle' as 'idle' | 'loading' | 'failed',
  error: null as string | null,
});

const open = $derived(todos.items.filter((todo) => !todo.done).length);

// What a selector was.
export const counts = {
  get open() {
    return open;
  },
};

export function added(todo: Todo) {
  todos.items.push(todo);
}

export function toggled(id: number) {
  const todo = todos.items.find((t) => t.id === id);
  if (todo) todo.done = !todo.done;
}

export async function loadTodos() {
  todos.status = 'loading';
  try {
    const response = await fetch('/api/todos');
    todos.items = (await response.json()) as Todo[];
    todos.status = 'idle';
  } catch (error) {
    todos.status = 'failed';
    todos.error = error instanceof Error ? error.message : 'Failed';
  }
}
```

```tsx file=open-todos.tsx
import { counts, toggled } from './todos.rune';

export function OpenTodos() {
  return <button onClick={() => toggled(1)}>{counts.open} open</button>;
}
```

A component that reads `todos.items` or `counts.open` updates when they change. There is nothing to subscribe to.

A reducer that returns a new state in place of changing the old one, `return { ...state, status: 'idle' }`, becomes assignments. To go back to the starting state, assign the fields again: `todos.items = []`, or `Object.assign(todos, initial())` with a function that makes a fresh `initial`.

## One slice at a time

You do not have to move everything, and you do not have to change the places that dispatch. Keep the action creators, as `createAction`, and let a middleware apply them to the rune state. The slice is no longer in the `reducer` map:

```ts file=todos-actions.ts
import { createAction } from '@reduxjs/toolkit';
import type { Todo } from './todos.rune';

export const added = createAction<Todo>('todos/added');
export const toggled = createAction<number>('todos/toggled');
```

```ts file=rune-middleware.ts
import type { Middleware } from '@reduxjs/toolkit';
import { added, toggled } from './todos-actions';
import { added as addTodo, toggled as toggleTodo } from './todos.rune';

export const runeMiddleware: Middleware = () => (next) => (action) => {
  if (added.match(action)) addTodo(action.payload);
  else if (toggled.match(action)) toggleTodo(action.payload);
  return next(action);
};
```

```ts file=store.ts
import { configureStore } from '@reduxjs/toolkit';
import { runeMiddleware } from './rune-middleware';

export const store = configureStore({
  reducer: { user: (state = { name: '' }) => state },
  middleware: (getDefault) => getDefault().concat(runeMiddleware),
});
```

In a port of Actual Budget this was how three of its nine slices moved (notifications, the context menu and modals). The 187 files that import those slices did not change, and neither did the tests that compare dispatched actions. A version with thunks in place of plain actions failed five tests that do: a function is never equal to the action it dispatches.

- **A slice that listened to another one.** If a migrated slice's `extraReducers` reacted to `resetApp` or `signOut.fulfilled`, the middleware does it now: one more branch that calls the rune state's reset.
- **The type of `RootState` loses the slice.** The `useSelector` calls that read it fail the type check, which is a list of what is left to change. Replace them with reads of the state.
- **Order.** Start with slices of client state that nothing else reacts to: modals, notifications, a sidebar, a form draft. Leave the ones with thunks and `extraReducers`, such as data from a server and the session, for last.
- **Timing changes.** A component that read a slice through `useSelector` re-rendered when that selector's result changed. After the move it re-renders for the rune state it reads. In the Actual port, an end-to-end test that clicked before an input had committed passed on the Redux build by luck and failed on the new one. The test was the problem, but you will see it as a regression.

## What a thunk did for you

`createAsyncThunk` handled some things that an `async` function does not:

- **Two requests at once.** The thunk has a `condition` option and a `requestId`, so that an old answer does not overwrite a new one. Keep a counter or an `AbortController` yourself.
- **Cancel.** In an `$effect` or `$derived.by`, [`getAbortSignal()`](effect.md) gives a signal that aborts when it runs again.
- **Errors as data.** `action.error` was a serialized error. A `catch` sees the real one.

If the data comes from a server and you cache it, look at [torioki](https://pavlovt.github.io/projects/torioki/docs/re-runes/) or [TanStack Query](tanstack-query.md) before you write the state by hand: `status`, `error`, refetching and sharing between components are what it does.

## Reacting to changes

A listener middleware reacts to an action. An effect reacts to state, and starts once at the beginning:

```ts file=notify-failure.rune.ts
import { $effect } from '@re-runes/react';
import { todos } from './todos.rune';

export const stop = $effect.root(() => {
  $effect(() => {
    if (todos.status === 'failed') console.error(todos.error);
  });
});
```

Under `$effect.root`, an effect runs after each write. A function that makes many writes wraps them in [`batch`](effect.md) to run it once.

## Reading in a component

State read in a component is a read-only snapshot. Everything Immer taught you applies in reverse: you never need `current()` or `original()`, and `$state.snapshot(state)` gives a plain copy when something such as `structuredClone` should not see proxies. `todo.done = true` on a value read while rendering throws, so call a function with the id, as a dispatch did:

```tsx file=todo-row.tsx
import { toggled, todos } from './todos.rune';

export function TodoRows() {
  return (
    <ul>
      {todos.items.map((todo) => (
        <li key={todo.id}>
          <input type="checkbox" checked={todo.done} onChange={() => toggled(todo.id)} />
          {todo.title}
        </li>
      ))}
    </ul>
  );
}
```

[Coming from Zustand](coming-from-zustand.md#what-behaves-differently) lists the other places where a value from render is not the state: an effect that depends on a snapshot and writes to it, and an object changed after it was put into state. They are the same here.

## Server rendering and tests

A Redux store made for each request becomes a [`createContextStore`](server-components.md#for-client-components-createcontextstore): the provider's props are the preloaded state. A module is shared by every request, so state about a user does not belong in one.

A test that made a store for each test puts the fields back in `afterEach` instead. See [Tests](coming-from-zustand.md#tests).

## What you give up

- **The log of actions.** [`devtools`](inspect.md#redux-devtools) lists each change with a snapshot, and jumps, rollbacks and resets work. An entry is named by the keys that changed, not by an action, and you cannot replay or dispatch one.
- **One serializable store.** State can hold a class instance, a `Map` or a function. You lose the guarantee that the whole thing can be saved and sent, and the middleware that checks it.
- **Middleware.** What a middleware did to every action, such as logging, analytics or an undo stack, has no hook here. Write it into the functions, or use an effect that reads what it needs. An undo history is a few lines with `$state.snapshot`: see [Recipes](recipes.md#undo-and-redo).
- **RTK Query.** It lives in the store. If you use it, the store stays, and you move only the slices that are client state.

If the action log is how your team debugs, or a lot of your code is middleware, Redux Toolkit is the right tool for that part of the app, and the two can stay side by side.
