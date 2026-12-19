# Forms and inputs (React)

A form in React is a set of controlled inputs: each one shows a value from state and writes the typed value back. With runes the state is a plain variable, so the whole of it is one line per input:

```tsx file=greeting.tsx
import { $state } from '@re-runes/react';

export function Greeting() {
  let name = $state('');
  return (
    <label>
      Name
      <input value={name} onChange={(event) => (name = event.target.value)} />
      <output>Hello, {name || 'stranger'}</output>
    </label>
  );
}
```

There is no `useState` pair and no setter. The component renders again when `name` changes, as it does for a `useState`, and typing in the middle of the text keeps the caret where it was (the input is updated inside the event, which React needs).

Every sample on this page is run by the test suite, with and without React Compiler.

## A form in one object

Keep the fields of a form in one `$state` object. Checks are `$derived` values, so they are always in step with the fields, and the Submit button can follow them:

```tsx file=signup.tsx
import { $derived, $state } from '@re-runes/react';
import type { FormEvent } from 'react';

const initial = () => ({ name: '', email: '', plan: 'free', seats: 1, agree: false, notes: '' });

export function Signup({ onSubmit }: { onSubmit: (values: ReturnType<typeof initial>) => void }) {
  let form = $state(initial());
  // Which fields were visited: a message is not shown for a field nobody has touched yet.
  const touched = $state<Record<string, boolean>>({});

  const errors = $derived({
    name: form.name.trim() ? '' : 'Name is required',
    email: /^\S+@\S+\.\S+$/.test(form.email) ? '' : 'Enter an email address',
    agree: form.agree ? '' : 'Accept the terms',
  });
  const valid = $derived(Object.values(errors).every((message) => !message));

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!valid) return;
    // A plain copy, to send or to keep.
    onSubmit($state.snapshot(form));
    form = initial();
    for (const key of Object.keys(touched)) delete touched[key];
  }

  return (
    <form onSubmit={submit} onReset={() => (form = initial())}>
      <input aria-label="name" value={form.name} onChange={(event) => (form.name = event.target.value)} onBlur={() => (touched.name = true)} />
      {touched.name && errors.name && <p role="alert">{errors.name}</p>}

      <input aria-label="email" type="email" value={form.email} onChange={(event) => (form.email = event.target.value)} onBlur={() => (touched.email = true)} />
      {touched.email && errors.email && <p role="alert">{errors.email}</p>}

      <select aria-label="plan" value={form.plan} onChange={(event) => (form.plan = event.target.value)}>
        <option value="free">Free</option>
        <option value="team">Team</option>
      </select>

      <input aria-label="seats" type="number" min={1} value={form.seats} onChange={(event) => (form.seats = event.target.valueAsNumber || 1)} />

      <textarea aria-label="notes" value={form.notes} onChange={(event) => (form.notes = event.target.value)} />

      <label>
        <input type="checkbox" checked={form.agree} onChange={(event) => (form.agree = event.target.checked)} /> I agree
      </label>

      <button type="submit" disabled={!valid}>
        Sign up
      </button>
      <button type="reset">Clear</button>
    </form>
  );
}
```

What to notice:

- **One handler shape for every field.** `form.name = event.target.value` writes straight into the object. Nothing is copied and no spread is needed, as it is with `setForm({ ...form, name })`.
- **Reset is an assignment.** `form` is a `let`, so `form = initial()` puts the first values back. A `const` object cannot be assigned: for one, change the fields, or `Object.assign(form, initial())`.
- **`errors` and `valid` are not state.** They are derived, so there is no effect to keep them current and no moment when they are out of date.
- **`$state.snapshot(form)`** is the plain data to send. Do not send the state object itself.

### What each kind of input reads

| Input | Value | Handler |
|---|---|---|
| text, email, password, `textarea`, `select` | `value={x}` | `x = event.target.value` |
| checkbox | `checked={x}` | `x = event.target.checked` |
| number, range | `value={x}` | `x = event.target.valueAsNumber` (`NaN` when the box is empty: choose what that means) |
| radio | `checked={x === option}` | `x = option`, as below |
| file | not controlled | read `event.target.files` in the handler |

A group of radio buttons shares one value:

```tsx file=choice.tsx
import { $state } from '@re-runes/react';

export function Choice() {
  let color = $state('red');
  return (
    <fieldset>
      {['red', 'green'].map((option) => (
        <label key={option}>
          <input type="radio" name="color" value={option} checked={color === option} onChange={() => (color = option)} /> {option}
        </label>
      ))}
      <output>{color}</output>
    </fieldset>
  );
}
```

For a set of checkboxes, keep a `ReactiveSet` (see [Reactive built-ins](reactivity.md)) or an array of the chosen values, and call `.add`, `.delete` or `.push` in the handler.

## A field component

A field is an ordinary component. It takes the value and a callback, as React always asked. See [`$bindable`](props-bindable-host.md) for why there is no two-way prop:

