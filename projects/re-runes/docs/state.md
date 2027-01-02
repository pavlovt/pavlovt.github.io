# `$state`

`$state` declares state. Read it like any variable and assign to it like any variable.

```tsx file=counter.tsx
import { $state } from '@re-runes/react';

export function Counter() {
  let count = $state(0);

  return (
    <div>
      <button onClick={() => count++}>{count}</button>
      <button onClick={() => (count = 0)}>Reset</button>
    </div>
  );
}
```

Declare it with `let` if you assign to it, and with `const` if you only change what is inside it. Assigning a value that is the same as before (`Object.is`) does nothing.

Without an initial value, the state starts as `undefined`:

```tsx file=empty.tsx
import { $state } from '@re-runes/react';

export function Picker() {
  let chosen = $state<string>();
  return <button onClick={() => (chosen = 'blue')}>{chosen ?? 'nothing yet'}</button>;
}
```

As with `useState`, the initial value is used once per component. A call in it, such as `$state(readList())`, is made only that first time. A call to a hook, such as `$state(useDefault())`, is made on every render, as hooks must be.

## Deep state

Plain objects and arrays become deeply reactive. Change them the ordinary way.

```tsx file=basket.tsx
import { $state } from '@re-runes/react';

export function Basket() {
  const basket = $state({ items: ['apple'], note: { text: '' } });

  return (
    <div>
      <button onClick={() => basket.items.push('pear')}>Add a pear</button>
      <button onClick={() => basket.items.splice(0, 1)}>Remove the first</button>
      <input value={basket.note.text} onChange={(event) => (basket.note.text = event.target.value)} />
      <p>{basket.items.join(', ')}</p>
    </div>
  );
}
```

`$state` makes its own copy of the object you give it. Changing the original afterwards changes nothing on screen. A nested object or array is copied when it is first read, so do not change the object after you have given it: what was not read yet would take the change, and nothing would be told.

An object that is held in two places of what you give it stays one object in the state: after `$state({ a: shared, b: shared })`, `state.a === state.b`, and a change through one shows through the other. A cycle, an object that holds itself, works the same way.

### The copy is another object

So `===` between what you put in and what the state holds is false, and `includes` and `indexOf` do not find the original:

```ts file=copies.rune.ts
import { $state } from '@re-runes/react';

export const list = $state({ items: [] as { id: number }[] });

export function addAndFind() {
  const item = { id: 1 };
  list.items.push(item);
  return [list.items[0] === item, list.items.includes(item), list.items[0] === list.items[0]]; // false, false, true
}
```

Compare by an `id`, or take the object from the state first (`const item = list.items[0]`) and go on with that one. What a component reads while it renders is a snapshot, which is another object again: compare it by `id` too. Who comes from Zustand or Redux, where the object you put in is the one you get out, meets this first. `$state.raw` keeps the object itself.

Only plain objects and arrays are deep. These are kept as they are, and changing them inside notifies nobody:

