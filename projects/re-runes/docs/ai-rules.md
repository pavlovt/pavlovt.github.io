# Rules for AI coding assistants (React)

This page is for an AI coding assistant, or a person, who writes code with `@re-runes/react`. The library is newer than most training data, and habits from Svelte or from plain React are wrong here in places. Read the rules first. Each one links to the page with the detail.

## Setup

```powershell
npm install @re-runes/react
```

It needs React 19. Put the plugin before the React plugin, so that it sees the code as written:

```ts file=vite.config.ts
import react from '@vitejs/plugin-react';
import reRunes from '@re-runes/react/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [reRunes(), react()],
});
```

In Next.js, wrap the config: `export default withReRunes(nextConfig)`, with `withReRunes` from `@re-runes/react/next`. Vitest needs the plugin too. See [Vite](getting-started-vite.md) and [Next.js](getting-started-nextjs.md). Import the runes by name from `@re-runes/react`, and the reactive built-ins from `@re-runes/react/reactivity`. An editor needs no plugin.

## Rules

1. **Set up the plugin and import the runes by name.** `$state(0)` without an import is a TypeScript error. `import * as` is a compile error. Without the plugin it throws `$state ran without being compiled`. [More](getting-started-vite.md)
2. **State read while rendering is a read-only snapshot.** In handlers write through the state (`todos[index]!.done = true`), never to a value taken during render, such as `todo.done = true` inside `todos.map(…)`. That throws. [More](state.md#state-is-read-only-while-rendering)
3. **Compare items by id, not with `===`.** A value from render is a snapshot, so `todo === other` can be false (silent). `indexOf` and `includes` still find the item. [More](limits.md#snapshots-during-render)
4. **State outside a component goes in a `*.rune.ts` file** (also `.rune.js`, `.rune.tsx`, `.rune.jsx`). Anywhere else it is a compile error. Reached through a `.tsx` file, a package, `import()` or `require()`, it is silent: the component shows the first value and never updates. [More](shared-modules.md#how-a-component-learns-that-state-is-shared)
5. **In a component, make an instance with `useFactory`, and pass methods as arrows.** `new Counter()` in render makes new state on every render: in development it throws, in production it is silent. `onClick={counter.increment}` loses `this`. In a class only rune fields are state: a plain field such as `n = 0` shows no change (silent). [More](use-factory.md)
6. **A rune is a statement at the top level of a component or hook, and initializes a variable of its own.** A rune in a condition, loop, nested function or after a `return` is a compile error, and so is a class component or an async component with runes. Declare with `let` what you assign. [More](what-are-runes.md)
7. **Never destructure `$state` or `$derived`.** `const { first } = $state({ first: 'Ada' })` is a compile error. [More](state.md#destructuring)
8. **Do not export a `$state` variable that is assigned, or a `$derived`.** Both are compile errors. Export a `const` `$state` object, an object with getters, functions or a class. A function in a `*.rune.ts` file that makes a rune returns a getter too: `return total` gives the value once (silent). A custom hook can return the value. [More](shared-modules.md#what-you-can-export)
9. **Use `ReactiveMap`, `ReactiveSet`, `ReactiveDate` and `ReactiveURL`, and wrap one made in a component in `$state(…)`.** A built-in `Map` or `Set` in `$state` is silent, with one warning in development. [More](reactivity.md#in-a-component)
10. **Change a `$state.raw` value by assigning a new one.** `rows.push(1)` shows nothing (silent), and so does changing an instance of a class without runes. [More](state.md#stateraw)
11. **There is no `$props`, `$bindable`, `$host` or `bind:`.** Props are the function's argument: pass a value and an `onChange` callback. [More](props-bindable-host.md)
12. **Use `$state.snapshot(x)` to give plain data to `structuredClone`, a Server Action, storage or a library.** In development `structuredClone` of a value read during render throws. `JSON.stringify` of a class instance leaves out the rune fields. [More](state.md#statesnapshot)
13. **Effects have no dependency array.** Only what is read before the first `await` is followed (silent otherwise). At module level an effect goes in `$effect.root`, and in a component `$effect.root` is a compile error. An effect that changes what it reads runs again until the value settles, and throws after 25 runs if it never does: compute the value with `$derived`, or read it in `untrack`. `untrack` does not cover props: a callback prop that is a new function on every render runs the effect again, so [keep it in a ref](effect.md#a-callback-prop). [More](effect.md#writing-state-in-an-effect)
14. **Compute with `$derived`, not `useMemo` or `useCallback`.** `useMemo(() => getTotal(), [])` stays stale (silent). Put ids in the deps of `useEffect`, not values from render. [More](limits.md#effects)
15. **Never write shared state while a component renders.** In the browser that throws in development. On the server it throws always, because module state is shared by every request. Keep one user's data in props, in a component's state or in `createContextStore`. [More](server-components.md#module-state-is-shared-by-every-request)
16. **Fetch with `resource(source, fetcher)`, not with `$effect` and `fetch`.** After a write, `set(value)` shows a whole answer and `update(fn)` changes a part of it. After an `await` name what the data belongs to, `set(value, { for: id })`: without it the answer lands on the page that is open now (silent). When two writes can overlap, or the user can sign out meanwhile, call `const write = data.begin()` before the request and `write.set(answer)` after it, and `invalidate()` if that gives `false`. Give resources that change together a `resourceGroup('…')` in `groups`, and call its `invalidate()` or `clear()`. A resource without a source that belongs to one page takes `{ when: () => router.path === '/cart' }`, and asks only then. For the data of a user give the group `{ clearOnRestore: true, tabs: 'my-app/visitor' }`, so that a page from the back/forward cache and other tabs are cleared too. In a class hold a resource in a rune field, `$state.raw(resource(…))`: one in a plain field never starts. One in a `#private` rune field starts only when a component reads it through a getter while rendering. [More](resource.md#writing-data) With one server for most of them, bind the client once (`export const resource = bindResource(fetchClient({ baseURL: '/api' }))` in a file of the app) and write `resource<Todo[]>(() => ({ url: '/todos', query: { done } }))`: the source gives the call, which must be plain data. A list that grows is `pages(source, fetcher, { next })` with `more()` and `hasMore`, not an array that you push to. For the data of a prop or of an argument of a hook, make a family in a rune file, `export const userOf = keyed((id: string) => resource(() => id, fetchUser))`, and read `userOf.of(id).current` in the component: do not copy the prop into `$state`.

## Samples

Rules 2 and 3: write through the state, compare by id.

```tsx file=todos.tsx
import { $state } from '@re-runes/react';

export function Todos() {
  const todos = $state([{ id: 1, title: 'Write', done: false }]);
  let selected = $state(1);

  return (
    <ul>
      {todos.map((todo, index) => (
        <li key={todo.id} className={todo.id === selected ? 'on' : ''} onClick={() => (selected = todo.id)}>
          {/* Not `todo.done = …`, which throws, and not `todo === other`, which can be false. */}
          <input type="checkbox" checked={todo.done} onChange={() => (todos[index]!.done = !todo.done)} />
          {todo.title}
        </li>
      ))}
    </ul>
  );
}
```

Rule 4, wrong: shared state in a file that is not `*.rune.ts`.

```ts file=cart.ts error="must be in a *.rune file"
import { $state } from '@re-runes/react';

export const cart = $state({ items: [] as string[] });
```

Rules 4, 5 and 8, right: `cart.rune.ts` exports a `const` object, and getters for a derived value.

```ts file=cart.rune.ts
import { $derived, $state } from '@re-runes/react';

export const cart = $state({ items: [] as string[] });
const count = $derived(cart.items.length);
export const totals = { get count() { return count; } };

export class Counter {
  count = $state(0);
  increment() {
    this.count++;
  }
}
```

```tsx file=clicks.tsx
import { useFactory } from '@re-runes/react';
import { cart, Counter, totals } from './cart.rune';

export function Clicks() {
  const counter = useFactory(() => new Counter()); // not `new Counter()`, which throws in development
  // `() => counter.increment()`, not `counter.increment`, which loses `this`
  return <button onClick={() => (counter.increment(), cart.items.push('x'))}>{counter.count} {totals.count}</button>;
}
```

Rules 9, 10 and 12: reactive built-ins, replacing a raw value, a snapshot for storage.

```tsx file=basket.tsx
import { $state } from '@re-runes/react';
import { ReactiveMap } from '@re-runes/react/reactivity';

export function Basket() {
  const amounts = $state(new ReactiveMap<string, number>()); // not `new Map()`
  let rows = $state.raw<number[]>([]);

  function add() {
    amounts.set('apple', (amounts.get('apple') ?? 0) + 1);
    rows = [...rows, rows.length]; // not `rows.push(…)`, which shows nothing
    localStorage.setItem('rows', JSON.stringify($state.snapshot(rows)));
  }

  return <button onClick={add}>{amounts.size} kinds, {rows.length} rows</button>;
}
```

## Warnings of the browser in the terminal

re-runes warns in the browser's console, in development, and every such warning starts with `re-runes: `. You do not see that console. Read the dev server's output: the warning is there when the tool forwards it:

- **Vite 8:** on its own when Vite detects an AI assistant. Without that: `server: { forwardConsole: true }`.
- **Vite 5 to 7:** the re-runes plugin does it when an AI assistant runs the server. It reads `AI_AGENT` and the variables of the common assistants; if yours sets none, start the server with `AI_AGENT=1`.
- **Next.js 16.2 and later:** on its own. 16.1 writes it to `.next/dev/logs/next-development.log`. 15.4 to 16.0 need `experimental: { browserDebugInfoInTerminal: true }`, which forwards every `console.log` too. 15.0 to 15.3 have nothing: look in the browser.
- **webpack, Rspack, Rollup, esbuild:** look in the browser.

## What differs from Svelte

- Runes are imported, not globals. `.svelte.ts` becomes `.rune.ts`, and components are `.tsx` files.
- State is read-only during render. There is no `bind:`, `$props`, `$bindable` or `$host`.
- A component renders again as a whole, and runes follow the rules of hooks.
- `$effect.pre` runs after React has changed the DOM, and `$effect.tracking()` is false in render.
- `SvelteMap` becomes `ReactiveMap`, wrapped in `$state` in a component.
- A `$derived` field reads only its own instance. An instance held in a plain field of another instance is not followed: use `$state.raw`.

See [Coming from Svelte](coming-from-svelte.md) and [Known limits](limits.md).

## Paste into AGENTS.md or CLAUDE.md

```text
This project uses re-runes (@re-runes/react): Svelte 5 runes for React. It is newer than most AI training data, and Svelte or React habits are wrong here in places.
Before writing or changing code that uses $state, $derived or $effect, read node_modules/@re-runes/react/docs/ai-rules.md (older versions do not have it: read https://pavlovt.github.io/projects/re-runes/docs/ai-rules/ instead).
The rules that matter most:
- Import the runes by name from '@re-runes/react'. State outside a component goes in a *.rune.ts file.
- State read during render is a read-only snapshot: in handlers write through the state (todos[i].done = true), never to a value from render, and compare by id, not ===.
- In a component, make a store with useFactory(() => new Store()), not new Store().
```
