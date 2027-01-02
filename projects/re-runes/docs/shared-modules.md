# Shared modules

State that several components use lives outside them, in a **rune file**: a file whose name ends in `.rune.ts`, `.rune.js`, `.rune.tsx` or `.rune.jsx`. Runes outside a component or hook are allowed only there. So is a `persisted`, `resource`, `searchParam` or `entryState` made at the top level of a file, and a `new ReactiveMap()` or another reactive class made anywhere outside a component or hook, whether imported by name or through `import * as R`. In a plain file those are a compile error that tells you to rename it to `.rune.ts` (for a `.test.`, `.spec.` or `.stories.` file, to move the value into a `.rune.ts` file and import it). A `persisted`, `resource`, `searchParam` or `entryState` inside a function is fine in any file. A `new` is fine only inside a component or a hook.

```ts file=cart.rune.ts
import { $derived, $state } from '@re-runes/react';

export const cart = $state({ items: [{ name: 'apple', price: 2 }] });

const total = $derived(cart.items.reduce((sum, item) => sum + item.price, 0));

export const totals = {
  get total() {
    return total;
  },
};

export function add(name: string, price: number) {
  cart.items.push({ name, price });
}
```

```tsx file=cart.tsx
import { add, cart, totals } from './cart.rune';

export function Cart() {
  return (
    <button onClick={() => add('pear', 3)}>
      {cart.items.length} items, {totals.total}
    </button>
  );
}
```

There is no provider, no hook and no selector.

## How a component learns that state is shared

The compiler looks at one file at a time, so it needs a sign. The sign is an import path that ends in `.rune`.

It also follows imports through plain `.ts`, `.js`, `.mjs`, `.mts`, `.cjs` and `.cts` files, so a barrel works:

```ts file=index.ts
export * from './cart.rune';
```

```tsx file=from-barrel.tsx
import { cart } from './index';

export function Size() {
  return <p>{cart.items.length}</p>;
}
```

