# Getting started with Angular

`@re-runes/angular` needs Angular 22 or later and TypeScript 5.9 or later. It is made for the esbuild-based `application` builder (`@angular/build`); the `application`, `dev-server`, `karma` and `unit-test` builders are covered, and so are the webpack builders of `@angular-devkit/build-angular` (`browser`, `dev-server`, `karma`), which Angular has deprecated. `ng extract-i18n` needs nothing.

## 1. Create an app

Skip this if you have one.

```powershell
ng new my-app
```

## 2. Add the package

```powershell
ng add @re-runes/angular
```

This installs the package and changes the targets of `angular.json` that use `@angular/build:application`, `:dev-server`, `:karma` or `:unit-test` to the builder of the same name in `@re-runes/angular`. They take the options of Angular's own. In an app with a server it also adds `provideRunesServer()` to the server config: see [Server rendering](angular-server-rendering.md#the-request-guard-on-the-server). If you prefer to do it by hand, `npm install @re-runes/angular`, change the builder names yourself, and add that provider.

The test builders matter: a spec compiles your component, so without them a component that uses `$state` throws `re-runes: $state ran without being compiled` the first time a test creates it. `unit-test` warns that its `buildTarget` uses `@re-runes/angular:application`, which it does not know; the tests run and the runes are compiled.

Angular's compiler reads your files through TypeScript, and these builders run the re-runes compiler on what it reads. That is why a builder is needed: a plugin cannot see the source before Angular's compiler does.

## 3. Write a component with state

State is a class field. A field that holds `$state` has a getter and a setter, so the template reads and assigns it by name, and Angular follows it as it follows a signal.

```ts file=src/app/counter.ts
import { Component } from '@angular/core';
import { $derived, $state } from '@re-runes/angular';

@Component({
  selector: 'app-counter',
  template: `<button (click)="count = count + 1">{{ count }} doubled is {{ double }}</button>`,
})
export class Counter {
  count = $state(0);
  double = $derived(this.count * 2);
}
```

`$effect` goes in the constructor or in a field initializer, where Angular allows an effect:

```ts file=src/app/title.ts
import { Component } from '@angular/core';
import { $effect, $state } from '@re-runes/angular';

@Component({ selector: 'app-title', template: `<input [value]="name" (input)="name = $any($event.target).value" />` })
export class Title {
  name = $state('');

  constructor() {
    $effect(() => {
      document.title = this.name;
    });
  }
}
```

It runs in the browser after Angular has rendered.

## 4. Share state between components

State outside a component goes in a file whose name ends in `.rune.ts`:

```ts file=src/app/cart.rune.ts
import { $state } from '@re-runes/angular';

export const cart = $state({ items: [] as string[] });

export function addApple() {
  cart.items.push('apple');
}
```

```ts file=src/app/cart.ts
import { Component } from '@angular/core';
import { addApple, cart } from './cart.rune';

@Component({
  selector: 'app-cart',
  template: `<button (click)="addApple()">Items in cart: {{ cart.items.length }}</button>`,
})
export class Cart {
  cart = cart;
  addApple = addApple;
}
```

No service and no provider. For state that belongs to one request or to one part of the app, use a class with rune fields in an `@Injectable({ providedIn: 'root' })` service.

## 5. Classes and services

```ts file=src/app/session.ts
import { Injectable } from '@angular/core';
import { $derived, $state } from '@re-runes/angular';

@Injectable({ providedIn: 'root' })
export class Session {
  user = $state('anon');
  upper = $derived(this.user.toUpperCase());
}
```

A `$derived` can read `input()` signals and other signals, and `inject()` works in a field initializer as usual.

## Reactive built-ins

`ReactiveMap`, `ReactiveSet`, `ReactiveDate`, `ReactiveURL`, `ReactiveURLSearchParams`, `persisted`, `resource`, `searchParam`, `MediaQuery`, `ReactiveValue`, `createSubscriber` and the window values are in `@re-runes/angular/reactivity` and `@re-runes/angular/reactivity/window`. They are described in [Reactive built-ins](reactivity.md), where React's import path is used: use the Angular one. `resource` is described in [its own page](resource.md), and Angular has a `resource()` of its own in `@angular/core`: take the one from `@re-runes/angular/reactivity`. A value follows the browser for as long as the component or service that made it lives, and for ever when it is made at module level.

## Redux DevTools and `entryState`

`entryState(name, initial)` of `@re-runes/angular/reactivity` is state that belongs to the current history entry: Back, Forward and a reload bring each entry's value back. It works as [described](reactivity.md#kept-with-the-history-entry-entrystate) for React (it needs the Navigation API), and a template reads it like any field:

```ts file=src/app/note.ts
import { Component } from '@angular/core';
import { $derived } from '@re-runes/angular';
import { entryState } from '@re-runes/angular/reactivity';

@Component({
  selector: 'app-note',
  template: `<textarea [value]="note.current" (input)="note.current = $any($event.target).value"></textarea><small>{{ length }}</small>`,
})
export class Note {
  note = entryState('note', '');
  length = $derived(this.note.current.length);
}
```

`devtools(state, { name })` of `@re-runes/angular/devtools` shows state in the [Redux DevTools](https://github.com/reduxjs/redux-devtools) browser extension: each change is listed with a snapshot, and jumping to an earlier entry, `Rollback` and `Reset` set the state back in place, so every component that reads it updates:

```ts file=src/app/cart-devtools.rune.ts
import { $state } from '@re-runes/angular';
import { devtools } from '@re-runes/angular/devtools';

export const cart = $state({ items: [] as string[], owner: 'ann' });

devtools(cart, { name: 'cart' });
```

Pass an object or an array made by `$state`. A class instance is not shown (its fields are signals), and a `$state` number or string is copied when it is passed. It does nothing in production, on the server, or when the extension is not installed. Jumping in the real panel has not been tried by hand; the calls to the extension and the shape of its messages are tested. See [Redux DevTools](inspect.md#redux-devtools) for what is listed.

## For AI coding assistants

An AI coding assistant does not know re-runes from its training, and habits from Svelte or from the framework are wrong here in places. Put this in your project's `AGENTS.md` or `CLAUDE.md`. The page it points to, [Rules for AI coding assistants](angular-ai-rules.md), ships inside the package since 0.14.0.

```text
This project uses re-runes (@re-runes/angular): Svelte 5 runes for Angular. It is newer than most AI training data, and Svelte or Angular signal habits are wrong here in places.
Before writing or changing code that uses $state, $derived or $effect, read node_modules/@re-runes/angular/docs/angular-ai-rules.md (older versions do not have it: read https://pavlovt.github.io/projects/re-runes/docs/angular-ai-rules/ instead).
The rules that matter most:
- Import the runes by name from '@re-runes/angular'. A rune field is not a signal: use this.count, {{ count }} and count = count + 1, never count() or count.set().
- $effect goes in the constructor or a field initializer. If it writes state it reads, such as a counter, do that in untrack(() => …), imported from '@re-runes/angular'.
- toObservable gets computed(() => this.count); a signal form needs a signal({…}) model, not a rune.
```

## Next

- [Coming from signals](angular-coming-from-signals.md)
- [Server rendering with Angular](angular-server-rendering.md)
- [Angular limits](angular-limits.md)
