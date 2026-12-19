# What are runes?

This page uses React, where the most differs. For Vue and Angular see [React, Vue and Angular](frameworks.md): the runes mean the same, but state is live everywhere and there is no render snapshot.

A rune is a function whose name starts with `$` and that tells the compiler something about your code. `$state` says "this variable is state", `$derived` says "this value follows from state", `$effect` says "run this when state changes".

```tsx file=counter.tsx
import { $derived, $state } from '@re-runes/react';

export function Counter() {
  let count = $state(0);
  const double = $derived(count * 2);

  return (
    <button onClick={() => count++}>
      {count} doubled is {double}
    </button>
  );
}
```

There is no setter and no dependency array. You read the variable and you assign to it, and the component renders again.

## How it works

The bundler plugin rewrites each file that uses runes into ordinary React hooks, before anything else (React Compiler included) sees the code. So a rune is not a function that runs: if a file reaches the browser without being rewritten, calling a rune throws and says how to set up the plugin.

Runes are imported, not globals as in Svelte:

```ts
import { $derived, $effect, $state } from '@re-runes/react';
```

For TypeScript they are identity functions, so `let count = $state(0)` is a `number`. No editor plugin is needed.

## Where they work

| Place | What you can use |
|---|---|
| A function component or custom hook | all runes |
| A `*.rune.ts` or `*.rune.js` file (also `.tsx`, `.jsx`) | all runes, outside components too |
| A class declared at the top level of a rune file | `$state` and `$derived` as fields |
| Anywhere else | nothing: it is a compile error |

In a component or hook, runes follow the rules of hooks. Each one is a statement at the top level of the function: not in a condition, a loop or a nested function, and not after a `return`.

## The one thing that differs most

While a component renders, state it reads is a **read-only snapshot**. React needs this to see what changed. In event handlers and effects, state is live and you mutate it directly.

The consequence: do not keep a piece of state in a variable during render and write to it later.

```tsx file=todos.tsx
import { $state } from '@re-runes/react';

export function Todos() {
  const todos = $state([{ title: 'Write', done: false }]);

  return (
    <ul>
      {todos.map((todo, index) => (
        <li key={todo.title}>
          {/* `todo` is from render, so write through `todos`. */}
          <input type="checkbox" checked={todo.done} onChange={() => (todos[index]!.done = !todo.done)} />
          {todo.title}
        </li>
      ))}
    </ul>
  );
}
```

`todo.done = true` in that handler would throw an error that says so. [Classes](state.md#classes) do not have this limit.

## All the runes

| Rune | What it does | Page |
|---|---|---|
| `$state(value)` | deeply reactive state | [`$state`](state.md) |
| `$state.raw(value)` | state that changes only by assignment | [`$state.raw`](state.md#stateraw) |
| `$state.snapshot(value)` | a plain copy of state | [`$state.snapshot`](state.md#statesnapshot) |
| `$derived(expression)` | a value computed from state | [`$derived`](derived.md) |
| `$derived.by(fn)` | the same, computed by a function | [`$derived.by`](derived.md#derivedby) |
| `$effect(fn)` | a side effect after the screen updates | [`$effect`](effect.md) |
| `$effect.pre(fn)` | the same, before the browser paints | [`$effect.pre`](effect.md#effectpre) |
| `$effect.root(fn)` | effects outside a component | [`$effect.root`](effect.md#effectroot) |
| `$effect.tracking()` | whether reads here are followed | [`$effect.tracking`](effect.md#effecttracking) |
| `$inspect(…)` | logs values when they change, in development | [`$inspect`](inspect.md) |
| `$props`, `$bindable`, `$host` | not provided: React has its own | [what to write instead](props-bindable-host.md) |

Besides runes, `@re-runes/react` exports [`useFactory`](use-factory.md), [`createContextStore`](server-components.md#a-store-per-request) and [`untrack`](effect.md#untrack).
