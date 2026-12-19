# Coming from Valtio or MobX

All three let you mutate state and have React follow. re-runes differs in being a compiler plugin: there is no hook to read state and no wrapper around components.

## From Valtio

| Valtio | re-runes |
|---|---|
| `proxy({ … })` | `$state({ … })` in a `.rune.ts` file |
| `useSnapshot(state)` | nothing: reading in a component is enough |
| mutate the proxy, read the snapshot | the same: handlers get live state, render gets a snapshot |
| `proxyMap`, `proxySet` | [`ReactiveMap`, `ReactiveSet`](reactivity.md) |
| `subscribe(state, fn)` | `$effect` inside `$effect.root` |
| `ref(value)` | `$state.raw` |
| `snapshot(state)` | `$state.snapshot(state)` |
| derived getters | getters, or `$derived` |

```ts file=store.rune.ts
import { $effect, $state } from '@re-runes/react';

export const store = $state({
  items: [] as string[],
  get count(): number {
    return this.items.length;
  },
});

// In place of subscribe.
export const unsubscribe = $effect.root(() => {
  $effect(() => console.log(store.count));
});
```

```tsx file=component.tsx
import { store } from './store.rune';

export function Items() {
  // In place of useSnapshot: nothing.
  return <button onClick={() => store.items.push('item')}>{store.count}</button>;
}
```

The difference to watch: with Valtio you write to `state` and read from `snap`, two names. Here there is one name, and what it gives depends on whether the component is rendering. A value you keep from render is a snapshot, so write through the name, not through the kept value.

## From MobX

| MobX | re-runes |
|---|---|
| `observable`, `makeAutoObservable` | `$state`, also as class fields |
| `computed` | `$derived`, or a getter |
| `action` | plain functions: there is nothing to mark |
| `observer(Component)` | nothing |
| `autorun` | `$effect` inside `$effect.root` |
| `reaction` | a few lines: [Recipes](recipes.md#run-something-when-a-value-changes) |
| `toJS` | `$state.snapshot` |

```ts file=todo.rune.ts
import { $derived, $state } from '@re-runes/react';

export class Todos {
  items = $state<{ title: string; done: boolean }[]>([]);
  open = $derived(this.items.filter((item) => !item.done).length);

  add(title: string) {
    this.items.push({ title, done: false });
  }
}

export const todos = new Todos();
```

```tsx file=open.tsx
import { todos } from './todo.rune';

export function Open() {
  return <button onClick={() => todos.add('new')}>{todos.open} open</button>;
}
```

Differences to watch:

- Fields are state only where you write `$state` or `$derived`. Other fields are not tracked.
- Writes are not batched by an `action`. React batches renders anyway, but an effect under `$effect.root` runs after each write.
- MobX `observer` components must be kept out of React Compiler, with `"use no memo"` (which `mobx-react-plugin` adds), or they can show stale data. re-runes components are compiled and memoized like any other.
