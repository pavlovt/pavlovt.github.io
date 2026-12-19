# Angular limits

What `@re-runes/angular` does not do, or does differently from what you might expect. It is version 0.10, together with `@re-runes/vue` the newest of the packages; the React package has had much more use.

## The build

- **Seven builders.** `application`, `dev-server`, `karma` and `unit-test` (of `@angular/build`) and `browser`, `webpack-dev-server` and `webpack-karma` (the webpack builders of `@angular-devkit/build-angular`, which Angular has deprecated) are wrapped. `ng add` maps each one. `ng extract-i18n` needs no wrapper: it extracts from templates, and runs as it is. The test builders are tried with a full `karma` run of a large app and with the `unit-test` builder on Vitest, the webpack ones with a small app (a `browser` build, `ng serve` in a browser, a `karma` run); watch mode and coverage are not tried.
- **`unit-test` prints a warning** that its `buildTarget` uses `@re-runes/angular:application`, a builder it does not list. It runs, and the files are compiled.
- **A spec sees what a component is after the compiler**, so `readonly` on a rune field is fine in a spec, but a spec that mocks a field as a signal (`{ count: { set: spy } }`) has to follow a field that became `$state`.
- **It patches TypeScript.** The builders patch `ts.sys.readFile` of your app's own `typescript` to run the compiler on what Angular reads. Angular compiles in a worker thread with a copy of `typescript` of its own, so each worker that is made after that is started with `--require worker-hook.cjs`, which makes the same patch when `typescript` is first loaded there; parallel compilation stays on. The webpack builders read through a system of their own, which is wrapped. A file with a mistake is a TypeScript error (`Type '"re-runes: …"' is not assignable to type 'never'`) in a build that compiles in a worker, with the message and the code frame in it.
- **`ng add @angular/ssr`** cannot read a project whose builders have other names. Add `@angular/ssr` first, then `ng add @re-runes/angular`.
- **A mistake in a file** fails the build with its message, location and code frame, not as a TypeScript error.
- **Type errors and the debugger show the compiled text.** The transform makes a source map, but no source map reaches TypeScript: the hook reads a file as a string, and TypeScript does not use the input source map of a file that its host reads (an inline `//# sourceMappingURL` in that string is not chained into the map that it emits, and stays in the output as a second comment). Edits are inline, so lines mostly match.
- **A monorepo that links `@re-runes/angular`** (a symlink, not an install) needs `"preserveSymlinks": true` in the build options, so that there is one copy of `@angular/core`.

## Not available

- **`$inspect.trace`** is a compile error. `$effect.tracking()` works: it is `true` while a `$derived`, an effect or a template reads it, and `false` in a constructor, an event handler and inside `untrack`.
- **Redux DevTools** shows an object or an array made by `$state`, not a class instance (its fields are signals). `entryState` works.
- **No ESLint plugin.**

## Behaviour

- **A change to a deep object re-runs every binding that read the object**, not only the ones that read what changed.
- **No `document` means the server.** The runtime tells the server from the browser by `typeof document === 'undefined'`, not by `window`. In a web worker, or a Node unit test without a DOM (no jsdom or happy-dom), a `resource` never fetches and stays `loading`, `persisted` and the browser values (`MediaQuery`, the window values) show their fallback and read no storage, and a search parameter cannot be set. Give the test a DOM, or run the code in the browser.
- **`$effect` runs in the browser only**, and in a constructor or a field initializer. A write to state that it reads makes it run again, and Angular reports an infinite change detection.
- **A rune cannot be destructured**, and a `$state` that is assigned in its file, or a `$derived`, cannot be exported as a variable. A `const` object from `$state` can be exported.
- **A `$derived` field can be assigned only inside its class.** The compiler gives it a setter when the class writes `this.name`. An assignment from outside (`instance.total = 5`) throws, where Svelte allows it. Give the class a method that assigns.
- **Import the runes by name**: `import { $state } from …`, or renamed with `as`. Runes reached through `import * as` are not compiled, and say so when they run.
- **A decorator on a rune field** (`@Input() value = $state(0)`) moves to the getter that the field becomes. `$state` in a constructor must be a plain `this.name = $state(…)`.

## Checked

- **A fresh `ng new` app (Angular 22, zoneless)**, with `ng add @re-runes/angular` from the packed package: it maps `application`, `dev-server` and `unit-test`. In it: a rune field as the target of `[(value)]` on a child that has `model()`, a `@defer (on timer)` block that reads runes, `i18n` attributes with `ng extract-i18n` and a build with `localize` (the translation is in the bundle), a signal form around a `signal` model with a `$derived` over its value, and a spec under `ng test` (Vitest) that checks all of it.
- **A lazy route** (`loadComponent` with a component that uses runes): the lazy chunk is compiled.
- **Apps with `zone.js` and NgModules**: a large app, with components that use runes beside `signal()`.
- **A real `ng add`** on two apps (one zoneless, one with `zone.js`).

## Signal forms

`form()` takes a `WritableSignal`, and a rune field is not one. Keep the model as a `signal({...})` and read the form from runes: `greeting = $derived(this.f.name().value())`. The rest of a signal form works as it does without re-runes.

## Not tried

- The Angular language service and Nx.
- The speed on a very large app: Super Productivity (a development build) takes 19.7 s with parallel compilation, 27 s without and 21 s without re-runes.
