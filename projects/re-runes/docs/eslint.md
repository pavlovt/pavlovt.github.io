# ESLint plugin

The compiler reads one file at a time and knows nothing of types, so some mistakes only show up when the code runs, or not at all. `@re-runes/react/eslint` points at the common ones while you write.

## Setup

It needs ESLint's flat config. In `eslint.config.js`:

```js file=eslint.config.js
import reRunes from '@re-runes/react/eslint';

export default [reRunes.configs.recommended];
```

For TypeScript files, add it after the configuration that parses them, such as the one of `typescript-eslint` or of `eslint-config-next`. The plugin brings no parser.

## Rules

The samples below use this rune file:

```ts file=shop.rune.ts
import { $state } from '@re-runes/react';

export const cart = $state({ prices: [] as number[] });

export function getTotal() {
  return cart.prices.reduce((sum, price) => sum + price, 0);
}

export function createCounter() {
  let count = $state(0);
  return {
    get count() {
      return count;
    },
  };
}
```

### `re-runes/no-factory-in-render` (error)

A factory or class of shared state, called while a component renders, makes new state on every render.

```tsx file=factory.tsx
import { useFactory } from '@re-runes/react';
import { createCounter } from './shop.rune';

export function Counter() {
  const wrong = createCounter(); // reported
  const right = useFactory(createCounter); // fine
  return <p>{wrong.count + right.count}</p>;
}
```

It looks at `new` of anything imported from a rune file, `@re-runes/react/reactivity` or `@re-runes/react/query`, and at calls of imported functions named `create…` or `make…`, of `persisted`, `searchParam`, `entryState` and `resource`, and of `createContextStore` from `@re-runes/react`. Calls through a namespace import (`import * as store from './shop.rune'`) count too. It sees only the imports of the file it reads, so a factory that a barrel file re-exports is not reported. Route handlers (`GET`, `POST` and the other HTTP methods that a Next.js route file exports) are not components, and are left alone.

### `re-runes/no-shared-call-in-render` (deprecated)

Components now update with what the functions they call read, so this rule reports nothing and is no longer in `recommended`. It stays so that configs that name it keep working.

### `re-runes/no-snapshot-mutation` (warning)

What a component takes out of state while rendering is a read-only snapshot, and writing to it throws.

```tsx file=todos.tsx
import { $state } from '@re-runes/react';

export function Todos() {
  const todos = $state([{ done: false }]);

  return (
    <ul>
      {todos.map((todo, i) => (
        <li key={i}>
          <button onClick={() => (todo.done = true) /* reported */}>wrong</button>
          <button onClick={() => (todos[i]!.done = true) /* fine */}>right</button>
        </li>
      ))}
    </ul>
  );
}
```

A copy made from a snapshot (`const copy = todo`, or the part `const tags = todo.tags`) is a snapshot as well, in the body or in a handler. A real copy (`{ ...todo }`) is not. It can be wrong about instances of classes with runes, which can be written to. It cannot know what a value is.

## What the rules do not see

They go by names within one file: state passed in as a prop, taken from a barrel file that is not named `*.rune`, or returned by your own hooks is not recognized.
