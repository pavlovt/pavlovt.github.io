# Vue limits

What `@re-runes/vue` does not do, or does differently from what you might expect. It and `@re-runes/angular` are newer than `@re-runes/react`, which has had much more use.

## Not available

- **`$inspect.trace` in a `$derived.by`** is a compile error: Vue tells a watcher what triggered it, and a `computed` has no such hook here. It works in `$effect` and `$effect.pre` (see [`$derived` and `$effect`](vue-derived-and-effect.md#inspecttrace)), and it needs the development build of Vue. `$effect.tracking()` works: it is `true` while an effect, a `$derived`, a `watch` source or a render reads it, and `false` elsewhere and inside `untrack`. It reads an internal of Vue 3.5 (the link that a tracked read leaves on a ref), so a later Vue may need a change here.
- **Redux DevTools** shows an object or an array made by `$state`, not a class instance (its fields are accessors that Vue's snapshot does not list). `entryState` works.
- **No ESLint plugin.** None of the React rules apply, and no Vue rule has been found to be needed.

## Build tools

- **Vite only.** The request guard needs the plugin to know that it builds for the server (Vite's `ssr`, which Nuxt sets). Nuxt 4 is tried (see [Server rendering](vue-server-rendering.md#nuxt)); webpack is not.
- A file is changed only if it imports from `@re-runes/vue`.
- A file imported with a query of your own (`./work.ts?name`) is not compiled, and a rune in it throws. Put the runes in a `*.rune.ts` file that it imports.
- Source maps are produced and have not been checked in a browser.
- In the Vite dev server, an edit of a rune file that holds state, or of a file that it imports, reloads the page. The file runs again with its initial state, and an update would leave the page without what it had loaded.

## In code

- **`vue-tsc` and literal unions.** A `let` with a union type that is given a value of one member, `let mode: 'a' | 'b' = $state('a')`, is the constant `'a'` in a template, as for a plain `let`, so `@click="mode = 'b'"` is a type error in the editor. Write `$state<'a' | 'b'>('a')`. `$state(true)` and `$state(false)` need nothing: they are a `boolean`.
- **A rune cannot be destructured**, and a `$state` that is assigned in its file, or a `$derived`, cannot be exported as a variable.
- **A `$derived` field can be assigned only inside its class.** The compiler gives it a setter when the class writes `this.name`. An assignment from outside (`instance.total = 5`) throws, where Svelte allows it. Give the class a method that assigns.
- **A `$state` field that reads a constructor parameter property is a compile error.** `count = $state(this.svc.start)` with `constructor(private svc: Svc) {}` is refused, because whether it works depends on unrelated plain fields and on `useDefineForClassFields`: it throws a TypeError when the class is made if the setting is `false` and the class has no other field with a value, and the build fails (TS2729) if it is `true`. Set the field in the constructor body, `this.count = $state(this.svc.start)`. A `$derived`, `$derived.by` and a function that read it are fine.
- **Import the runes by name**: `import { $state } from …`, or renamed with `as`. Runes reached through `import * as` are not compiled, and say so when they run.
- **A component with both `<script>` and `<script setup>`** has only `<script setup>` compiled. Runes in the plain `<script>` are a compile error: move them into `<script setup>` or a `*.rune.ts` file.
- **No `document` means the server.** The runtime tells the server from the browser by `typeof document === 'undefined'`, not by `window`. In a web worker, or a Node unit test without a DOM (no jsdom or happy-dom), a `resource` never fetches and stays `loading`, `persisted` and the browser values (`MediaQuery`, the window values) show their fallback and read no storage, and a search parameter cannot be set. Give the test a DOM, or run the code in the browser. Or [say that the test is a browser](resource.md#tests-without-a-dom), for `resource` and `persisted`.
- **A list of `pages` is asked for again page by page.** A refetch, an `invalidate()` or a stale start costs one request for each page that is shown. There is no window of pages, and no page before the first. [More](resource.md#a-list-that-grows-pages)
- **A family of `keyed` keeps every resource that was read.** Nothing tells it here that the last reader of one has gone, so `max`, also `max: 0`, drops only those that were never read, and the others follow their sources for the life of the page. Development warns once when more than `max` were read. For the data of a prop, make the resource in the component, with the prop in its source. [More](resource.md#a-resource-for-each-key-keyed)
- **Putting back an old answer undoes an `update()` that came meanwhile** (**silent**). `begin()` orders only the writes that began with it. If an optimistic write is refused and its `set()` puts the old list back, an item that `update()` or a plain `set()` added while the request ran is gone until the next fetch. Call `invalidate()` after it, or take back your own change with `update()`. [More](resource.md#writing-data)
- **A call of a bound resource is plain data.** With `bindResource`, the call that the source gives is the key of its answer, so a `URL`, a `Headers` object, a `FormData` or a `URLSearchParams` in it throws, naming the resource. Give the URL as a string and the query as an object. `fetchClient` sends a body as JSON or as a string, so it uploads no file: a write is a plain function with `fetch`. It has no retries, no time limit and no cache of its own; [getby](resource.md#getby) has them.
- **Values made at module level never stop following.** A browser value (`innerWidth`, `online`, `screenLeft`), a `Persisted` or a `resource` that is made outside a component keeps its listeners and its timers for the life of the page. One that a component makes stops with that component.
- **The request guard checks the objects that re-runes makes.** `toRaw`, `markRaw`, a `shallowRef` inside state, a `reactive` imported from `vue`, a list that a package outside the server bundle gives out, and state made after an `await` inside an async helper that a module body calls are not reached. A `.vue` file gets no module markers (the `<script setup>` of a component makes its state per request), so state made at the top level of a plain `<script>` is not covered when the file first loads during a request. A module that imports no rune and nothing from `/reactivity` is not marked either. The list is in [Server rendering](vue-server-rendering.md#what-the-guard-cannot-reach).
- **Effects** run in the browser only, after the DOM changes. `$effect.pre` runs before.
- **Where it differs from Svelte** (from the port of Svelte's rune samples): two `$state` of one object are one state, because that is Vue's `reactive`; `$effect.pre` is batched; a class cannot have a public rune field `n` and a private `#n` together.
- **`devtools()` copies the whole state on each change**, in development only. Leave it off for very large state.
- **`persisted`, `entryState` and `ReactiveSet`** have the same limits as in React: see [Known limits](limits.md#browser-values).
- **Vue devtools.** Accessors on a class prototype may show as nothing in the devtools.
- **A `resource` made at module level is followed for ever once something has read it.** Vue does not say when the last reader of a value has gone, so the resource keeps following its source, for as long as the page lives. One made in `setup` stops with its component. So `invalidate()` and `clear()` send its request though the page that shows it is not open. Say when it may ask, with `when`: `resource(fetchCart, { when: () => router.path === '/cart' })`. See [Only on its page](resource.md#only-on-its-page-when).

## Not tried

- Nuxt beyond a small app, and webpack. The request guard is tested with `renderToString` and in a Nuxt build, and hydration in jsdom.
