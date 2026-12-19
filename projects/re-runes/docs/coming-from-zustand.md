# Coming from Zustand

Zustand and re-runes both keep state in a module, with no provider. The difference is in how you change and read it. Zustand asks for a new object from `set` and a selector in each component. Here you assign or mutate, and read the value where you use it.

A port is mostly deleting code. It can go one store at a time, because Zustand and re-runes run side by side.

| Zustand | re-runes |
|---|---|
| `create((set, get) => ({ … }))` | `$state({ … })` in a [`.rune.ts` file](shared-modules.md) |
| `set({ count: 1 })` | `store.count = 1` |
| `set((s) => ({ items: [...s.items, x] }))` | `store.items.push(x)` |
| `set({ a, b })` | `Object.assign(store, { a, b })`, or two assignments |
| `set(next, true)` (replace the state) | assign each field: there is no replace |
| `get()`, `useStore.getState()` | `store` |
| `useStore((s) => s.items)`, `useStore()` | `store.items`: nothing, reading is enough |
| `useShallow` | nothing |
| `useStore.subscribe(fn)` | `$effect` inside `$effect.root` |
| a value computed in a selector | a getter, or [`$derived`](derived.md) |
| `persist` | [`persisted`](reactivity.md#kept-in-the-browser-persisted) |
| `devtools` | [`devtools`](inspect.md#redux-devtools) |
| `immer` | nothing: state is mutable |
| `createStore` and a context, for Next.js | [`createContextStore`](server-components.md#for-client-components-createcontextstore) |

## The store

```ts file=zustand-cart.ts
import { create } from 'zustand';

type Cart = {
  items: string[];
  add: (item: string) => void;
  clear: () => void;
};

export const useCart = create<Cart>()((set, get) => ({
  items: [],
  add: (item) => set({ items: [...get().items, item] }),
  clear: () => set({ items: [] }),
}));
```

```tsx file=zustand-cart-button.tsx
import { useCart } from './zustand-cart';

export function CartButton() {
  const count = useCart((state) => state.items.length);
  const add = useCart((state) => state.add);
  return <button onClick={() => add('apple')}>{count} in cart</button>;
}
```

With re-runes, the data is an object and the actions are functions next to it:

```ts file=cart.rune.ts
import { $state } from '@re-runes/react';

export const cart = $state({ items: [] as string[] });

export function addItem(item: string) {
  cart.items.push(item);
}

export function clearCart() {
  cart.items = [];
}
```

```tsx file=cart-button.tsx
import { addItem, cart } from './cart.rune';

export function CartButton() {
  return <button onClick={() => addItem('apple')}>{cart.items.length} in cart</button>;
}
```

There is no hook, so the same code works in a component, in an event handler, in a timer and in a test.

If you want to keep `cart.add(…)` at the call sites, put the actions on the object. Write the return type of each, because TypeScript cannot work out the type of an object that refers to itself:

```ts file=cart-methods.rune.ts
import { $state } from '@re-runes/react';

export const cart = $state({
  items: [] as string[],
  add(item: string): void {
    cart.items.push(item);
  },
});
```

Use the name inside the method (`cart.items`) and not `this`, so that `onClick={cart.add}` keeps working too.

## Changing consumers

Most of it is mechanical, and a regular expression or a small codemod does the bulk:

- `useStore((s) => s.x)` becomes `store.x`.
- `useStore.getState()` becomes `store`.
- `const { items, add } = useStore()` becomes reads of `store.items` and a call of the imported action.
- A selector that computed something, `useStore((s) => s.items.filter(isOpen))`, becomes the same expression on `store.items` in the component.

Keep the state in objects. A top-level `let count = $state(0)` cannot be exported and reassigned (see [what you can export](shared-modules.md#what-you-can-export)), but `store.count++` on a field can.

## Subscribing outside React

`useStore.subscribe` told you about each change. An `$effect` runs once at the start and then after each change to what it read, and it has no `prevState`:

```ts file=log-cart.rune.ts
import { $effect } from '@re-runes/react';
import { cart } from './cart.rune';

export const stop = $effect.root(() => {
  $effect(() => {
    console.log(`${cart.items.length} items`);
  });
});
```

Under `$effect.root`, an effect runs after each write. A function that writes many times in a row wraps the writes in [`batch`](effect.md) to run it once.

## `persist`

`persisted(key, initial, options?)` keeps a value in `localStorage`, reads it back, and updates when another tab writes it. The value is at `.current`.

| `persist` | `persisted` |
|---|---|
| `name` | the `key` |
| `createJSONStorage(() => sessionStorage)` | `storage: 'session'` |
| `version`, `migrate(state, version)` | `version`, `migrate(value, storedVersion)` |
| `partialize` | persist the part you want in its own `persisted` value |
| `serialize`, `deserialize` (custom storage engine) | `serialize`, `deserialize` |
| `skipHydration`, `onRehydrateStorage`, `hasHydrated` | none: the first paint shows `initial`, and the stored value follows after hydration |

What Zustand wrote in a user's browser is not lost. It is `{ state, version }`, and `persisted` reads data that is not in its own shape as version `0`. So give it a `version` and unwrap the old shape in `migrate`:

```ts file=settings.rune.ts
import { persisted } from '@re-runes/react/reactivity';

type Settings = { theme: 'light' | 'dark'; fontSize: number };

export const settings = persisted<Settings>(
  'settings',
  { theme: 'light', fontSize: 14 },
  {
    version: 3,
    // Version 0 is what Zustand wrote: { state, version }. Its own `version`
    // is at `stored.version`, if your old `migrate` needs it.
    migrate: (stored, from) =>
      from === 0 ? (stored as { state: Settings }).state : (stored as Settings),
  },
);
```

`persisted` uses `localStorage` or `sessionStorage`, and both are synchronous. For another storage, such as IndexedDB, write the effect yourself. `$state.snapshot` turns the state into plain data, and reading all of it makes the effect run after any change:

```ts file=notes.rune.ts
import { $effect, $state, untrack } from '@re-runes/react';
import { get, set } from 'idb-keyval';

export const notes = $state({ items: [] as string[], loaded: false });

if (typeof window !== 'undefined') {
  void get<string[]>('notes').then((saved) => {
    notes.items = saved ?? [];
    notes.loaded = true;
  });

  $effect.root(() => {
    $effect(() => {
      const items = $state.snapshot(notes.items);
      untrack(() => {
        if (notes.loaded) void set('notes', items);
      });
    });
  });
}
```

## One store for each request

On a Next.js server, a module is shared by every request, so a store with a user's data cannot be a module. With Zustand you made it in a provider with `createStore`. `createContextStore` is the same idea:

```ts file=request-cart.rune.ts
'use client';

import { $state, createContextStore } from '@re-runes/react';

export const [CartProvider, useCart] = createContextStore((initial: string[]) => {
  const items = $state([...initial]);
  return { items, add: (item: string) => void items.push(item) };
});
```

[Server Components](server-components.md) has the rest.

## Slices

A `createXSlice(set, get)` that you spread into one store becomes a module for each slice. If a slice needs another one, import it: the modules can read and write each other, and a function that does both is a plain function.

## Tests

With Zustand a test put the state back with `setState(initial, true)`. Here, put the fields back in `afterEach`, or export a `reset()` next to the actions:

```ts file=cart.test.ts
import { afterEach, expect, test } from 'vitest';
import { addItem, cart } from './cart.rune';

afterEach(() => {
  cart.items = [];
});

test('adds an item', () => {
  addItem('apple');
  expect(cart.items).toEqual(['apple']);
});
```

The test runner needs the plugin too: with Vitest, add `reRunes()` to the Vite plugins. There is no transform for Jest.

## What behaves differently

These are the ones that broke a real port, in order of how likely you are to meet them.

**Write through the store, never through a value you read in render.** A value read while rendering is a read-only snapshot. With Zustand, `todo.done = true` on what a selector returned changed the store without telling anyone; here it throws. Call an action with the id, as you would have with Zustand:

```tsx file=todo-list.tsx
import { toggle, todos } from './todos.rune';

export function TodoList() {
  return (
    <ul>
      {todos.items.map((todo) => (
        // `todo.done = !todo.done` here would throw: `todo` is a snapshot.
        <li key={todo.id}>
          <input type="checkbox" checked={todo.done} onChange={() => toggle(todo.id)} />
          {todo.title}
        </li>
      ))}
    </ul>
  );
}
```

```ts file=todos.rune.ts
import { $state } from '@re-runes/react';

export type Todo = { id: number; title: string; done: boolean; seen?: boolean };

export const todos = $state({ items: [] as Todo[] });

export function toggle(id: number) {
  const todo = todos.items.find((t) => t.id === id);
  if (todo) todo.done = !todo.done;
}

export function markSeen(id: number) {
  const todo = todos.items.find((t) => t.id === id);
  if (todo) todo.seen = true;
}
```

**A value from render changes identity on every write.** With Zustand the object a selector gave you stayed the same object when something inside it changed. A snapshot is a new object after each change inside it, which is what lets `memo` and React Compiler skip what did not change. An effect that depends on a snapshot, and writes to the state it came from, runs again after each write, and in a production build ends in React's error #185, "Maximum update depth exceeded". Depend on an id:

```tsx file=mark-seen.tsx
import { useEffect } from 'react';
import { markSeen, todos } from './todos.rune';

export function MarkSeen({ id }: { id: number }) {
  const todo = todos.items.find((t) => t.id === id);

  // Loops: every write makes a new `todo`.
  useEffect(() => {
    if (todo) markSeen(todo.id);
  }, [todo]);

  // Fine: an id does not change.
  useEffect(() => {
    markSeen(id);
  }, [id]);

  return null;
}
```

**An object you keep a reference to after putting it into state is not the state.** `const reply = { text: '' }; messages.push(reply); reply.text += chunk` changes the plain object, and the UI keeps showing the old text. Change the one in the state, for example by its id. A chat that streams a reply into a message is where this shows up.

**A library that calls your render function.** A component from a library without runes, such as a drag-and-drop list, that calls your function itself does not follow what that function reads. Read the values in your component body and pass them in.

**Methods that lose `this`.** A method that uses `this` breaks when it is passed on as `onClick={store.method}`. Pass `() => store.method()`, or use the name of the store inside the method.

**A store that is a function.** `export const useStore = create(…)`, used as `useStore.getState().items[0].title`, is a function with methods. It updates components from version 0.5.0. Exporting the store object is simpler and works in every version.

**How finely components update.** Zustand re-renders a component when the result of its selector changes. Here a component follows the state it read. See [Rendering](limits.md#rendering) for how fine that is.

## Order of work

1. Add the [plugin](getting-started-vite.md) ([Next.js](getting-started-nextjs.md)).
2. Take one store, preferably a small one without `persist`. Make its rune file, change its consumers, delete the Zustand store. Run the type check and the tests.
3. Do the others. Then remove `zustand`.

A trial port of NextChat, nine Zustand stores and 46 files that used them, type-checked and built after the move. What went wrong in it is in the list above.
