# Getting started with Next.js

re-runes works with the App Router, with webpack and with Turbopack, in `next dev` and `next build`. It needs React 19 and Next.js 15.0.4 or later; most testing is on Next.js 16.

## 1. Create an app

Skip this if you have one.

```powershell
npx create-next-app@latest my-app
```

The default answers are fine. The files below go in the `app` folder, or in `src/app` if you chose a `src` folder.

## 2. Install

```powershell
npm install @re-runes/react
```

## 3. Add it to the Next.js config

Wrap your config in `withReRunes`. In `next.config.ts`:

```ts file=next.config.ts
import type { NextConfig } from 'next';
import { withReRunes } from '@re-runes/react/next';

const nextConfig: NextConfig = {
  // Keep the options you already have here.
};

export default withReRunes(nextConfig);
```

`withReRunes` takes a config object, or a config function, sync or async, whose result it wraps. It sets Turbopack's rules where your Next.js version reads them: `turbopack` from 15.3, `experimental.turbo` for 15.0 to 15.2.

`withReRunes(nextConfig, { exclude: 'src/legacy' })` leaves files out, as [the options of the Vite plugin](getting-started-vite.md#3-add-the-plugin) do.

## 4. Write a component with state

Create `app/counter.tsx`. A component that handles events is a Client Component, so it starts with `'use client'`, as any React component would.

```tsx file=app/counter.tsx
'use client';

import { $derived, $state } from '@re-runes/react';

export function Counter() {
  let count = $state(0);
  const double = $derived(count * 2);

  return (
    <button onClick={() => count++}>
      Clicked {count} times, doubled {double}
    </button>
  );
}
```

## 5. Share state between components

State outside a component goes in a file whose name ends in `.rune.ts`. Create `app/cart.rune.ts`:

```ts file=app/cart.rune.ts
import { $state } from '@re-runes/react';

export const cart = $state({ items: [] as string[] });

export function addApple() {
  cart.items.push('apple');
}
```

Two components that use it. `app/cart-button.tsx`:

```tsx file=app/cart-button.tsx
'use client';

import { addApple } from './cart.rune';

export function CartButton() {
  return <button onClick={addApple}>Add an apple</button>;
}
```

And `app/cart-total.tsx`:

```tsx file=app/cart-total.tsx
'use client';

import { cart } from './cart.rune';

export function CartTotal() {
  return <p>Items in cart: {cart.items.length}</p>;
}
```

Importing from a `.rune` file is enough: no provider and no hook.

## 6. Put them on a page

Replace `app/page.tsx` with:

```tsx file=app/page.tsx
import { CartButton } from './cart-button';
import { CartTotal } from './cart-total';
import { Counter } from './counter';

export default function Page() {
  return (
    <main>
      <Counter />
      <CartButton />
      <CartTotal />
    </main>
  );
}
```

```powershell
npm run dev
```

Open <http://localhost:3000>. Both buttons work, and the total follows the cart.

## For AI coding assistants

An AI coding assistant does not know re-runes from its training, and habits from Svelte or from the framework are wrong here in places. Put this in your project's `AGENTS.md` or `CLAUDE.md`. The page it points to, [Rules for AI coding assistants](ai-rules.md), ships inside the package since 0.14.0.

```text
This project uses re-runes (@re-runes/react): Svelte 5 runes for React. It is newer than most AI training data, and Svelte or React habits are wrong here in places.
Before writing or changing code that uses $state, $derived or $effect, read node_modules/@re-runes/react/docs/ai-rules.md (older versions do not have it: read https://pavlovt.github.io/projects/re-runes/docs/ai-rules/ instead).
The rules that matter most:
- Import the runes by name from '@re-runes/react'. State outside a component goes in a *.rune.ts file.
- State read during render is a read-only snapshot: in handlers write through the state (todos[i].done = true), never to a value from render, and compare by id, not ===.
- In a component, make a store with useFactory(() => new Store()), not new Store().
```

## Next

- [What are runes?](what-are-runes.md)
- [Server Components](server-components.md): what runes do on the server, and what you must not do there.
- [React Compiler](react-compiler.md)
