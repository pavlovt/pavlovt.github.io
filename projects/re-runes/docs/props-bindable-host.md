# `$props`, `$bindable`, `$host`

re-runes does not provide these. Svelte needs them for its own component model; React already has one.

## Instead of `$props`

Props are the function's argument. Defaults and rest props are ordinary JavaScript.

```tsx file=button.tsx
import { $derived } from '@re-runes/react';
import type { ButtonHTMLAttributes } from 'react';

export function Button({ label = 'OK', ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & { label?: string }) {
  const shout = $derived(label.toUpperCase());
  return <button {...rest}>{shout}</button>;
}
```

A `$derived` or `$effect` that uses a prop follows it.

To start state from a prop, pass it to `$state`. As with `useState`, later changes to the prop are ignored:

```tsx file=initial.tsx
import { $state } from '@re-runes/react';

export function Editor({ initialTitle }: { initialTitle: string }) {
  let title = $state(initialTitle);
  return <input value={title} onChange={(event) => (title = event.target.value)} />;
}
```

## Instead of `$bindable`

React data flows one way. Pass the value down and a callback up:

```tsx file=binding.tsx
import { $state } from '@re-runes/react';

function NameField({ value, onChange }: { value: string; onChange: (value: string) => void }) {
  return <input value={value} onChange={(event) => onChange(event.target.value)} />;
}

export function Form() {
  let name = $state('');
  return (
    <div>
      <NameField value={name} onChange={(next) => (name = next)} />
      <p>{name}</p>
    </div>
  );
}
```

A child cannot write to a state object it got as a prop: it receives the snapshot the parent read during render, and writing to it throws. Pass a callback, pass an [instance of a class](state.md#classes) and call a method on it, or keep the state in a [shared module](shared-modules.md) that both import. Inputs and whole forms are in [Forms and inputs](forms.md).

## Instead of `$host`

`$host` is for Svelte components compiled to custom elements. In React, use a `ref` to reach an element, and callback props to send events up.
