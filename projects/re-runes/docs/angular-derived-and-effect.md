# `$derived` and `$effect` in Angular

`$derived` is Angular's `computed` (a `linkedSignal` when it is assigned), and `$effect` is an `afterRenderEffect`. This page says where they differ from writing those by hand. The table of what every rune becomes is in [Coming from signals](angular-coming-from-signals.md).

## `$derived`

```ts file=cart.ts
import { Component, input } from '@angular/core';
import { $derived, $state } from '@re-runes/angular';

@Component({
  selector: 'app-cart',
  template: `
    <button (click)="items.push({ name: 'cake', price: 5 })">Add</button>
    <p>{{ label }}</p>
  `,
})
export class Cart {
  currency = input('EUR');
  items = $state([{ name: 'tea', price: 3 }]);
  total = $derived(this.items.reduce((sum, item) => sum + item.price, 0));
  label = $derived.by(() => (this.items.length ? `${this.items.length} items, ${this.total} ${this.currency()}` : 'empty'));
}
```

- **It is lazy and cached**, as a `computed` is.
- **It reads signals too.** `this.currency()` is an `input()` signal, and the derived follows it.
- **It is a field.** A component has no `let` in a script, so a `$derived` is a field of a class, or a `const` in a `*.rune.ts` file.
- **It can be assigned.** `this.total = 0` keeps `0` until something that the derived reads changes, and then the computed value wins again. That is a `linkedSignal`. Only what it read counts: a change of another field of the same object keeps the assigned value. `current`, `loading` and `error` of a `resource` change together, so derive from a `$derived` of the data, not from `current` itself.
- **To hand one to an API that wants a `Signal`**, wrap it: `toObservable(computed(() => this.total))`. A rune field is read when you write it, so it is not a signal that can be passed on.

## `$effect`

```ts file=title.ts
import { Component } from '@angular/core';
import { $effect, $state, getAbortSignal } from '@re-runes/angular';

@Component({ selector: 'app-title', template: `<input [value]="title" (input)="title = $any($event.target).value" />` })
export class Title {
  title = $state('Home');

  constructor() {
    // Runs after Angular has rendered, in the browser, and again when `title` changes.
    $effect(() => {
      document.title = this.title;
    });

    $effect(() => {
      const signal = getAbortSignal();
      fetch(`/api/pages?title=${encodeURIComponent(this.title)}`, { signal }).catch(() => {});
      return () => console.log('the next run, or a stop');
    });
  }
}
```

- **`$effect(fn)`** is an `afterRenderEffect`: it runs after Angular has rendered, and follows what it reads. A function it returns is its cleanup. `getAbortSignal()` gives a signal that aborts before the cleanup, when the effect runs again or stops; call it before the first `await`.
- **`$effect.pre(fn)`** is a plain Angular `effect`, which runs before the component is checked.
- **Where to write it.** In a constructor or a field initializer, because Angular needs an injection context. A component's effects stop with it. At module level use `$effect.root`, which needs no injector and returns the function that stops its effects.
- **A write to state that it reads runs it again**, until the value settles, as in `if (this.volume > 10) this.volume = 10`. If it never settles, as with `this.runs++`, Angular reports an infinite change detection loop. Use `untrack(fn)`, from `@re-runes/angular`, for a read that must not be followed. Calling `push` on a top-level deep array (`log = $state([])`) in an effect does not make the effect follow the array, but `state.log.push(x)` runs it again: reading `state.log` follows `state`.
- **On the server** a component's effects do not run.
- **`$inspect(a, b)`** logs in development, now and on every change, also deep in an object. In a constructor or a field initializer it stops with the component. At module level of a rune file, where there is no injection context, it logs for as long as the page lives, in a microtask after a change.
- **Under `$effect.root`** effects run in a microtask, so two writes in one tick are one run, and the first run sees what the constructor set.
- **`$effect.tracking()`** says whether a read is followed: `true` in a `$derived`, an effect and a template, `false` in a constructor, an event handler and inside `untrack`.

## Next

- [Forms and inputs (Angular)](angular-forms.md)
- [Recipes (Angular)](angular-recipes.md)
- [Angular limits](angular-limits.md)