A plain file that calls `bindResource` or `bindPages`, or that imports the entry another package has for re-runes (as `getby.js/re-runes/react`), counts as a rune file here: what it exports can make shared state anywhere. So a component follows a [bound resource](resource.md#with-an-http-client) whichever file made it.

It does **not** follow `.tsx` or `.jsx` files, packages in `node_modules`, `import()` or `require()`. State reached only that way shows its first value and never updates. (A `.tsx` file that re-exports from a rune file is a compile error, to catch the most likely mistake.) When you must reach state some other way, mark the file by hand:

```tsx
import '@re-runes/react';
```

## What you can export

| Export | Allowed |
|---|---|
| a `$state` object or array that is never reassigned | yes |
| an object with getters | yes |
| a class with rune fields, or an instance of one | yes |
| a factory function | yes |
| a variable that is reassigned (`let`, then `count++`) | no: compile error |
| a `$derived` | no: compile error |

For the last two, wrap the value:

```ts file=counter.rune.ts
import { $derived, $state } from '@re-runes/react';

let count = $state(0);
const double = $derived(count * 2);

export const counter = {
  get count() {
    return count;
  },
  get double() {
    return double;
  },
  increment() {
    count++;
  },
};
```

## What a component can read

A component updates for state it reaches through a property, a getter or a call. A call records what it read while the component rendered, so a function or a method works as well as a getter.

```ts file=names.rune.ts
import { $state } from '@re-runes/react';

const names = $state(['ada']);

export const getCount = () => names.length;

export const people = {
  get count() {
    return names.length;
  },
  add: (name: string) => names.push(name),
};
```

```tsx file=names.tsx
import { getCount, people } from './names.rune';

export function Names() {
  return (
    <button onClick={() => people.add('grace')}>
      {/* Both update. */}
      {people.count} and {getCount()}
    </button>
  );
}
```

This holds for functions imported from a rune file, for functions of the component's own file that read module state, for methods of an exported object and for what `useFactory` returns. A call inside a function given to a hook, such as `useMemo` or `useCallback`, is left to that hook's deps.

An exported array of state objects (`export const lists = [a, b]`) and getters deeper inside an exported object are followed too.

Inside a component, an exported object with getters or methods is a stand-in with the same properties, so `===` with the original is false there. So is a function the component calls: its identity changes when what it read changes.

## Factories

A factory makes a new piece of state each time it is called.

```ts file=toggle.rune.ts
import { $state } from '@re-runes/react';

export function createToggle(initial = false) {
  let on = $state(initial);
  return {
    get on() {
      return on;
    },
    flip() {
      on = !on;
    },
  };
}

// One for the whole app.
export const sidebar = createToggle(true);
```

### `useFactory`

A component that wants its own instance uses `useFactory`. It calls the factory once per component and keeps the result. [The `useFactory` page](use-factory.md) says when to use it and when not to.

```tsx file=panel.tsx
import { useFactory } from '@re-runes/react';
import { createToggle } from './toggle.rune';

export function Panel() {
  const open = useFactory(createToggle);
  const pinned = useFactory(() => createToggle(true));

  return (
    <div>
      <button onClick={() => open.flip()}>{open.on ? 'open' : 'closed'}</button>
      <button onClick={() => pinned.flip()}>{pinned.on ? 'pinned' : 'free'}</button>
    </div>
  );
}
```

Calling a factory directly in a component body would make new state on every render. In development that throws and names `useFactory`. The check covers factories and classes declared in the same file or imported from shared state. One that arrives as a prop, through a context or from a package is not recognized if the component has no other runes.

Effects that the factory creates start when the component mounts and stop when it unmounts. See [`$effect`](effect.md#effects-in-factories).

## Classes

A class with rune fields works like a factory. Export an instance to share it, and the class itself so that components can make their own.

```ts file=counter-class.rune.ts
import { $derived, $state } from '@re-runes/react';

export class Counter {
  count = $state(0);
  double = $derived(this.count * 2);

  increment() {
    this.count++;
  }
}

// One for the whole app.
export const clicks = new Counter();
```

```tsx file=counters.tsx
import { useFactory } from '@re-runes/react';
import { clicks, Counter } from './counter-class.rune';

export function Counters() {
  const own = useFactory(() => new Counter());

  return (
    <div>
      <button onClick={() => clicks.increment()}>shared: {clicks.double}</button>
      <button onClick={() => own.increment()}>own: {own.double}</button>
    </div>
  );
}
```

Fields are read directly, with no getters needed. Pass methods as `() => clicks.increment()`, not `clicks.increment`, which would lose `this`. [Classes](classes.md) has the rest of the rules, and how to build an app's state from several classes.

## In a package that you publish

A library can use runes inside. Build it with the plugin, as an app, so that what you publish is compiled: nothing in `node_modules` is compiled by the app that installs it, and a rune there throws.

- **Leave the runtime out of the build.** Everything from `@re-runes/react` is external, as `react` is. Compiled code imports `@re-runes/react/internal`, and a copy of it in your bundle would be a second runtime.
- **Name it as a peer.** Compiled code needs the version it was compiled with, or a later one: `"@re-runes/react": ">=0.22.0"` in `peerDependencies`, beside `"react": "^19"`.
- **Components and hooks** of the library then work in any app, also one that has no plugin.
- **State that the app reads itself** needs the sign that [the compiler looks for](#how-a-component-learns-that-state-is-shared), since packages are not looked into. Give it an entry whose path ends in `.rune`, such as `"./cart.rune"` in `exports`, and the app writes `import { cart } from 'my-library/cart.rune'`.

A package that is used from source in one repository is compiled by the app, and needs none of this.

## On the server

Module state on a server is shared by every request. Read [Server Components](server-components.md) before keeping anything about a user in it.

## While developing

- Editing a rune file creates its state again.
- Editing a rune file that has `$effect.root` leaves the old effects running until the page is reloaded.
- After an edit, existing instances of a class keep their old methods.
