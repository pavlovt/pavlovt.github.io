# `$effect`

`$effect` runs code after the screen has updated, to keep something outside React in step: the document title, a subscription, a canvas, storage. It has no dependency array.

```tsx file=title.tsx
import { $effect, $state } from '@re-runes/react';

export function Counter() {
  let count = $state(0);

  $effect(() => {
    document.title = `Count: ${count}`;
  });

  return <button onClick={() => count++}>{count}</button>;
}
```

## Lifecycle and cleanup

An effect in a component runs after the component mounts, and again after something it depends on changes. Return a function to clean up: it runs before the next run, and when the component unmounts.

```tsx file=chat.tsx
import { $effect, $state } from '@re-runes/react';

export function Chat({ room }: { room: string }) {
  const messages = $state<string[]>([]);

  $effect(() => {
    const socket = new WebSocket(`wss://example.com/${room}`);
    socket.onmessage = (event) => messages.push(String(event.data));
    return () => socket.close();
  });

  return <p>{messages.length} messages</p>;
}
```

Effects do not run during server rendering. In React's Strict Mode they run twice in development, as `useEffect` does, so make cleanup complete.

## How dependencies are tracked

An effect runs again when either of these changes:

- **state it read** during its last run. Only what is actually read counts, so a branch not taken is not watched;
- **a prop or another value that is not state** and that the effect uses: `room` above. The compiler finds these, so you do not list them.

What is read after an `await`, or in a callback that runs later (such as `socket.onmessage` above), is not tracked, as in Svelte.

```tsx file=conditional.tsx
import { $effect, $state } from '@re-runes/react';

export function Logger() {
  let enabled = $state(false);
  let count = $state(0);

  $effect(() => {
    // While `enabled` is false, `count` is not read, so changing it does nothing here.
    if (enabled) console.log(count);
  });

  return (
    <div>
      <button onClick={() => (enabled = !enabled)}>toggle</button>
      <button onClick={() => count++}>{count}</button>
    </div>
  );
}
```

`ref.current`, `window` and other changeable things that are not state never run an effect again. An object or array that the component builds while rendering, such as `const options = { limit }`, a sorted copy or the default in `{ tags = [] }`, counts as changed only when what is in it changes. A prop, or what a hook returns, counts as changed when it is another object, as in React. An instance of a class with runes, and what a [factory](#effects-in-factories) made, is the same one after a change inside it: the effect follows what it reads of it, and starts again only for another instance. A function that is new on every render, also one inside such an object, runs the effect on every render.

Declare what an effect uses above it. An effect that uses a variable declared later is a compile error.

### `untrack`

`untrack` reads state without depending on it.

```tsx file=untrack.tsx
import { $effect, $state, untrack } from '@re-runes/react';

export function Search() {
  let query = $state('');
  let user = $state('ada');

  // Runs when the query changes, not when the user does.
  $effect(() => {
    console.log(`${untrack(() => user)} searched for ${query}`);
  });

  return (
    <div>
      <input value={query} onChange={(event) => (query = event.target.value)} />
      <input value={user} onChange={(event) => (user = event.target.value)} />
    </div>
  );
}
```

### A callback prop

`untrack` covers state, not props. A parent often passes a new function on every render, and an effect that calls it then runs on every render, also inside `untrack`. React's `useEffectEvent` does not help, because it returns a new function on every render too. Keep the newest function in a ref:

```tsx file=search-box.tsx
import { useRef } from 'react';
import { $effect, $state, untrack } from '@re-runes/react';

export function SearchBox({ onSearch }: { onSearch: (query: string) => void }) {
  let query = $state('');
  const latest = useRef(onSearch);
  $effect.pre(() => {
    latest.current = onSearch;
  });

  // Runs when the query changes, not when the parent renders.
  $effect(() => {
    const current = query;
    untrack(() => latest.current(current));
  });

  return <input value={query} onChange={(event) => (query = event.target.value)} />;
}
```

The `untrack` keeps the effect from following state that `onSearch` reads.

## `getAbortSignal`

`getAbortSignal()` returns an `AbortSignal` that aborts when the effect runs again or is disposed, so that a request that is out of date can be cancelled. Call it at the top of the effect, not after an `await`, and keep the signal.

```tsx file=results.tsx
import { $effect, $state, getAbortSignal } from '@re-runes/react';

