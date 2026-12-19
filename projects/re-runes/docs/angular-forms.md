# Forms and inputs (Angular)

Angular has three ways to build a form: template-driven (`ngModel`), reactive (`FormControl`) and signal forms. State from runes is a class field with a getter and a setter, so it is the target of `[(ngModel)]` as any property is, and Angular follows it as it follows a signal. Reactive forms and signal forms are Angular's own state, so they are joined to runes through signals.

Import `FormsModule` (or `ReactiveFormsModule`) in the component, as always. The samples below were run in a fresh `ng new` app (Angular 22, zoneless, strict templates) with the packages from npm.

## One input

```ts file=src/app/greeting.ts
import { Component } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { $state } from '@re-runes/angular';

@Component({
  selector: 'app-greeting',
  imports: [FormsModule],
  template: `
    <label>Name <input [(ngModel)]="name" aria-label="name" /></label>
    <output>Hello, {{ name || 'stranger' }}</output>
  `,
})
export class Greeting {
  name = $state('');
}
```

`[(ngModel)]="name"` reads the field and assigns it when the user types. There is no `signal()` and no `()` to call.

## A form in one object

Keep the fields of a form in one `$state` object and bind each input to a field. Checks are `$derived` fields, so they are always in step with the fields, and the Submit button can follow them:

```ts file=src/app/signup.ts
import { Component, EventEmitter, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { $derived, $state } from '@re-runes/angular';

const initial = () => ({ name: '', email: '', plan: 'free', seats: 1, agree: false, notes: '', color: 'red' });

@Component({
  selector: 'app-signup',
  imports: [FormsModule],
  template: `
    <form (ngSubmit)="submit()" (reset)="reset()">
      <input aria-label="name" name="name" [(ngModel)]="form.name" (blur)="touched.name = true" />
      @if (touched.name && errors.name) {
        <p role="alert">{{ errors.name }}</p>
      }

      <input aria-label="email" name="email" type="email" [(ngModel)]="form.email" (blur)="touched.email = true" />
      @if (touched.email && errors.email) {
        <p role="alert">{{ errors.email }}</p>
      }

      <select aria-label="plan" name="plan" [(ngModel)]="form.plan">
        <option value="free">Free</option>
        <option value="team">Team</option>
      </select>

      <input aria-label="seats" name="seats" type="number" min="1" [(ngModel)]="form.seats" />

      <textarea aria-label="notes" name="notes" [(ngModel)]="form.notes"></textarea>

      <label><input type="radio" name="color" value="red" [(ngModel)]="form.color" /> red</label>
      <label><input type="radio" name="color" value="green" [(ngModel)]="form.color" /> green</label>

      <label><input type="checkbox" name="agree" [(ngModel)]="form.agree" /> I agree</label>

      <button type="submit" [disabled]="!valid">Sign up</button>
      <button type="reset">Clear</button>
    </form>
  `,
})
export class Signup {
  @Output() sent = new EventEmitter<ReturnType<typeof initial>>();

  form = $state(initial());
  // Which fields were visited: a message is not shown for a field nobody has touched yet.
  touched = $state<{ name?: boolean; email?: boolean }>({});

  errors = $derived({
    name: this.form.name.trim() ? '' : 'Name is required',
    email: /^\S+@\S+\.\S+$/.test(this.form.email) ? '' : 'Enter an email address',
    agree: this.form.agree ? '' : 'Accept the terms',
  });
  valid = $derived(Object.values(this.errors).every((message) => !message));

  submit() {
    if (!this.valid) return;
    // A plain copy, to send or to keep.
    this.sent.emit($state.snapshot(this.form));
    this.reset();
  }

  reset() {
    this.form = initial();
    this.touched = {};
  }
}
```

What to notice:

- **`name` on every control in a `<form>`.** `ngModel` inside a `<form>` registers the control under its `name` attribute, and throws without one. This is Angular's rule, not re-runes'.
- **The model is the object.** `[(ngModel)]="form.name"` writes into the object. Nothing is copied, and the `errors` and `valid` fields follow it.
- **Reset is an assignment.** `this.form = initial()` puts the first values back, and the inputs show them. The form's own `(reset)` listener also runs: the handler above is what sets the values.
- **`touched` has a type with named fields.** A `Record<string, boolean>` is read as `touched['name']` in a strict app (`noPropertyAccessFromIndexSignature`, which `ng new` turns on), and the template `touched.name` is then an error.
- **`$state.snapshot(this.form)`** is the plain data to send. Do not send the state object itself.
- **Numbers and booleans** arrive as `number` and `boolean`: `type="number"` gives a number, and a checkbox a boolean, with no conversion.

