# React Compiler

re-runes works with React Compiler. The compiler memoizes what components compute; the snapshots that components read during render are what tells it that something changed.

## Next.js

Turn it on as usual. `withReRunes` already runs before it.

```powershell
npm install -D babel-plugin-react-compiler
```

```ts file=next.config.ts
import type { NextConfig } from 'next';
import { withReRunes } from '@re-runes/react/next';

const nextConfig: NextConfig = { reactCompiler: true };

export default withReRunes(nextConfig);
```

## Vite

```powershell
npm install -D @rolldown/plugin-babel @babel/core babel-plugin-react-compiler
```

`reRunes()` comes first, so that the compiler sees what it wrote:

```ts file=vite.config.ts
import babel from '@rolldown/plugin-babel';
import react, { reactCompilerPreset } from '@vitejs/plugin-react';
import reRunes from '@re-runes/react/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [reRunes(), react(), babel({ presets: [reactCompilerPreset()] })],
});
```

## What makes the compiler skip a component

React Compiler leaves a component alone when it breaks one of React's rules. The component still works; it is only not memoized. With runes, these two do it:

- assigning a property of what a hook or factory returned, inside the component (`counter.count++`);
- assigning a field of a class instance inside the component (`todo.done = true`).

Calling a method does not:

```ts file=counter.rune.ts
import { $state } from '@re-runes/react';

export function createCounter() {
  let count = $state(0);
  return {
    get count() {
      return count;
    },
    increment() {
      count++;
    },
  };
}
```

```tsx file=counter.tsx
import { useFactory } from '@re-runes/react';
import { createCounter } from './counter.rune';

export function Counter() {
  const counter = useFactory(createCounter);
  return <button onClick={() => counter.increment()}>{counter.count}</button>;
}
```

## What re-renders

A component renders again when state it declares or reads changes. For shared state the unit is a top-level key of the exported object or class instance: a component that reads only `cart.owner` does not render again when `cart.items` changes. It follows all of the object when it passes it on, spreads or iterates it, reads a key that is not written out (`cart[key]`), or reads a getter, a method or a `$derived` field, which may use any key. Arrays and reactive built-ins are followed whole. Reads in `on…` handlers do not count, and an import that only they use is not read in the render at all. The name decides: a prop called `onFormat` whose function the child calls while it renders is taken for an event handler too, so give such a prop another name (or one that starts with `onRender`). A `memo` child that gets a part of it which did not change is skipped, because an unchanged part keeps its identity.

```tsx file=rows.tsx
import { memo } from 'react';
import { $state } from '@re-runes/react';

const Row = memo(function Row({ todo }: { todo: { title: string } }) {
  return <li>{todo.title}</li>;
});

export function List() {
  const todos = $state([{ title: 'Write' }, { title: 'Test' }]);

  return (
    <ul onClick={() => (todos[0]!.title += '!')}>
      {todos.map((todo, index) => (
        <Row key={index} todo={todo} />
      ))}
    </ul>
  );
}
```

Clicking renders `List` and the first `Row`, not the second.
