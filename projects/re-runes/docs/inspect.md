# `$inspect`

`$inspect` is for finding out what your state does while you develop. It logs the values you give it, and logs them again when anything in them changes.

```tsx file=log.tsx
import { $inspect, $state } from '@re-runes/react';

export function Form() {
  const form = $state({ name: '', tags: [] as string[] });

  $inspect(form);

  return <input value={form.name} onChange={(event) => (form.name = event.target.value)} />;
}
```

The console shows `init` and the value when the component mounts, then `update` and the new value after each change. The values are plain copies, as from [`$state.snapshot`](state.md#statesnapshot), so what you see in the console is what was there at that moment.

In production builds it does nothing, and its arguments are not even evaluated. It does nothing on the server either.

## `.with`

`$inspect(...).with(fn)` calls your function instead of `console.log`, with `'init'` or `'update'` followed by the values.

```ts file=cart.rune.ts
import { $inspect, $state } from '@re-runes/react';

export const cart = $state({ items: [] as string[] });

$inspect(cart.items).with((type, items) => {
  if (type === 'update') console.log(items.length, 'items now');
});

// Where was it changed from?
$inspect(cart).with(console.trace);
```

## Where it can be, and when it logs

| Where | When it logs |
| --- | --- |
| In a component or custom hook | after the screen has updated, as [`$effect`](effect.md) does |
| At module level in a rune file | right after each write |
| In a factory, `$effect` or `$effect.root` | as an effect created there would run, and it stops with it |

To find the code that changes a value, put `$inspect(...).with(console.trace)` **in the rune file**: there it runs during the write, so the trace shows who wrote. In a component it runs later, and the trace does not.

A component that inspects state which it does not show renders once more when that state changes, as it would for an `$effect`.

## `$inspect.trace`

As the first statement of a function given to `$effect`, `$effect.pre` or `$derived.by`, `$inspect.trace()` logs why that function runs: "first run", then, in a collapsed group, the name and the current value of each piece of state that changed since the last run.

```tsx file=trace.tsx
import { $effect, $inspect, $state } from '@re-runes/react';

export function Search() {
  let query = $state('');
  $effect(() => {
    $inspect.trace('search');
    document.title = query;
  });
  return <input value={query} onChange={(e) => (query = e.target.value)} />;
}
```

It takes an optional label; without one, it is labelled with the rune or the function's name and its line. Elsewhere in a function it is a compile error. Like `$inspect`, it does nothing in production or on the server.

## Redux DevTools

`devtools(state, { name })` from `@re-runes/react/devtools` shows state in the [Redux DevTools](https://github.com/reduxjs/redux-devtools) browser extension: each change is listed with a snapshot of the state, and jumping to an earlier entry sets the state back to it.

```ts file=cart-devtools.rune.ts
import { $state } from '@re-runes/react';
import { devtools } from '@re-runes/react/devtools';

export const cart = $state({ items: [] as string[], owner: 'ann' });

devtools(cart, { name: 'cart' });
```

- **What to pass:** an object or array made by `$state`, or an instance of a class with rune fields. Call it where the state is made, in a `*.rune` file. It returns a function that disconnects.
- **What is listed:** one entry after each change, named by the keys of the object that changed (`update items, owner`), or `update` for an array. Changes made together are one entry. The state shown is `$state.snapshot` of it, so it is plain data.
- **Time travel:** jumping to an entry, `Rollback` and `Reset` set the state in place, so every component and effect that reads it updates, and the jump is not listed as a change. `Commit` makes the current state the new starting point. Importing a state and replaying actions are not supported: the entries are descriptions of changes, not actions that can be dispatched.
- **Only in development.** It does nothing in a production build, on the server, or when the extension is not installed. The state is not changed by anything else the extension can do.
- **Primitives:** a `$state` number or string is copied when passed, so it cannot be shown. Keep it in an object.
### Using it

1. **Install the extension.** Redux DevTools is in the extension store of Chrome, Edge and Firefox (see its [repository](https://github.com/reduxjs/redux-devtools)). Install it once; nothing else is needed in the project.
2. **Call `devtools`** where the state is made, as above, and run the app in development (`vite` or `next dev`).
3. **Open the page, then your browser's developer tools, and the Redux tab.** The extension lists each connection by the `name` you gave it, so pick `cart` there. Its first entry is the state when `devtools` was called. Each change you make in the page adds an entry, and the state shown is that entry's snapshot.
4. **Click an entry to go back to it.** The state is set to that snapshot, and everything that reads it, components and effects, updates. Click the last entry to return. `Reset` goes back to the first entry, and `Rollback` to the last `Commit` (or the first entry).

A class instance is passed the same way. Its rune fields are shown, and a jump writes them back through their setters:

```ts file=todo-devtools.rune.ts
import { $state } from '@re-runes/react';
import { devtools } from '@re-runes/react/devtools';

class Todo {
  done = $state(false);
  text = $state('milk');
}

export const todo = new Todo();

devtools(todo, { name: 'todo' });
```

- **Several stores:** call `devtools` once for each, with a different `name`. Each is its own instance in the extension, with its own list of entries.
- **Next.js:** call it in the `'use client'` file, or a `*.rune` file that one imports, that makes the state. On the server it does nothing, so the same file is safe to render there; in the browser it connects when the module loads.
- **Without the extension, and in production,** the call does nothing, so it can stay in the code.
- **Tried so far:** the connection, the entries and the messages for jumps, rollback, reset and commit are tested against a stub of the extension. With the real extension, the entries are listed, a jump made by clicking an entry in its panel sets the state back, and `Commit` clears the list. If something does not do what step 4 says, please [open an issue](https://github.com/pavlovt/re-runes/issues).
