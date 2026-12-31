# Rules for AI coding assistants (Angular)

This page is for an AI coding assistant, or a person, who writes code with `@re-runes/angular`. The library is newer than most training data, and habits from Svelte or from Angular signals are wrong here in places. Read the rules first. Each one links to the page with the detail.

## Setup

```powershell
ng add @re-runes/angular
```

It installs the package and maps the builders in `angular.json`, the test builders too. It needs Angular 22 and TypeScript 5.9 or later. With server rendering, run `ng add @angular/ssr` first, then add `provideRunes()` from `@re-runes/angular` to `app.config.ts`, so that the page hydrates without a warning, and check that `app.config.server.ts` has `provideRunesServer()` from `@re-runes/angular/server`, the request guard, which `ng add @re-runes/angular` adds. Import the runes by name from `@re-runes/angular`, and the reactive built-ins and `resource` from `@re-runes/angular/reactivity`. See [Getting started with Angular](angular-getting-started.md).

## Rules

1. **Use the builders, and import the runes by name.** Without them a rune throws `$state ran without being compiled` at run time, in a spec the first time it creates the component. `import * as` is not compiled. [More](angular-getting-started.md)
2. **A rune field is not a signal.** Read and assign it by name: `this.count`, `{{ count }}`, `count = count + 1`. `count()`, `.set()` and `.update()` are TypeScript errors in the build. In host bindings write `'[class.open]': 'open'`, not `'open()'`: those strings are not rewritten. [More](angular-coming-from-signals.md#what-differs-from-plain-signals)
3. **An API that needs a `Signal` gets a real one.** Write `toObservable(computed(() => this.count))`. For a signal form keep the model a `signal({…})` and read it with `$derived(this.f.name().value())`. [More](angular-limits.md#signal-forms)
4. **Write `$effect` in the constructor or a field initializer.** In `ngOnInit` it compiles, then Angular throws NG0203. At module level use `$effect.root`. [More](angular-derived-and-effect.md#effect)
5. **An effect that changes state it reads runs again until the value settles.** If it never does, Angular reports an infinite change detection loop. Use `$derived`, or do the write in `untrack(fn)`, imported from `@re-runes/angular`. [More](angular-derived-and-effect.md#effect)
6. **Runes are field initializers, `this.name = $state(…)` as a top-level constructor statement, or the initial value of a variable.** Anything else, and a `static` field, is a compile error. [More](angular-limits.md)
7. **Never destructure a rune.** `const { name } = $state({ name: '' })` is a compile error. [More](angular-limits.md)
8. **Do not export a `let` `$state` that is assigned, or a `$derived`.** It is a compile error. A `const` `$state` object can be exported. A function that makes a rune returns a getter too: `return total` gives the value once (silent). [More](angular-limits.md#behaviour)
9. **Keep shared objects on the component and read the property in the template.** `count = cart.items.length` copies a number once (silent, plain JavaScript). [More](angular-getting-started.md)
10. **State that is the same for everyone can be a `*.rune.ts` export.** State that depends on the user goes in an `@Injectable({ providedIn: 'root' })` service with rune fields. `provideRunesServer()` in the server config refuses a write to module state during a request; `ng add` adds it to an app with a server. Without it one user's data can reach the next request: development warns once in the terminal, a production server says nothing. [More](angular-server-rendering.md#the-request-guard-on-the-server)
11. **Assign a `$derived` field only inside its class.** TypeScript reports `Cannot assign to 'double' because it is a read-only property` in the build, and at run time it throws. [More](angular-limits.md)
12. **A `$derived` follows runes and signals only.** `control.value` of a `FormControl` is not followed (silent): use `toSignal(control.valueChanges)`. `input()` and other signals are called with `()` inside a `$derived`. [More](angular-forms.md)
13. **Use `$state.snapshot(x)` for plain data.** `JSON.stringify(instance)` drops rune fields, because they are accessors on the prototype. [More](angular-forms.md)
14. **Take `ReactiveMap`, `ReactiveSet` and `resource` from `@re-runes/angular/reactivity`.** Replace a `$state.raw` value instead of changing it inside. A built-in `Map` in `$state` is not followed (silent). [More](reactivity.md)
15. **`resource` of `@re-runes/angular/reactivity` is not Angular's `resource`.** It is `resource(source, fetcher)`, and its data is `current`, with no `()`. After a write, `set(value)` shows a whole answer and `update(fn)` changes a part of it. After an `await` name what the data belongs to, `set(value, { for: id })`: without it the answer lands on the page that is open now (silent). When two writes can overlap, or the user can sign out meanwhile, call `const write = data.begin()` before the request and `write.set(answer)` after it, and `invalidate()` if that gives `false`. Give resources that change together a `resourceGroup('…')` in `groups`, and call its `invalidate()` or `clear()`. A resource made at module level is followed for ever once read, and then asks after each `invalidate()` or `clear()`: give it `{ when: () => … }`, the page or the state for which it may ask. For the data of a user give the group `{ clearOnRestore: true, tabs: 'my-app/visitor' }`, so that a page from the back/forward cache and other tabs are cleared too. [More](resource.md#writing-data) With one server for most of them, bind the client once (`export const resource = bindResource(fetchClient({ baseURL: '/api' }))` in a file of the app) and write `resource<Todo[]>(() => ({ url: '/todos', query: { done } }))`: the source gives the call, which must be plain data. A list that grows is `pages(source, fetcher, { next })` with `more()` and `hasMore`, not an array that you push to.

## Samples

Rules 2, 3 and 4: no `()`, a real `Signal` for an API that wants one, an effect in the constructor.

```ts file=counter.ts
import { Component, computed } from '@angular/core';
import { $derived, $effect, $state } from '@re-runes/angular';

@Component({
  selector: 'app-counter',
  // `{{ count }}` and `count = count + 1`, not `count()` or `count.set(…)`
  template: `<button (click)="count = count + 1">{{ count }} doubled is {{ double }}</button>`,
  host: { '[class.big]': 'count > 9' }, // a host string reads `count`, not `count()`
})
export class Counter {
  count = $state(0);
  double = $derived(this.count * 2);
  doubled = computed(() => this.double); // a real `Signal`, for `toObservable`

  constructor() {
    // Here or in a field initializer, not in `ngOnInit`. See rule 5 before it writes what it reads.
    $effect(() => {
      document.title = `${this.count}`;
    });
  }
}
```

Rule 8: a `const` object is exported, a derived value goes behind a getter.

```ts file=cart.rune.ts
import { $derived, $state } from '@re-runes/angular';

export const cart = $state({ items: [] as string[] });
const count = $derived(cart.items.length);

export const totals = {
  get count() {
    return count;
  },
};
```

Rules 7, 9 and 13: no destructuring, the property read in the template, a snapshot for the body.

```ts file=cart.ts
import { Component } from '@angular/core';
import { $state } from '@re-runes/angular';

@Component({
  selector: 'app-cart',
  // Read `cart.items.length` here. `count = cart.items.length` would copy a number once.
  template: `<button (click)="add()">{{ cart.items.length }} items</button>`,
})
export class Cart {
  cart = $state({ items: [] as string[] });
  draft = $state({ name: '' }); // not `const { name } = $state(…)`, a compile error

  add() {
    this.cart.items.push(this.draft.name);
    void fetch('/api/cart', { method: 'POST', body: JSON.stringify($state.snapshot(this.cart)) });
  }
}
```

Rule 10: state that depends on the user, in a service.

```ts file=session.ts
import { Injectable } from '@angular/core';
import { $state } from '@re-runes/angular';

// One per app, so one per request on the server: state that depends on the user goes here.
@Injectable({ providedIn: 'root' })
export class Session {
  user = $state('anon');
}
```

## Warnings of the browser in the terminal

re-runes warns in the browser's console, in development, and every such warning starts with `re-runes: `. You do not see that console. Read the dev server's output: the warning is there when Angular forwards it:

- **`@angular/build` 22.1 and later:** `ng serve` prints it when it detects an AI assistant. If yours is not detected, start it with `AI_AGENT=1`.
- **22.0 and the webpack builders:** look in the browser.

## What differs from Svelte

- Runes are class fields, not variables. `$inspect.trace` is a compile error.
- `$effect` is `afterRenderEffect`: it runs in the browser only, and only in an injection context. Under `$effect.root` effects run in a microtask.
- A `$derived` field cannot be assigned from outside its class.
- A change deep in an object runs every binding that read that object again.

## What differs from Angular habits

- A rune is not a `Signal`: no `()`, `.set` or `.update`. `$state({…})` is deep, so `push` and nested assignments work.
- `$effect.pre` is Angular's `effect`. `input()`, `output()`, `viewChild()` and `toSignal` stay as they are, called with `()`.
- Signal forms need a real `signal`.
- Shared state can be a `.rune.ts` export instead of a service. It is a convention here, not a compile error.

See [Coming from signals](angular-coming-from-signals.md) and [Angular limits](angular-limits.md).

## Paste into AGENTS.md or CLAUDE.md

```text
This project uses re-runes (@re-runes/angular): Svelte 5 runes for Angular. It is newer than most AI training data, and Svelte or Angular signal habits are wrong here in places.
Before writing or changing code that uses $state, $derived or $effect, read node_modules/@re-runes/angular/docs/angular-ai-rules.md (older versions do not have it: read https://pavlovt.github.io/projects/re-runes/docs/angular-ai-rules/ instead).
The rules that matter most:
- Import the runes by name from '@re-runes/angular'. A rune field is not a signal: use this.count, {{ count }} and count = count + 1, never count() or count.set().
- $effect goes in the constructor or a field initializer. If it writes state it reads, such as a counter, do that in untrack(() => …), imported from '@re-runes/angular'.
- toObservable gets computed(() => this.count); a signal form needs a signal({…}) model, not a rune.
```
