# `$derived`

`$derived` declares a value computed from state, props or other values. It is always up to date, and there is no dependency array.

```tsx file=basics.tsx
import { $derived, $state } from '@re-runes/react';

export function Price({ unit }: { unit: number }) {
  let quantity = $state(1);
  const total = $derived(unit * quantity);

  return (
    <button onClick={() => quantity++}>
      {quantity} for {total}
    </button>
  );
}
```

The expression must not change anything. To react to a change by doing something, see [`$effect`](effect.md).

Declare the state first: a `$derived` above the `$state` it reads throws, as any use of a variable before its `let` does.

## `$derived.by`

When one expression is not enough, give a function.

```tsx file=by.tsx
import { $derived, $state } from '@re-runes/react';

export function Total() {
  const lines = $state([{ price: 2 }, { price: 3 }]);
  const total = $derived.by(() => {
    let sum = 0;
    for (const line of lines) sum += line.price;
    return sum;
  });

  return <button onClick={() => lines.push({ price: 1 })}>{total}</button>;
}
```

`$derived(expression)` is short for `$derived.by(() => expression)`.

## How dependencies are tracked

Whatever state is read while the value is computed is a dependency. This is decided each time it runs, so a branch not taken is not watched:

```ts file=tracking.rune.ts
import { $derived, $state } from '@re-runes/react';

const settings = $state({ metric: true, km: 10, miles: 6 });
const distance = $derived(settings.metric ? settings.km : settings.miles);

export const trip = {
  get distance() {
    return distance;
  },
};
```

While `metric` is true, changing `miles` recomputes nothing. To read state without depending on it, use [`untrack`](effect.md#untrack).

## When updates happen

A derived value is computed when it is read, not when its dependencies change, and is remembered until they do. Reading it right after a write gives the new value:

```tsx file=propagation.tsx
import { $derived, $state } from '@re-runes/react';

export function Doubler() {
  let count = $state(1);
  const double = $derived(count * 2);

  return (
    <button
      onClick={() => {
        count++;
        console.log(double); // 4 on the first click
      }}
    >
      {double}
    </button>
  );
}
```

If the new result is the same as the old one (`Object.is`), nothing that depends on it runs again. An effect that reads `even = $derived(count % 2 === 0)` does not run when `count` goes from 2 to 4.

In a component, a render for another reason does not compute it again, with or without React Compiler. One that uses a value declared below it is the exception: it is computed on every render.

## Destructuring

`const { a, b } = $derived(…)` is a compile error. Derive each value, or derive the object and read its properties:

```tsx file=destructuring.tsx
import { $derived, $state } from '@re-runes/react';

export function Name() {
  const person = $state({ full: 'Ada Lovelace' });
  const parts = $derived(person.full.split(' '));
  const first = $derived(parts[0]);

  return <p>{first}</p>;
}
```

## Sharing derived values

A `$derived` cannot be exported, because an importer could not tell that it has to read it. Export an object with a getter:

```ts file=cart.rune.ts
import { $derived, $state } from '@re-runes/react';

export const cart = $state({ items: [{ price: 5 }] });

const total = $derived(cart.items.reduce((sum, item) => sum + item.price, 0));

export const totals = {
  get total() {
    return total;
  },
};
```

```tsx file=total.tsx
import { totals } from './cart.rune';

export function Total() {
  return <p>{totals.total}</p>;
}
```

A getter inside an exported `$state` object works too, and so does a plain function: `{getTotal()}` updates. See [Shared modules](shared-modules.md#what-a-component-can-read).

## Overriding a derived value

A `$derived` declared with `let` can be assigned, as in Svelte. The value you give it stays until something it is computed from changes; then it is computed again. This suits showing the result of an action before the server has confirmed it:

```tsx file=override.tsx
import { $derived } from '@re-runes/react';

declare function like(): Promise<void>;

export function Like({ saved }: { saved: number }) {
  let likes = $derived(saved);

  async function add() {
    likes++; // shown at once
    try {
      await like(); // the parent then passes a new `saved`
    } catch {
      likes--;
    }
  }

  return <button onClick={add}>{likes}</button>;
}
```

- "Computed from" means the state it reads and, in a component, the props and other values it uses. Only what it really read counts: with `let draft = $derived(todo.title)` or `$derived(search.label())`, a change of another field of `todo` or `search` leaves what was typed in `draft` alone, and another `todo` or `search` resets it, also one with the same title.
- A plain object, such as the answer of a request, is told by the value that was read of it: with `$derived(product.name)`, another product with the same name does not reset it. Give the component a `key` (`<Edit key={product.id} … />`) if each product needs a draft of its own. When the object as a whole is used (`$derived(label(product))`), a parent that passes a new one on every render resets it every time. One that the component builds itself, such as a sorted copy, resets it only when what is in it changes.
- `current`, `loading` and `error` of a [`resource`](resource.md) change together. Put a `$derived` of the data in between, or a refetch resets the draft: `const name = $derived(user.current?.name); let draft = $derived(name);`.
- In React, an object of a `$state` list that was read while rendering, and that the expression uses only through a function or another `$derived` of the component (`const label = () => describe(todo); let draft = $derived(label())`), counts as a whole: any change inside it resets the draft. Use it in the expression itself: `$derived(describe(todo))`.
- Declare it with `const` to rule out assignment.
- What you assign is kept as it is. Like the computed value, it is not made deeply reactive.
- A `$derived` field of a class can be assigned too.
- In a component, declare it below the values it uses.

## When not to use `$derived`

- For something that does work outside your program, such as a request: use `$effect` or an event handler.
- For something cheap that only render needs, a plain `const` is as good.

## Differences from Svelte

- It cannot be destructured.
- A `$derived` field of a class can only read its own instance.
