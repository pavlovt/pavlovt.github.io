# Server Components

In Next.js, code with runes can run in three places: Client Components, which are rendered on the server and then taken over by the browser; Server Components, which only run on the server; and Server Actions and route handlers.

## Runes in a Server Component

A Server Component renders once, so state there is an ordinary value. `$state` is the value, `$derived` is computed once and again when the state it read is written, and `$effect` does nothing. `$effect.tracking()` is `false` inside a `$derived` there. This lets shared code be imported on both sides.

```tsx file=page.tsx
import { $derived, $state } from '@re-runes/react';

export default function Page() {
  const items = $state(['apple']);
  items.push('pear');
  const count = $derived(items.length);

  return <p>{count} items</p>;
}
```

There are no events there. State the user can change belongs in a Client Component. An `async` component cannot declare runes: use plain variables there.

## Server to client

Pass plain data as props, and start client state from it:

```tsx file=editor.tsx
'use client';

import { $state } from '@re-runes/react';

export function Editor({ initial }: { initial: { title: string } }) {
  const todo = $state(initial);
  return <input value={todo.title} onChange={(event) => (todo.title = event.target.value)} />;
}
```

## Client to server

Send a Server Action `$state.snapshot(value)`, a plain copy. State itself is a proxy; and a live instance of a class arrives at the server as a reference that it cannot read, with no error when sending.

```ts file=actions.ts
'use server';

export async function save(todo: { title: string }) {
  console.log(todo.title);
}
```

```tsx file=save-button.tsx
'use client';

import { $state } from '@re-runes/react';
import { save } from './actions';

export function SaveButton() {
  const todo = $state({ title: 'Write' });
  return <button onClick={() => save($state.snapshot(todo))}>Save {todo.title}</button>;
}
```

## Module state is shared by every request

A server process evaluates a rune file once. Whatever is in it is seen by every visitor.

So **changing module state while a component renders on the server throws**, in development and in production: one visitor's data would reach another's page.

```ts file=visits.rune.ts
import { $state } from '@re-runes/react';

export const visits = $state({ names: [] as string[] });
```

```tsx file=wrong.tsx
import { visits } from './visits.rune';

export default function Page({ name }: { name: string }) {
  visits.names.push(name); // throws on the server
  return <p>{visits.names.length}</p>;
}
```

What is allowed:

- changing module state in a Server Action or route handler (it is still shared by everyone, so keep no one's private data there);
- creating state while rendering, in a component or its factory, and changing it there;
- anything in the browser.

What is **not** caught, so avoid it: writes to plain objects, `Map`s and variables that are not state; writes from a Client Component of a package; writes from a render prop that another component calls; in production, writes from any component that the plugin did not compile.

For data that belongs to one request, pass it as props, keep it in `$state` of a component, or make a store per request.

## A store per request

### For Client Components: `createContextStore`

`createContextStore(factory)` gives a provider and a hook. Each provider makes its own store with the factory, so on the server every request gets one, and every component that calls the hook below that provider shares it.

```ts file=cart-store.rune.ts
'use client';

import { $state, createContextStore } from '@re-runes/react';

export const [CartProvider, useCart] = createContextStore((initial: string[]) => {
  const items = $state([...initial]);
  return {
    items,
    add: (item: string) => void items.push(item),
  };
});
```

A Server Component passes the request's data to the provider as `initial`, which has to be data that can be sent to the browser:

```tsx file=cart-page.tsx
import type { ReactNode } from 'react';
import { CartProvider } from './cart-store.rune';

export default function Layout({ children }: { children: ReactNode }) {
  return <CartProvider initial={['apple']}>{children}</CartProvider>;
}
```

```tsx file=cart-button.tsx
'use client';

import { useCart } from './cart-store.rune';

export function CartButton() {
  const cart = useCart();
  return <button onClick={() => cart.add('pear')}>{cart.items.length} items</button>;
}
```

- The factory runs once, when the provider mounts. A later `initial` changes nothing; give the provider a `key` to start over.
- The factory may use `$state`, `$derived` and `$effect`, or make an instance of a class with runes. Its effects run while the provider is mounted.
- Calling the hook with no provider above throws.
- In the browser, the store lives as long as its provider. In a layout, it survives going from page to page.
- It works the same without Next.js, to give each part of a page its own store.

### For Server Components: `cache`

Server Components have no context. React's `cache` makes a value once per request:

```ts file=seen.rune.ts
import { $state } from '@re-runes/react';
import { cache } from 'react';

export const getSeen = cache(function seen() {
  const names = $state<string[]>([]);
  return names;
});
```

Every Server Component that calls `getSeen()` while rendering one request gets the same array, and may change it.

## Hydration

The browser must start with the same module state as the server used, or React reports a hydration mismatch. Do not read `localStorage` or `window` where a module is initialised. Read them in an effect, or use [`persisted`](reactivity.md#kept-in-the-browser-persisted), which does that for web storage:

```tsx file=preference.tsx
'use client';

import { $effect, $state } from '@re-runes/react';

export function Preference() {
  let size = $state('medium');

  $effect(() => {
    size = localStorage.getItem('size') ?? size;
  });

  return <p>{size}</p>;
}
```

## Copies of a module in Next.js

Next.js builds the server in layers, each with its own copy of a module:

- Client Components rendered on the server never see what a Server Action or route handler changed.
- With **webpack**, a Server Action that a Client Component imports has its own copy, so Server Components do not see its changes either. Import the action in a Server Component and pass it down as a prop, and they share one copy:

```tsx file=save-with.tsx
'use client';

export function Save({ save }: { save: (todo: { title: string }) => Promise<void> }) {
  return <button onClick={() => save({ title: 'Write' })}>Save</button>;
}
```

```tsx file=with-action.tsx
import { save } from './actions';
import { Save } from './save-with';

export default function Page() {
  return <Save save={save} />;
}
```

Do not rely on module state to pass data between requests. Use a database.
