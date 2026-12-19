# Coming from Svelte

The runes are the same ideas with the same names. React is a different machine underneath, and that shows in the places below.

## Setup

| Svelte | re-runes |
|---|---|
| runes are globals | imported: `import { $state } from '@re-runes/react'` |
| `.svelte` components | `.tsx` or `.jsx` files, under any name |
| `.svelte.ts` modules | `.rune.ts` modules |

## Differences that can bite

**State is read-only during render.** In Svelte, `todo.done = true` in a handler inside `{#each}` is normal. Here `todo` came from render and is a frozen snapshot, so that throws. Write through the state, or use a [class](state.md#classes):

```tsx file=each.tsx
import { $state } from '@re-runes/react';

export function Todos() {
  const todos = $state([{ title: 'Write', done: false }]);

  return (
    <ul>
      {todos.map((todo, index) => (
        <li key={todo.title} onClick={() => (todos[index]!.done = !todo.done)}>
          {todo.done ? <s>{todo.title}</s> : todo.title}
        </li>
      ))}
    </ul>
  );
}
```

**There is no `bind:`.** Give an input a `value` and an `onChange`:

```tsx file=bind.tsx
import { $state } from '@re-runes/react';

export function Name() {
  let name = $state('');
  return <input value={name} onChange={(event) => (name = event.target.value)} />;
}
```

**Components render again as a whole.** There are no fine-grained DOM updates. The component function runs on each change, so plain `const`s in it are computed again.

**Runes follow the rules of hooks** in a component: top level only, not after a `return`.

## Smaller differences

| Topic | re-runes |
|---|---|
| `$props`, `$bindable`, `$host` | [not provided](props-bindable-host.md): React has props and callbacks |
| destructuring `$state` or `$derived` | compile error |
| `$effect.pre` | runs after the DOM has changed, before paint |
| effects under `$effect.root` | run synchronously after each write |
| `$effect.tracking()` | `false` while a component renders |
| a cleanup function reading a `$derived` | the current value. In Svelte it is the value from before the effect ran again |
| `getAbortSignal()` from `svelte` | [the same name](effect.md#getabortsignal), from `@re-runes/react`. In a component's `$derived`, aborts synchronously when a prop it uses changes and after a microtask when the component unmounts |
| `$inspect.trace` | the same, in development and in the browser; it logs the name and value of what changed |
| `$inspect` | in a component, logs after the screen updates |
| `SvelteMap`, `SvelteSet`, … from `svelte/reactivity` | [`ReactiveMap`, `ReactiveSet`, …](reactivity.md) from `@re-runes/react/reactivity`. In a component, wrap in `$state` |
| `MediaQuery`, `createSubscriber`, `svelte/reactivity/window` | [the same names](reactivity.md#values-from-the-browser), from `@re-runes/react/reactivity` and `@re-runes/react/reactivity/window`. While hydrating they give the server's value |
| `$state.snapshot` of a class instance | keeps its rune fields |
| `$derived` field of a class | reads only its own instance |
| stores | not needed |

## What is the same

`$state` and its deep proxies, `$state.raw`, `$derived` and `$derived.by`, effects with cleanup that track what they read, `$effect.root`, `untrack`, runes in class fields, and the rule that reassigned or derived values cannot be exported as they are.
