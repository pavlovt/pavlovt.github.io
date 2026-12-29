# Upgrading from an older re-runes

Every change since 0.1.0 that can break code or a setup, newest first. Find the version you have, and read everything above it. Bug fixes that cannot break working code are in the changelog of each package.

All `@re-runes` packages have one version number: upgrade them together.

## 0.15.0

**Check your versions**

- Vue: 3.5.12 or later. Up to 3.5.11, Vue runs an `$effect` during a server render.
- Next.js: `withReRunes` needs 15.0.4 or later.

**`ReactiveMap` with object keys (React and Angular)**

- React: a key read while rendering (`keys()`, `entries()`, `forEach`, iteration) is a read-only snapshot, as a value is. A handler that writes to such a key throws: take the key from the map again, or use the state itself. An effect that iterates entries also runs again for a change inside a key, and one that writes to the keys it iterates must iterate `keys()`.
- In Angular, what reads such a map runs again for a change inside an object key too. There an effect that writes into a key of a map it reads runs without end, also when it iterates `keys()`: read the map inside `untrack`, and the effect then does not run again when the map changes.

**React and Vue**

- The Vite plugin is a list of two plugins. It goes into `plugins` as before, but `reRunes().name` is gone.

**Vue and Angular**

- `stop()` of `$effect.root` stops the effects first, and then runs the root's cleanup. Change a cleanup that expects the effects to be still running.
- Vue: the entry that server builds import is `@re-runes/vue/internal/guarded`, no longer `@re-runes/vue/guarded`. Build the server code again.

**Names that are gone**

- React: `@re-runes/react/devtools` has `devtools` and `DevtoolsOptions` alone.
- React: the ESLint rule `re-runes/no-shared-call-in-render`, which reported nothing, is removed. Take it out of a config that names it.
- Vue: `@re-runes/vue/vite` has no type `ReRunesPlugin`. Use `ReturnType<typeof reRunes>` where you named it.
- `Persisted` has no `reload()` and takes no function as its key, and `ReactiveURLSearchParams` has no static `attach` and `follow`. No page named them.

## 0.14.0

**State**

- State that a module body makes is module state, also when the module first runs during a render (a `.rune` module in React, a lazy route in Angular). Writing to it in a server render is refused.
- A method read from deep state is no longer bound to it: `const { push } = list; push(2)` and `setTimeout(state.tick)` lose `this`. Call the method on the object, or bind it: `state.inc.bind(state)`.
- State holds the object behind a handle such as `new Proxy(live, {})`, not the handle: `state.x === handle` is false.

**`resource`**

- A source value that holds a `RegExp`, a `URLSearchParams`, an `Error`, or an object without data of its own is refused. Put the fields that matter into the source.
- `max: NaN` means the default of 50.
- `dehydrate()` gives only answers that were fetched or set, not an `initial` value.

**Compile errors**

- A class field with `$state` or `$state.raw` that reads a constructor parameter property (Vue, Angular). Use `inject()`, or assign in the constructor.
- A rune that is not called, such as `const s = $state`, and `$inspect(a).with` that is not called.
- React: `persisted`, `resource`, `searchParam` or `entryState` at the top level of a plain file, and `new R.ReactiveMap()` in a helper or a class field. Rename the file to `.rune.ts`, or move the call into a function.

**Angular**

- A signal that only a cleanup reads no longer runs the effect or the `computed` again.
- `$inspect` and the development warnings are off in a production build for the browser.

**Vue**

- A value assigned to a `$derived` stands only until the computation runs again.

**Versions**

- React: `@tanstack/react-query` 5.8.2 or later.

## 0.13.0

**`resource`**

- A fetcher that rejects with `undefined` sets `error` to an `Error`, where it counted as a success.
- `load()` whose request was replaced waits for the newest one and gives its data.
- A fetcher alone follows no state: pass the state as the source. A fetcher alone that calls `getAbortSignal()` fails: use the `signal` of its context.
- A source value without a JSON form (a `Map`, a `Set`, a function, a symbol, a `BigInt`) is refused, and the cache keys of values with `undefined`, `NaN` or `Infinity` changed.
- Its types need TypeScript 5.4 or later.

**Vue and Angular**

- `typeof n` in a type, for a rune `n` that is assigned somewhere, is the type of its value. Adjust a type that counted on the handle.

**Versions**

- The framework packages depend on `@re-runes/core` and `@re-runes/transform` at exactly their own version.
- Angular: TypeScript below 7.

## 0.11.2

- Vue and Angular: `$state` or `$derived` in a constructor that is not a plain `this.name = …` is a compile error.
- Vue: runes in the plain `<script>` of a component that also has `<script setup>` are a compile error. Move them into `<script setup>`.

## 0.10.0

- Vue: in a server build, a write to state that a module made, while a component renders, throws.
- Angular: TypeScript compiles in parallel, and reports type errors from the worker.

## 0.9.0

- `Object.freeze`, `Object.seal`, `Object.preventExtensions` and `Object.setPrototypeOf` on `$state` throw a `TypeError`.
- React: a `$derived` that reads a window value, a reactivity import or a barrel to shared state is a compile error.

## 0.2.0

- React: in development, a write to shared state while a component renders throws. A component below the top level of a file that reads shared state, and a reactive `Map` or `Set` in a plain field of a class with runes, are compile errors.
- React: the ESLint rule `no-shared-call-in-render` is deprecated.