- instances of classes without runes (see [Classes](#classes));
- `Map`, `Set`, `Date`, `URL` and other built-ins. Use the [reactive versions](reactivity.md).

### State is read-only while rendering

What a component reads during render is a frozen snapshot. A part that did not change keeps its identity, so `memo` and React Compiler skip it. Writing to a snapshot throws.

```tsx file=snapshots.tsx
import { $state } from '@re-runes/react';

export function Cart() {
  const cart = $state({ items: [] as string[] });
  const items = cart.items; // a snapshot, taken during render

  return (
    <div>
      {/* Throws: `items.push('plum')` would change the snapshot. */}
      <button onClick={() => cart.items.push('plum')}>Add</button>
      <p>{items.length}</p>
    </div>
  );
}
```

In handlers and effects, write through the state variable (`cart.items.push(…)`), by index or key for a part of a list (`todos[index]!.done = true`), or use a [class](#classes), whose instances stay writable.

For the same reason `todo === other` can be false when `todo` came from render: compare an id instead. `todos.indexOf(todo)`, `todos.includes(todo)` and the keys of a reactive `Map` or `Set` know what a value from render stands for, and find it.

## `$state.raw`

`$state.raw` is not deep. Only assigning a new value counts. Use it for large data that you replace rather than change, or for objects that must stay exactly as they are.

```tsx file=raw.tsx
import { $state } from '@re-runes/react';

export function Table() {
  let rows = $state.raw<number[]>([]);

  // `rows.push(1)` would change the array without updating the screen.
  return <button onClick={() => (rows = [...rows, rows.length])}>{rows.length} rows</button>;
}
```

### When the data is large

Deep state has a price at the first read: each object that is read gets a proxy, and a snapshot for the render. Later reads of what has not changed use these again. In an app that was moved to re-runes, the first render of a tree of 5,000 nodes took 91 ms from `$state` and 7 ms from `$state.raw`. In another, a list of 10,000 rows mounted in 208 ms and 15 ms.

What deep state gives in return is small updates: one changed row renders the components that read that row. So use `$state` for what is edited in place, up to a few thousand objects on the screen at once, and `$state.raw` for what arrives whole and is replaced whole, such as an answer of a server or the rows of a report.

## `$state.snapshot`

State is made of proxies. `$state.snapshot` gives a plain, deep copy, for code that should not see them: `structuredClone`, a Server Action, a library that stores what you pass it, or `console.log`.

```tsx file=save.tsx
import { $state } from '@re-runes/react';

export function Draft() {
  const draft = $state({ title: 'Hello', tags: ['new'] });

  const save = () => localStorage.setItem('draft', JSON.stringify($state.snapshot(draft)));

  return <button onClick={save}>Save {draft.title}</button>;
}
```

For an instance of a class with runes, the snapshot is what its `toJSON` returns. Without a `toJSON`, it is a plain object of its public rune fields and own properties.

The copy is deep and shares nothing with the state: a `Date`, a `RegExp`, a `Map`, a `Set` or a typed array inside it is copied too, so changing the snapshot never changes the state. Cycles are kept, and a `toJSON` that returns the value itself or a cycle does not loop.

## Passing state into functions

A function gets the value, not the variable. A number stays the number it was:

```ts file=report.ts
export function report(count: number) {
  setTimeout(() => console.log(count), 1000);
}
```

To let a function see later changes, pass an object that is state, or a function that reads the variable:

```tsx file=live.tsx
import { $state } from '@re-runes/react';

function later(read: () => number) {
  setTimeout(() => console.log(read()), 1000);
}

export function Live() {
  let count = $state(0);
  return <button onClick={() => (count++, later(() => count))}>{count}</button>;
}
```

### Destructuring

Destructuring copies the value at that moment, as in plain JavaScript, so the copies are not state. `const { a } = $state(…)` is a compile error: declare the object and read its properties.

## Sharing state across modules

State declared at module level belongs in a file named `*.rune.ts` or `*.rune.js`. Every component that imports it shares it.

```ts file=session.rune.ts
import { $state } from '@re-runes/react';

export const session = $state({ user: '', visits: 0 });

export function logIn(user: string) {
  session.user = user;
  session.visits++;
}
```

```tsx file=header.tsx
import { logIn, session } from './session.rune';

export function Header() {
  return <button onClick={() => logIn('ada')}>{session.user || 'Log in'}</button>;
}
```

You cannot export a variable that is assigned to, because the importer would only get a copy. Put it in an object:

```ts file=wrong-export.rune.ts error="so it cannot be exported"
import { $state } from '@re-runes/react';

export let count = $state(0);

export const increment = () => count++;
```

[Shared modules](shared-modules.md) covers the rest.

## Classes

`$state`, `$state.raw`, `$derived` and `$derived.by` can be class fields, or be assigned by a top-level statement of the constructor. The class is declared at the top level of a rune file. [Classes](classes.md) covers them in depth, and how to build an app's state from them.

```ts file=todo.rune.ts
import { $derived, $state } from '@re-runes/react';

export class Todo {
  done = $state(false);
  text: string;
  label = $derived.by(() => (this.done ? `${this.text} (done)` : this.text));

  constructor(text: string) {
    this.text = $state(text);
  }

  toggle() {
    this.done = !this.done;
  }
}
```

```tsx file=todo-list.tsx
import { useFactory, $state } from '@re-runes/react';
import { Todo } from './todo.rune';

export function TodoList() {
  // A call in `$state` is made once, so these two are made once.
  const todos = $state([new Todo('write'), new Todo('test')]);

  return (
    <ul>
      {todos.map((todo) => (
        <li key={todo.text} onClick={() => todo.toggle()}>
          {todo.label}
        </li>
      ))}
    </ul>
  );
}

export function Single() {
  const todo = useFactory(() => new Todo('one'));
  return <button onClick={() => todo.toggle()}>{todo.label}</button>;
}
```

- An instance read during render is not a frozen copy: methods and assignments work on it, so `todo.toggle()` in a handler is fine. (Assigning a field inside a component, `todo.done = true`, also works, but makes React Compiler skip that component.)
- `new Todo()` directly in a component body throws in development, because it would make new state on every render. Use `useFactory`, or `$state(new Todo())`.
- Pass methods as `() => todo.toggle()`, not `todo.toggle`, which would lose `this`.
- A `$derived` field can only read its own instance. Reading module state there is a compile error, because a component showing the object would not hear of the change.
- TypeScript rejects `label = $derived(this.text)` when only the constructor assigns `text` (error 2729). Use `$derived.by(() => this.text)`.
- `JSON.stringify` leaves out rune fields: use `$state.snapshot`, or give the class a `toJSON`.
- Plain fields of an instance are not state.
- Runes cannot be static, computed-name, decorated or `accessor` fields.

## When not to use `$state`

- A value that follows from other state or props: use [`$derived`](derived.md).
- A value that never changes: a plain `const`.
- A value that should not update the screen, such as a timer id or a DOM node: `useRef`.

## Differences from Svelte

- During render, state is a read-only snapshot.
- `$state` and `$derived` cannot be destructured.
- A component renders again as a whole; there are no fine-grained DOM updates.
- The reactive `Map`, `Set`, `Date` and `URL` are named [`ReactiveMap` and so on](reactivity.md).