## A field component

A field component takes its value as a `model()`. The parent binds a field of a rune with `[(value)]`:

```ts file=src/app/profile.ts
import { Component, input, model } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { $derived, $state } from '@re-runes/angular';

@Component({
  selector: 'app-text-field',
  imports: [FormsModule],
  template: `
    <label>{{ label() }} <input [(ngModel)]="value" [attr.aria-invalid]="!!error()" /></label>
    <small>{{ length }}</small>
    @if (error()) {
      <span role="alert">{{ error() }}</span>
    }
  `,
})
export class TextField {
  label = input.required<string>();
  error = input<string>();
  value = model.required<string>();
  length = $derived(this.value().length);
}

@Component({
  selector: 'app-profile',
  imports: [TextField],
  template: `
    <app-text-field label="First" [(value)]="profile.first" />
    <app-text-field label="Last" [(value)]="profile.last" [error]="profile.last ? undefined : 'Required'" />
    <output>{{ full }}</output>
  `,
})
export class Profile {
  profile = $state({ first: '', last: '' });
  full = $derived(`${this.profile.first} ${this.profile.last}`.trim());
}
```

`model()`, `input()` and the other signals are Angular's and are read with `()`. A `$derived` can read them, as `length` does. A field component that implements `ControlValueAccessor` works as before, and a rune field is fine inside it.

## Reactive forms

A `FormControl` is Angular's, not a rune, and `control.value` is a plain read that nothing follows. Turn its changes into a signal with `toSignal`, and read the signal in a `$derived`:

```ts file=src/app/reactive.ts
import { Component } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { FormControl, ReactiveFormsModule } from '@angular/forms';
import { $derived } from '@re-runes/angular';

@Component({
  selector: 'app-reactive',
  imports: [ReactiveFormsModule],
  template: `
    <input aria-label="title" [formControl]="title" />
    <output>{{ shout }}</output>
  `,
})
export class ReactiveTitle {
  title = new FormControl('', { nonNullable: true });
  // A form control tells RxJS; toSignal makes that a signal, and a $derived follows a signal.
  value = toSignal(this.title.valueChanges, { initialValue: '' });
  shout = $derived(this.value().toUpperCase());
}
```

Do not put a `FormControl` or a `FormGroup` in `$state`: they are objects with their own change tracking, and wrapping them gains nothing.

## Signal forms