```tsx file=field.tsx
import { $derived, $state } from '@re-runes/react';

export function TextField({ label, value, onChange, error }: { label: string; value: string; onChange: (value: string) => void; error?: string }) {
  return (
    <div>
      <label>
        {label}
        <input value={value} onChange={(event) => onChange(event.target.value)} aria-invalid={Boolean(error)} />
      </label>
      {error && <span role="alert">{error}</span>}
    </div>
  );
}

export function Profile() {
  const profile = $state({ first: '', last: '' });
  const full = $derived(`${profile.first} ${profile.last}`.trim());
  return (
    <div>
      <TextField label="First" value={profile.first} onChange={(value) => (profile.first = value)} />
      <TextField label="Last" value={profile.last} onChange={(value) => (profile.last = value)} error={profile.last ? undefined : 'Required'} />
      <output>{full}</output>
    </div>
  );
}
```

The parent writes `profile.last = value` in its own callback, so the field component stays free of runes and can be used anywhere.

## A form as a class

When a form has rules, or is shown in several places, make it a class. Its fields are runes and its checks are `$derived` fields:

```ts file=login.rune.ts
import { $derived, $state } from '@re-runes/react';

export class LoginForm {
  email = $state('');
  password = $state('');
  touched = $state(false);

  emailError = $derived(/^\S+@\S+\.\S+$/.test(this.email) ? '' : 'Enter an email address');
  passwordError = $derived(this.password.length >= 8 ? '' : 'At least 8 characters');
  valid = $derived(!this.emailError && !this.passwordError);

  /** A method, so that a component that got the form as a prop does not assign to it. */
  change(field: 'email' | 'password', value: string) {
    this[field] = value;
  }

  touch() {
    this.touched = true;
  }

  clear() {
    this.email = '';
    this.password = '';
    this.touched = false;
  }
}

// One for the whole app: any component can show or change it.
export const login = new LoginForm();
```

```tsx file=login.tsx
import { useFactory } from '@re-runes/react';
import { LoginForm, login } from './login.rune';

export function LoginFields({ form }: { form: LoginForm }) {
  return (
    <div>
      <input aria-label="email" value={form.email} onChange={(event) => form.change('email', event.target.value)} onBlur={() => form.touch()} />
      <input aria-label="password" type="password" value={form.password} onChange={(event) => form.change('password', event.target.value)} onBlur={() => form.touch()} />
      {form.touched && form.emailError && <p role="alert">{form.emailError}</p>}
      <button disabled={!form.valid}>Log in</button>
    </div>
  );
}

// The same form, kept for the whole app.
export function SharedLogin() {
  return (
    <div>
      <LoginFields form={login} />
      <button onClick={() => login.clear()}>Clear</button>
    </div>
  );
}

// Another component sees it as it changes.
export function Status() {
  return <output>{login.valid ? 'ready' : 'incomplete'}</output>;
}

// And one for each place that needs its own.
export function OwnLogin() {
  const form = useFactory(() => new LoginForm());
  return <LoginFields form={form} />;
}
```

`LoginFields` changes the form through methods. With [React Compiler](react-compiler.md), assigning a field of an object that came in as a prop (`form.email = …`) makes the compiler skip that component, so it is not memoized. A method call does not. Without the compiler either way works. A form that is made inside the component (a local `$state`, as in `Signup`) can be assigned freely.

See [Classes](classes.md) for the rules of class fields and for `useFactory`.

## Checks that wait: an effect

A check that needs the network does not belong in a `$derived`. Use an `$effect` that waits until typing stops and drops an answer that arrives late. The function it returns runs before the next run, so a new keystroke cancels the old timer:

```tsx file=username.tsx
import { $effect, $state } from '@re-runes/react';

export function Username({ taken }: { taken: (name: string) => Promise<boolean> }) {
  let name = $state('');
  let status = $state<'idle' | 'checking' | 'taken' | 'free'>('idle');

  $effect(() => {
    const value = name;
    if (!value) {
      status = 'idle';
      return;
    }
    status = 'checking';
    let current = true;
    const timer = setTimeout(async () => {
      const isTaken = await taken(value);
      if (current) status = isTaken ? 'taken' : 'free';
    }, 300);
    return () => {
      current = false;
      clearTimeout(timer);
    };
  });

  return (
    <div>
      <input aria-label="username" value={name} onChange={(event) => (name = event.target.value)} />
      <output>{status}</output>
    </div>
  );
}
```

## Saving

State written after an `await` is fine: an event handler may do it at any time.

```tsx file=saving.tsx
import { $state } from '@re-runes/react';
import type { FormEvent } from 'react';

export function Saving({ save }: { save: (name: string) => Promise<void> }) {
  let name = $state('');
  let status = $state<'idle' | 'saving' | 'saved' | 'failed'>('idle');

  async function submit(event: FormEvent) {
    event.preventDefault();
    status = 'saving';
    try {
      await save(name);
      status = 'saved';
    } catch {
      status = 'failed';
    }
  }

  return (
    <form onSubmit={submit}>
      <input aria-label="name" value={name} disabled={status === 'saving'} onChange={(event) => (name = event.target.value)} />
      <button disabled={status === 'saving'}>{status === 'saving' ? 'Saving…' : 'Save'}</button>
      <output>{status}</output>
    </form>
  );
}
```

