# Angular limits

What `@re-runes/angular` does not do, or does differently from what you might expect. It and `@re-runes/vue` are newer than `@re-runes/react`, which has had much more use.

## The build

- **Seven builders.** `application`, `dev-server`, `karma` and `unit-test` (of `@angular/build`) and `browser`, `webpack-dev-server` and `webpack-karma` (the webpack builders of `@angular-devkit/build-angular`, which Angular has deprecated) are wrapped. `ng add` maps each one. `ng extract-i18n` needs no wrapper: it extracts from templates, and runs as it is. The test builders are tried with a full `karma` run of a large app and with the `unit-test` builder on Vitest, the webpack ones with a small app (a `browser` build, `ng serve` in a browser, a `karma` run); watch mode and coverage are not tried.
- **`unit-test` prints a warning** that its `buildTarget` uses `@re-runes/angular:application`, a builder it does not list. It runs, and the files are compiled.
- **A spec sees what a component is after the compiler**, so `readonly` on a rune field is fine in a spec, but a spec that mocks a field as a signal (`{ count: { set: spy } }`) has to follow a field that became `$state`.
- **It patches TypeScript.** The builders patch `ts.sys.readFile` of your app's own `typescript` to run the compiler on what Angular reads. Angular compiles in a worker thread with a copy of `typescript` of its own, so each worker that is made after that is started with `--require worker-hook.cjs`, which makes the same patch when `typescript` is first loaded there; parallel compilation stays on. The webpack builders read through a system of their own, which is wrapped. A file with a mistake is a TypeScript error (`Type '"re-runes: …"' is not assignable to type 'never'`) in a build that compiles in a worker, with the message and the code frame in it.
- **`ng add @angular/ssr`** cannot read a project whose builders have other names. Add `@angular/ssr` first, then `ng add @re-runes/angular`.
- **`ng add` cannot read an `angular.json` with comments or trailing commas.** Remove them, or set the builders by hand.
- **`ng add` changes the builders of every project** in the workspace. A project without runes builds as before.
- **`ng add` adds `provideRunesServer()` only to a config that it recognises**: a file with a call of `provideServerRendering(`, which is the `server` entry of the build or a file that it imports, up to two steps away. Otherwise it changes no file and prints the two lines to add. A custom server (`express` with `renderApplication` and its own providers) is in that case.
- **The warning of a server with no request guard** is for development only, comes once, a moment after the first rune file has loaded, and is not shown under Vitest or Jest, where a test without a DOM looks like a server.
- **Builder options are checked against the Angular version that re-runes was built with.** An option added in a later 22.x is refused until the next re-runes release.
- **A mistake in a file** fails the build with its message. In a build that compiles in a worker it shows as the TypeScript error described above; where the builder reads the file itself, it reports the mistake with its location and code frame.
- **Type errors and the debugger show the compiled text.** The transform makes a source map, but no source map reaches TypeScript: the hook reads a file as a string, and TypeScript does not use the input source map of a file that its host reads (an inline `//# sourceMappingURL` in that string is not chained into the map that it emits, and stays in the output as a second comment). Edits are inline, so lines mostly match.
- **A monorepo that links `@re-runes/angular`** (a symlink, not an install) needs `"preserveSymlinks": true` in the build options, so that there is one copy of `@angular/core`.

## Not available

- **`$inspect.trace`** is a compile error, and stays one. It says which value made an effect run. In Angular a number or a string in `$state` is a native signal, which has no name and no public way to ask what changed, so a trace could name only the objects and arrays, and would say nothing for the others. Use `$inspect(a, b)`, which logs each value that you name. `$effect.tracking()` works: it is `true` while a `$derived`, an effect or a template reads it, and `false` in a constructor, an event handler and inside `untrack`.
- **Redux DevTools** shows an object or an array made by `$state`, not a class instance (its fields are signals). `entryState` works.
- **No ESLint plugin.**

## Behaviour

