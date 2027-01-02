# `useFactory`

`useFactory` gives a component its own instance of a store: a class with rune fields, or the object a factory function returns. It makes the instance on the first render, keeps it for as long as the component is on the screen, and starts and stops the effects it creates.

```ts file=counter.rune.ts
import { $derived, $state } from '@re-runes/react';

export class Counter {
  count = $state(0);
  double = $derived(this.count * 2);

  constructor(start = 0) {
    this.count = start;
  }

  increment() {
    this.count++;
  }
}

// One for the whole app.
export const likes = new Counter();
```

```tsx file=counters.tsx
import { useFactory } from '@re-runes/react';
import { Counter, likes } from './counter.rune';

export function Counters() {
  // One for each `Counters` on the page.
  const own = useFactory(() => new Counter(5));

  return (
    <div>
      <button onClick={() => likes.increment()}>likes: {likes.count}</button>
      <button onClick={() => own.increment()}>own: {own.count}</button>
    </div>
  );
}
```

`likes` is made once, when the file loads, so every component shares it. `own` is made for each `Counters` that is rendered: two of them on a page have two instances, and each is gone when its component is.

## What it does

- **Makes the instance once.** The function you give it runs on the first render only. Later renders get the same instance, until a value of [the list that you may give](#the-function-runs-once-or-once-for-some-values) changes.
- **Follows it.** The component renders again when a field it read changes, as it does for shared state, and only then. Methods work in handlers: `own.increment()`.
- **Owns its effects.** An `$effect` that the constructor or factory creates starts when the component mounts and stops when it unmounts. See [Effects](#effects).
- **Works in StrictMode.** The instance is made once. Its effects start, stop and start again with the extra mount that StrictMode does in development, and are running once at the end.

It takes any function that returns state, so these all work:

```tsx file=forms.tsx
import { useFactory } from '@re-runes/react';
import { Counter } from './counter.rune';
import { createToggle } from './toggle.rune';

export function Forms() {
  const open = useFactory(createToggle); // a factory function
  const pinned = useFactory(() => createToggle(true)); // with an argument
  const counter = useFactory(() => new Counter(5)); // a class
  return (
    <p>
      {String(open.on)} {String(pinned.on)} {counter.count}
    </p>
  );
}
```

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
```

A factory may also return an array, such as `[state, actions]`. The component follows the state in it as it follows an object's values, and the state stays writable in handlers. Only state is followed: pushing to the array itself is not.

```ts file=pair.rune.ts
import { $state } from '@re-runes/react';

export function createPair() {
  const state = $state({ n: 0 });
  return [state, { inc: () => state.n++ }] as const;
}
```

```tsx file=pair.tsx
import { useFactory } from '@re-runes/react';
import { createPair } from './pair.rune';

export function Pair() {
  const [state, actions] = useFactory(createPair);
  return (
    <button onClick={actions.inc}>
      {state.n}
    </button>
  );
}
```

## When to use it

Use it when the state belongs to one component, but is more than a single `$state` is good for:

- **State with rules.** A class that keeps a value and the code that changes it together, such as a quantity that never goes below one, or a form with `validate()` and `submit()`.
- **One per component.** A tab, a row, a card or a dialog that has its own copy of the same store, however many of them are on the page.
- **State that has effects.** A clock, a subscription or a timer that should run only while the component is on the screen, and that you want to write once in a rune file and use in many places.
- **A query or a mutation of one component.** [`createQuery` with `useFactory`](tanstack-query.md#a-query-of-one-component) stops when the component unmounts.
- **A store you want to test without React.** The class or factory is plain TypeScript in a rune file, and the component only decides where it lives.

## When not to use it

| You want | Use instead |
|---|---|
| One instance for the whole app (a cart, the current user, a theme) | `export const cart = new Cart()` in a rune file. Components import it, and need no hook. |
| A single value, or a small object, that only the component uses | `$state` in the component. No class or factory is needed. |
| The same store for a part of the tree, or one per request on the server | [`createContextStore`](server-components.md#a-store-per-request) |
| Several instances in one component, such as a list | `$state([new Todo('write'), new Todo('test')])`, or a child component for each item that calls `useFactory` itself |
| A value without runes (a `Date`, a `Map` from a library, a DOM node) | `useState` or `useRef`. `useFactory` adds nothing to a value that has no state. |
| A class component | Not possible: write a function component. |

Also:

- **Do not call a factory or `new` in the component body.** It would make new state on every render. In development it throws and names `useFactory`; the [ESLint plugin](eslint.md#re-runesno-factory-in-render-error) reports it too. This includes `useMemo` and a `useState` initializer: a store made there is not followed by the component.
- **Pass a function, not an instance.** `useFactory(() => new Counter())`, not `useFactory(new Counter())`. TypeScript refuses the second.
- **Do not use it for state that other components need.** An instance made by `useFactory` belongs to its component. Give it to a child as a prop, or use `createContextStore` for a whole subtree. A child that receives it follows its fields as long as it comes from a component with runes.

```tsx file=wrong.tsx
import { useState } from 'react';
import { Counter } from './counter.rune';

export function Wrong() {
  const direct = new Counter(); // throws in development
  const [held] = useState(() => new Counter()); // also throws in development
  return <p>{direct.count + held.count}</p>;
}
```

## It is a hook

`useFactory` follows the rules of hooks: call it at the top level of a component or of a custom hook, not in a condition, a loop or a handler. When one of those needs an instance that only sometimes exists, make a child component that has it.

## The function runs once, or once for some values

Without a list, the function you give `useFactory` runs on the first render. What it read from the props then is what the instance gets, and a later change to the props does not make a new instance.

With a list of values as the second argument, a new instance is made in the render in which one of them changes, as with `useMemo`. The component shows the new one in that same render, and the effects and requests of the one before end. So a resource can follow a prop, state or the value of a hook:

```ts file=report.rune.ts
import { resource } from '@re-runes/react/reactivity';

export const createReport = (url: string) =>
  resource(
    () => url,
    (url, { signal }) => fetch(url, { signal }).then((answer) => answer.json() as Promise<{ title: string }>),
  );
```

```tsx file=report.tsx
import { useFactory } from '@re-runes/react';
import { createReport } from './report.rune';

export function Report({ id, year }: { id: string; year: number }) {
  const url = `/reports/${id}?year=${year}`;
  const report = useFactory(() => createReport(url), [url]);
  return <h1>{report.current?.title ?? 'Loading…'}</h1>;
}
```

- The values are compared with `Object.is`. An object or array that is written in the render is another one each time, and makes a new instance each time: give what is in it (`[user.id]`), or keep it with `useMemo`. Development warns after 10 such renders.
- What was in the old instance is gone with it: its state, and the answer of a resource. To keep the answers of values that come back, use [`keyed`](resource.md#a-resource-for-each-key-keyed), which needs no hook.
- List all that the function reads from the render. `react-hooks/exhaustive-deps` checks it [when told to](eslint.md#with-eslint-plugin-react-hooks).

Without a list:

```tsx file=score.tsx
import { useFactory } from '@re-runes/react';
import { Counter } from './counter.rune';

export function Score({ start }: { start: number }) {
  // `start` is read once, when this `Score` is first rendered.
  const score = useFactory(() => new Counter(start));
  return <button onClick={() => score.increment()}>{score.count}</button>;
}

export function Level({ level }: { level: number }) {
  // A new `key` makes a new `Score`, and so a new instance.
  return <Score key={level} start={level * 10} />;
}
```

To start over when something changes, give the component a `key`, as above, or `useFactory` a list. A `key` also starts the component's own `$state` over. To keep the instance and change it, call a method on it from a handler.

## Effects

A constructor or a factory can create effects. `useFactory` owns them: they start after the component mounts, and stop and clean up when it unmounts. Without an owner they cannot start, so calling such a factory by itself throws.

```ts file=clock.rune.ts
import { $effect, $state } from '@re-runes/react';

export class Clock {
  now = $state(Date.now());

  constructor(ms = 1000) {
    $effect(() => {
      const id = setInterval(() => (this.now = Date.now()), ms);
      return () => clearInterval(id);
    });
  }
}
```

```tsx file=time.tsx
import { useFactory } from '@re-runes/react';
import { Clock } from './clock.rune';

export function Time() {
  const clock = useFactory(() => new Clock());
  return <time>{new Date(clock.now).toLocaleTimeString()}</time>;
}
```

For an instance that lives as long as the page, wrap the effects in `$effect.root`. See [Effects in a class](classes.md#effects-in-a-class) and [Effects in factories](effect.md#effects-in-factories).

## On the server

In a Server Component `useFactory` calls the function once and returns the result, because a Server Component renders once and has nothing to follow or clean up. In a Client Component it works as above, and its effects do not run while the page is rendered on the server.

## Messages

- **"… was called while a component was rendering"**: a factory or a class that creates state was called in a component body. Wrap it: `useFactory(() => createThing())`.
- **"this $effect needs an owner"**: a factory that creates an effect was called outside `useFactory`. Call it with `useFactory`, or create it inside `$effect.root`.

## Related

- [Shared modules](shared-modules.md): the factories and the instances that `useFactory` makes copies of.
- [Classes and app-wide stores](classes.md): classes with rune fields, and where an instance can live.
- [`$effect`](effect.md): effects, and how they are owned.
- [Server Components](server-components.md): `createContextStore` and state per request.
- [ESLint plugin](eslint.md): `no-factory-in-render`.
