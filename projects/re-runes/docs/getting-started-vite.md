# Getting started with Vite

re-runes is tested with Vite 8 and needs React 19. The plugin needs Node.js 20.19 or later.

## 1. Create an app

Skip this if you have one.

```powershell
npm create vite@latest my-app -- --template react-ts
```

## 2. Install

```powershell
npm install @re-runes/react
```

## 3. Add the plugin

In `vite.config.ts`, with `reRunes()` first, so that it sees your code as you wrote it:

```ts file=vite.config.ts
import react from '@vitejs/plugin-react';
import reRunes from '@re-runes/react/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [reRunes(), react()],
});
```

`reRunes({ exclude: 'src/legacy' })` leaves files as they are, and `include` compiles only the ones that it names. Each takes a path from the folder that you run the bundler in (a folder stands for all that is in it, and `*`, `**` and `{a,b}` work), a regular expression, or a list. Runes do not work in a file that is left out, and its components do not follow shared state: in development a warning names the keys of shared state that such a component reads. The plugins for the [other bundlers](#other-bundlers) take the same options.

To use React Compiler too, see [React Compiler](react-compiler.md#vite).

## 4. Write a component with state

Create `src/Counter.tsx`:

```tsx file=src/Counter.tsx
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

State outside a component goes in a file whose name ends in `.rune.ts`. Create `src/cart.rune.ts`:

```ts file=src/cart.rune.ts
import { $state } from '@re-runes/react';

export const cart = $state({ items: [] as string[] });

export function addApple() {
  cart.items.push('apple');
}
```

And a component that uses it, `src/Cart.tsx`:

```tsx file=src/Cart.tsx
import { addApple, cart } from './cart.rune';

export function Cart() {
  return <button onClick={addApple}>Items in cart: {cart.items.length}</button>;
}
```

## 6. Show them

Replace `src/App.tsx` with:

```tsx file=src/App.tsx
import { Cart } from './Cart';
import { Counter } from './Counter';

export default function App() {
  return (
    <main>
      <Counter />
      <Cart />
    </main>
  );
}
```

```powershell
npm run dev
```

## Other bundlers

The same plugin is the default export of `@re-runes/react/rollup`, `@re-runes/react/esbuild`, `@re-runes/react/webpack` and `@re-runes/react/rspack`. Add it to `plugins`. These four are tested only by building a small app, not in a browser or in watch mode.

## Node.js without a bundler

`node --test`, a script or a server that runs rune files as they are needs a loader (Node.js 22.15 or later):

```powershell
node --import @re-runes/react/node --test
```

It compiles `.rune.ts` and `.rune.js` files, and the components that read their state, as Node loads them. Packages in `node_modules` are left alone, and line numbers stay as you wrote them. The rest is as in Node: an import names its file with the extension (`./cart.rune.ts`), and there is no JSX. For `.tsx` files, and imports as bundlers take them, add [tsx](https://tsx.is) after it: `node --import @re-runes/react/node --import tsx app.tsx`. The loader takes no options, so `include` and `exclude` are for bundlers alone.

What runs in Node is the server to the package. For a test that acts as a browser, see [Tests without a DOM](resource.md#tests-without-a-dom).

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
- [Shared modules](shared-modules.md)