## Mistakes to avoid

- **Writing shared state while rendering.** In development, a component that assigns a field of shared state (a `.rune` module, a class made outside the component) in its body gets an error, because a render must not change what other components show. A component's own state can be written then, but a handler or an effect is the usual place. See the [limits](limits.md).
- **`value` without `onChange`.** React makes such an input read-only and warns. Use `defaultValue` for an input that React should not control.
- **Sending the state object.** Use `$state.snapshot(form)`, which is plain data, for `JSON.stringify`, `fetch` and `structuredClone`.
- **Assigning from a `const`.** `const form = $state({…})` cannot be reassigned to reset it. Use `let`, or write each field.

## With other form code

- **Uncontrolled forms.** Inputs with `defaultValue` and a read of `new FormData(event.currentTarget)` in the submit handler need no state at all. Runes help only for what the page shows while the user types.
- **Form libraries.** Formik and the like keep their own state and do not use `$state`. re-runes only changes what it compiles, so they are used as before. React Hook Form has its own section below.

## React Hook Form

React Hook Form keeps the values of the fields itself, in refs, so `$state` has no part in them. The two work side by side in one component: `useForm` is called as always, and runes hold what surrounds the form, such as the status of a save and a count. The form reads like this:

```tsx file=hook-form-signup.tsx
import { $derived, $effect, $state } from '@re-runes/react';
import { Controller, useForm, useWatch } from 'react-hook-form';

interface Values {
  name: string;
  email: string;
  seats: number;
}

export function HookFormSignup({ save }: { save: (values: Values) => Promise<void> }) {
  const { register, control, handleSubmit, reset, subscribe, formState } = useForm<Values>({
    defaultValues: { name: '', email: '', seats: 1 },
  });
  // The state around the form is runes.
  let status = $state<'editing' | 'saving' | 'saved' | 'failed'>('editing');
  let edits = $state(0);

  // useWatch re-renders on each change of the field, and $derived follows it.
  // (watch() would do the same, but React Compiler refuses to compile a component that calls it.)
  const name = useWatch({ control, name: 'name' });
  const greeting = $derived(name ? `Hello, ${name}` : 'Hello, stranger');

  // subscribe() reports a change without a render. It returns its cleanup, which an effect passes on.
  $effect(() => subscribe({ formState: { values: true }, callback: () => (edits += 1) }));

  const submit = handleSubmit(async (values) => {
    status = 'saving';
    try {
      await save(values);
      status = 'saved';
      reset();
    } catch {
      status = 'failed';
    }
  });

  return (
    <form onSubmit={submit}>
      <input aria-label="name" {...register('name', { required: 'Name is required' })} />
      {formState.errors.name && <p role="alert">{formState.errors.name.message}</p>}

      <input aria-label="email" {...register('email', { pattern: { value: /^\S+@\S+\.\S+$/, message: 'Enter an email address' } })} />
      {formState.errors.email && <p role="alert">{formState.errors.email.message}</p>}

      <Controller
        control={control}
        name="seats"
        render={({ field }) => (
          <input aria-label="seats" type="number" min={1} value={field.value} onChange={(event) => field.onChange(event.target.valueAsNumber || 1)} onBlur={field.onBlur} />
        )}
      />

      <button type="submit" disabled={formState.isSubmitting}>
        Sign up
      </button>
      <output>{greeting}</output>
      <output aria-label="status">{status}</output>
      <output aria-label="edits">{edits}</output>
    </form>
  );
}
```

What to notice:

- **`register` and `Controller` are used as before.** The first is for native inputs, the second for a controlled one. `handleSubmit` may be an `async` function that writes `$state` after the `await`.
- **`$derived` follows `useWatch`.** `useWatch` re-renders the component when the field changes, and the `$derived` is computed again with the new value. The same goes for the `watch('name')` call that returns a value.
- **A change without a render is a `subscribe`.** `subscribe({ ... callback })` returns the function that stops it, which is what an `$effect` returns as its cleanup. The callback writes the `$state`, and `edits` is shown.
- **React Compiler and `watch()`.** React Compiler refuses to compile a component that calls `watch()` from `useForm` (it says that the function cannot be memoized safely), and with `panicThreshold: 'all_errors'` the build stops. By default the compiler skips the component, which then is not memoized. `useWatch` and `subscribe` have no such trouble, which is why the sample uses them.

The sample is run by the test suite with `react-hook-form` installed, with and without React Compiler.

## Next

- [`$state`](state.md) and [`$derived`](derived.md)
- [Classes](classes.md)
- [`$props`, `$bindable`, `$host`](props-bindable-host.md)