export function Results({ query }: { query: string }) {
  let results = $state<string[]>([]);

  $effect(() => {
    const signal = getAbortSignal();
    fetch(`/api/search?q=${encodeURIComponent(query)}`, { signal })
      .then((response) => response.json())
      .then((found: string[]) => (results = found))
      .catch((error) => {
        if (!signal.aborted) throw error;
      });
  });

  return <p>{results.length} results</p>;
}
```

- The signal aborts **before** the cleanup function runs. In Strict Mode, the first run's signal is aborted when the effect starts again.
- It works the same in `$effect.pre`, in effects in factories and in `$effect.root`. In a `$derived.by` it aborts when the derived is computed again, and in a component also when a prop it uses changes or when the component unmounts (after a microtask, surviving Strict Mode).
- Anywhere else, in a component body, an event handler, a cleanup function or after an `await`, it throws and names where it can be called.
- Aborting makes `fetch` reject with an `AbortError`, so check `signal.aborted` as above before treating a rejection as a failure.

## Writing state in an effect

It works, and the component renders again. An effect that changes what it also reads runs again until the value settles; after 25 runs that set each other off, it throws.

```tsx file=clamp.tsx
import { $effect, $state } from '@re-runes/react';

export function Volume() {
  let volume = $state(5);

  $effect(() => {
    if (volume > 10) volume = 10;
  });

  return <button onClick={() => (volume += 3)}>{volume}</button>;
}
```

## `$effect.pre`

Like `$effect`, but runs before the browser paints (it is built on `useLayoutEffect`).

```tsx file=pre.tsx
import { $effect, $state } from '@re-runes/react';
import { useRef } from 'react';

export function Log() {
  const lines = $state<string[]>([]);
  const box = useRef<HTMLDivElement>(null);

  $effect.pre(() => {
    // Scroll to the newest line before it is painted.
    if (lines.length && box.current) box.current.scrollTop = box.current.scrollHeight;
  });

  return (
    <div ref={box} onClick={() => lines.push('more')}>
      {lines.join(' ')}
    </div>
  );
}
```

**This differs from Svelte:** it runs after React has changed the DOM, not before, so it cannot measure what is about to be replaced.

## `$effect.root`

Effects need an owner that can stop them. In a component, the component is the owner. Elsewhere, `$effect.root` makes one: it runs its function at once and returns a function that stops every effect created inside.

```ts file=theme.rune.ts
import { $effect, $state } from '@re-runes/react';

export const theme = $state({ dark: false });

// A module is evaluated on the server too, where there is no document.
export const stopTheme =
  typeof document === 'undefined'
    ? () => {}
    : $effect.root(() => {
        $effect(() => {
          document.documentElement.dataset.theme = theme.dark ? 'dark' : 'light';
        });
      });
```

Under `$effect.root`, effects run **immediately** after each write, not later as in Svelte: two writes in a row run them twice. A call such as `array.splice` counts as one write. To run them once for several writes, put the writes in `batch(() => { ... })`, imported from `@re-runes/react`; it returns what the function returns.

`$effect.root` is for outside components. In a component body it is a compile error, because it would make a new root on every render.

## Effects in factories

A factory in a rune file can create effects. [`useFactory`](shared-modules.md#usefactory) starts them when the component mounts and stops them when it unmounts.

```ts file=clock.rune.ts
import { $effect, $state } from '@re-runes/react';

export function createClock(ms: number) {
  let ticks = $state(0);
  $effect(() => {
    const id = setInterval(() => ticks++, ms);
    return () => clearInterval(id);
  });
  return {
    get ticks() {
      return ticks;
    },
  };
}
```

```tsx file=clock.tsx
import { useFactory } from '@re-runes/react';
import { createClock } from './clock.rune';

export function Clock() {
  const clock = useFactory(() => createClock(1000));
  return <p>{clock.ticks}</p>;
}
```

Calling such a factory with no owner throws. Create it inside `$effect.root` if no component owns it.

## `$effect.tracking`

`$effect.tracking()` says whether state read at this point is being followed. It is `true` while an effect or a `$derived` runs, and `false` elsewhere, also inside `untrack`.

```ts file=tracking.rune.ts
import { $effect } from '@re-runes/react';

export function describeCaller() {
  return $effect.tracking() ? 'followed' : 'read once';
}
```

**This differs from Svelte:** in a component's own render it is `false`, although the component updates when the state it shows changes. Svelte gives `true` in the markup. In the body of a Server Component it is `false`.

## When not to use an effect

- **To compute a value from state.** Use [`$derived`](derived.md). An effect that copies state into other state renders twice and can get out of step.
- **To respond to something the user did.** Put the code in the event handler.
- **To reset state when a prop changes.** Give the component a `key`.

## Rules

- In a component or hook, `$effect` and `$effect.pre` are statements at the top level of the function.
- Inside another effect or `$effect.root` they can be anywhere, and stop with their parent.
- At module level they must be inside `$effect.root`.

## Differences from Svelte

- A re-run in a component costs one render of it: React runs the effect after that render.
- `$effect.pre` runs after the DOM has changed.
- Under `$effect.root`, effects run synchronously.
- `$effect.tracking()` is `false` while a component renders.