A signal form takes a `WritableSignal` as its model, and a rune field is not one. Keep the model a `signal({…})` and read the form from runes. See [Angular limits](angular-limits.md#signal-forms).

## A form as a class

When a form has rules, or is shown in several places, make it a class. Its fields are runes and its checks are `$derived` fields. With `@Injectable({ providedIn: 'root' })` it is one for the whole app, and `new LoginForm()` makes one that belongs to a component:

```ts file=src/app/login.ts
import { Component, Injectable, inject, input } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { $derived, $state } from '@re-runes/angular';

// A service for the whole app, and `new LoginForm()` for one that belongs to a component.
@Injectable({ providedIn: 'root' })
export class LoginForm {
  email = $state('');
  password = $state('');
  touched = $state(false);

  emailError = $derived(/^\S+@\S+\.\S+$/.test(this.email) ? '' : 'Enter an email address');
  passwordError = $derived(this.password.length >= 8 ? '' : 'At least 8 characters');
  valid = $derived(!this.emailError && !this.passwordError);

  clear() {
    this.email = '';
    this.password = '';
    this.touched = false;
  }
}

@Component({
  selector: 'app-login-fields',
  imports: [FormsModule],
  template: `
    <input aria-label="email" name="email" [(ngModel)]="form().email" (blur)="form().touched = true" />
    <input aria-label="password" name="password" type="password" [(ngModel)]="form().password" (blur)="form().touched = true" />
    @if (form().touched && form().emailError) {
      <p role="alert">{{ form().emailError }}</p>
    }
    <button [disabled]="!form().valid">Log in</button>
  `,
})
export class LoginFields {
  form = input.required<LoginForm>();
}

@Component({
  selector: 'app-logins',
  imports: [LoginFields],
  template: `
    <section id="shared"><app-login-fields [form]="login" /><button type="button" (click)="login.clear()">Clear</button></section>
    <output>{{ login.valid ? 'ready' : 'incomplete' }}</output>
    <section id="own"><app-login-fields [form]="own" /></section>
  `,
})
export class Logins {
  login = inject(LoginForm);
  own = new LoginForm();
}
```

`login` is the same object in every component that injects it, so the `output` follows what is typed in the shared form and ignores the form of the component. In a server render a `providedIn: 'root'` service is made again for each request, so a form kept in one is not shared between users. See [server rendering](angular-server-rendering.md).

## Checks that wait: an effect

A check that needs the network does not belong in a `$derived`. Use an `$effect` in the constructor that waits until typing stops and drops an answer that arrives late. The function it returns runs before the next run, so a new keystroke cancels the old timer:

```ts file=src/app/username.ts
import { Component, input } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { $effect, $state } from '@re-runes/angular';

@Component({
  selector: 'app-username',
  imports: [FormsModule],
  template: `
    <input aria-label="username" [(ngModel)]="name" />
    <output>{{ status }}</output>
  `,
})
export class Username {
  taken = input.required<(name: string) => Promise<boolean>>();
  name = $state('');
  status = $state<'idle' | 'checking' | 'taken' | 'free'>('idle');

  constructor() {
    $effect(() => {
      const value = this.name;
      if (!value) {
        this.status = 'idle';
        return;
      }
      this.status = 'checking';
      let current = true;
      const timer = setTimeout(async () => {
        const isTaken = await this.taken()(value);
        if (current) this.status = isTaken ? 'taken' : 'free';
      }, 300);
      return () => {
        current = false;
        clearTimeout(timer);
      };
    });
  }
}
```

An effect runs in the browser only, so a server render shows `idle`.

## Saving

State written after an `await` is fine:

```ts file=src/app/saving.ts
import { Component, input } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { $state } from '@re-runes/angular';

@Component({
  selector: 'app-saving',
  imports: [FormsModule],
  template: `
    <form (ngSubmit)="submit()">
      <input aria-label="name" name="name" [(ngModel)]="name" [disabled]="status === 'saving'" />
      <button [disabled]="status === 'saving'">{{ status === 'saving' ? 'Saving…' : 'Save' }}</button>
      <output>{{ status }}</output>
    </form>
  `,
})
export class Saving {
  save = input.required<(name: string) => Promise<void>>();
  name = $state('');
  status = $state<'idle' | 'saving' | 'saved' | 'failed'>('idle');

  async submit() {
    this.status = 'saving';
    try {
      await this.save()(this.name);
      this.status = 'saved';
    } catch {
      this.status = 'failed';
    }
  }
}
```

## Testing a form

`ngModel` writes a value into its input one microtask after Angular has rendered. In a test, wait for the fixture and then for a microtask before you read an input's `value`, as `settle` does:

```ts
import { ComponentFixture } from '@angular/core/testing';

/** Renders, waits for ngModel's microtask, and renders again. */
export async function settle(fixture: ComponentFixture<unknown>) {
  fixture.detectChanges();
  await fixture.whenStable();
  await Promise.resolve();
  fixture.detectChanges();
  await fixture.whenStable();
}
```

A test that creates a component with runes needs the builders that `ng add @re-runes/angular` sets up. See [Getting started](angular-getting-started.md).

## Mistakes to avoid

- **A missing `name`.** An `ngModel` inside a `<form>` without a `name` attribute throws. Add the attribute, or set `[ngModelOptions]="{ standalone: true }"`.
- **Reading `control.value` in a `$derived`.** Nothing follows it. Use `toSignal(control.valueChanges)`.
- **A `$state` as a signal form model.** Keep the model a `signal`.
- **Sending the state object.** Use `$state.snapshot(form)`, which is plain data, for `JSON.stringify`, `fetch` and `structuredClone`.

## Next

- [Coming from signals](angular-coming-from-signals.md)
- [`$derived` and `$effect`](angular-derived-and-effect.md)
- [Recipes](angular-recipes.md)
- [Angular limits](angular-limits.md)