- **A change to a deep object re-runs every binding that read that object or one that holds it**, not only the ones that read what changed.
- **A method read from deep state is not bound to it.** `const { push } = list; push(2)`, `[1, 2].forEach(state.inc)`, `setTimeout(state.tick)` and `@Input() onSave = state.save` lose `this`. Call the method on the object, or bind it: `state.inc.bind(state)`.
- **`list.map(x => x)` follows the list, and follows every item only when the callback reads their fields.** Mapping over a list of 10,000 items that reads fields in a hot path follows every item (about 1 µs each). Use `$state.snapshot(list)` or `$state.raw` there.
- **`structuredClone` of deep state throws**, as it does for any proxy. Use `structuredClone($state.snapshot(x))` instead of `structuredClone(x)`.
- **No `document` means the server.** The runtime tells the server from the browser by `typeof document === 'undefined'`, not by `window`. In a web worker, or a Node unit test without a DOM (no jsdom or happy-dom), a `resource` never fetches and stays `loading`, `persisted` and the browser values (`MediaQuery`, the window values) show their fallback and read no storage, and a search parameter cannot be set. Give the test a DOM, or run the code in the browser. Or [say that the test is a browser](resource.md#tests-without-a-dom), for `resource` and `persisted`.
- **A list of `pages` is asked for again page by page.** A refetch, an `invalidate()` or a stale start costs one request for each page that is shown. There is no window of pages, and no page before the first. [More](resource.md#a-list-that-grows-pages)
- **A family of `keyed` keeps every resource that was read.** Nothing tells it here that the last reader of one has gone, so `max`, also `max: 0`, drops only those that were never read, and the others follow their sources for the life of the page. Development warns once when more than `max` were read. For the data of a prop, make the resource in the component, with the prop in its source. [More](resource.md#a-resource-for-each-key-keyed)
- **Putting back an old answer undoes an `update()` that came meanwhile** (**silent**). `begin()` orders only the writes that began with it. If an optimistic write is refused and its `set()` puts the old list back, an item that `update()` or a plain `set()` added while the request ran is gone until the next fetch. Call `invalidate()` after it, or take back your own change with `update()`. [More](resource.md#writing-data)
- **A call of a bound resource is plain data.** With `bindResource`, the call that the source gives is the key of its answer, so a `URL`, a `Headers` object, a `FormData` or a `URLSearchParams` in it throws, naming the resource. Give the URL as a string and the query as an object. `fetchClient` sends a body as JSON or as a string, so it uploads no file: a write is a plain function with `fetch`. It has no retries, no time limit and no cache of its own; [getby](resource.md#getby) has them.
- **Values made at module level never stop following.** A browser value (`innerWidth`, `online`, `screenLeft`), a `Persisted` or a `resource` that is made outside a component or a service keeps its listeners and its timers for the life of the page. One that a component or a service makes stops with it.
- **The request guard covers a module that uses a rune or `@re-runes/angular/reactivity`.** A module that makes state only through functions of another file, and imports neither a rune nor `/reactivity`, is not marked as module code. If it is first loaded while a request renders, what it makes is taken for the state of that request and is not guarded. Make the state in a file that imports a rune (a `.rune.ts` file), or load such a module at start-up. State that is made after an `await` inside an async helper that the body calls is not guarded either (the waiting time is not module time): make it in the body.
- **An `$effect` cannot be made inside another `$effect`**, also under `$effect.root`: Angular refuses it (NG0602). Make both side by side, or use one effect.
- **A `resource` made at module level is followed for ever once something has read it.** Nothing tells it that its last reader has gone, so it keeps following its source, for as long as the page lives. The same holds for one in a service of the root, which lives as long as the app. One made in a component stops with it. So `invalidate()` and `clear()` send its request though the page that shows it is not open. Say when it may ask, with `when`: `resource(fetchCart, { when: () => router.path === '/cart' })`. See [Only on its page](resource.md#only-on-its-page-when).
- **The source function of a `resource` can run more than once for a change.** It fetches once. Keep the source free of side effects.
- **An object key of a `ReactiveMap`** that is state: what reads the map runs again for a change inside the key, and an effect that writes into a key of a map it reads runs without end. Read the map inside `untrack`; the effect then does not run again when the map changes.
- **`persisted`, `entryState` and `ReactiveSet`** have the same limits as in React: see [Known limits](limits.md#browser-values).
- **`$effect` runs in the browser only**, and in a constructor or a field initializer. A write to state that it reads runs it again, and Angular reports an infinite change detection loop if the value never settles.
- **A rune cannot be destructured**, and a `$state` that is assigned in its file, or a `$derived`, cannot be exported as a variable. A `const` object from `$state` can be exported.
- **A `$derived` field can be assigned only inside its class.** The compiler gives it a setter when the class writes `this.name`. An assignment from outside (`instance.total = 5`) throws, where Svelte allows it. Give the class a method that assigns.
- **Import the runes by name**: `import { $state } from …`, or renamed with `as`. Runes reached through `import * as` are not compiled, and say so when they run.
- **A decorator on a rune field** (`@Input() value = $state(0)`) moves to the getter that the field becomes. `$state` in a constructor must be a plain `this.name = $state(…)`.
- **A `$state` field that reads a constructor parameter property is a compile error.** `count = $state(this.svc.start)` with `constructor(private svc: Svc) {}` is refused, because whether it works depends on unrelated plain fields and on `useDefineForClassFields`: it throws a TypeError when the class is made if the setting is `false` and the class has no other field with a value, and the build fails (TS2729) if it is `true`. Set the field in the constructor body, `this.count = $state(this.svc.start)`, or get the service with `inject()`. A `$derived`, `$derived.by` and a function that read it are fine.

## Checked

- **A fresh `ng new` app (Angular 22, zoneless)**, with `ng add @re-runes/angular` from the packed package: it maps `application`, `dev-server` and `unit-test`. In it: a rune field as the target of `[(value)]` on a child that has `model()`, a `@defer (on timer)` block that reads runes, `i18n` attributes with `ng extract-i18n` and a build with `localize` (the translation is in the bundle), a signal form around a `signal` model with a `$derived` over its value, and a spec under `ng test` (Vitest) that checks all of it.
- **A lazy route** (`loadComponent` with a component that uses runes): the lazy chunk is compiled. On the server, with `provideRunesServer()` and a real `renderApplication`, the state of a lazy route that is first loaded while a request renders is guarded, also with a top-level `await` (a test in `packages/angular`).
- **Apps with `zone.js` and NgModules**: a large app, with components that use runes beside `signal()`.
- **A real `ng add`** on two apps (one zoneless, one with `zone.js`).
- **The speed on a very large app:** Super Productivity (a development build) takes 19.7 s with parallel compilation, 27 s without and 21 s without re-runes.

## Signal forms

`form()` takes a `WritableSignal`, and a rune field is not one. Keep the model as a `signal({...})` and read the form from runes: `greeting = $derived(this.f.name().value())`. The rest of a signal form works as it does without re-runes.

## Not tried

- The Angular language service and Nx.
