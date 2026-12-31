# Rules for AI coding assistants (Vue)

This page is for an AI coding assistant, or a person, who writes code with `@re-runes/vue`. The library is newer than most training data, and habits from Svelte or from plain Vue are wrong here in places. Read the rules first. Each one links to the page with the detail.

## Setup

```powershell
npm install @re-runes/vue
```

It needs Vue 3.5.12 or later, and Vite. Put the plugin before the Vue plugin. Only files that import from `@re-runes/vue` are compiled.

```ts file=vite.config.ts
import vue from '@vitejs/plugin-vue';
import reRunes from '@re-runes/vue/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [reRunes(), vue()],
});
```

Import the runes by name from `@re-runes/vue`, and the reactive built-ins from `@re-runes/vue/reactivity`. With `createSSRApp`, add `.use(hydration)`, with `hydration` from `@re-runes/vue`. See [Getting started with Vue](vue-getting-started.md).

## Rules

1. **Set up the plugin and import the runes by name.** `import * as` is not compiled, and a missing plugin throws `$state ran without being compiled` at run time. [More](vue-getting-started.md)
2. **A `$state` variable has no `.value`.** Write `count++` and `count = 0` in the script, as in the template. `count.value++` is a TypeScript error, and at run time it throws. A ref that Vue gives you, such as a template ref, keeps its `.value`. [More](vue-coming-from-ref-reactive.md#what-differs-from-plain-vue)
3. **Give `watch` and composables a getter, not the variable.** `watch(count, …)` passes only the current value: Vue warns `Invalid watch source` in development and the watcher never runs. A composable that gets the value never sees a change (silent). Use `watch(() => count, …)` or `useFetch(() => url)`. A composable gives a rune back through a getter, `return { get slug() { return slug; } }`: `return slug` gives the value once (silent). An object from `const x = $state({…})` can be passed as it is. [More](vue-derived-and-effect.md#derived)
4. **Never destructure a rune, or state you import in setup.** `const { name } = $state({ name: '' })` is a compile error. `const { count } = cart` copies a number once, as in plain Vue (silent). Read `cart.count` where you use it. [More](vue-limits.md#in-code)
5. **Do not export a `let` `$state` that the file assigns, or a `$derived`.** It is a compile error. Export a `const` `$state` object, getters or functions. [More](vue-coming-from-ref-reactive.md#what-differs-from-plain-vue)
6. **Runes go in `<script setup>`, or in a `.ts` or `.js` file that imports `@re-runes/vue`, named `*.rune.ts` by convention.** Not in the plain `<script>` of a component that also has `<script setup>`: that is a compile error. `var` is an error too, and so is a rune in a statement with more than one variable, or one that is not the initial value of a variable or class field, such as `return $derived(…)`. [More](vue-limits.md#in-code)
7. **Declare with `let` what you assign, in the template too, and write the type of a union of literals:** `let view = $state<'list' | 'grid'>('list')`. Otherwise `vue-tsc` reports a type error in the template. [More](vue-limits.md#in-code)
8. **Use `$state.snapshot(x)` for a plain copy** for `structuredClone`, a request body or the JSON of a class instance. `structuredClone` of reactive state throws, and `toRaw` gives the live object, not a copy. [More](vue-forms.md#mistakes-to-avoid)
9. **In a class, only rune fields are reactive.** A plain field is silent. A `$derived` field is assigned only inside its class: from outside it throws. `JSON.stringify` leaves out rune fields, so give the class `toJSON` or use `$state.snapshot`. [More](vue-limits.md#in-code)
10. **Change a `$state.raw` value (a `shallowRef`) by assigning a new one.** `rows.push(1)` shows nothing (silent). [More](vue-coming-from-ref-reactive.md)
11. **`$effect` is not `watch`.** It runs once at the start, then after every change, with no previous value. Use `watch(() => x, (now, before) => …)` for the old value. At module level put an effect in `$effect.root`: a bare one never stops, and development warns. [More](vue-derived-and-effect.md#effect)
12. **Effects do not run on the server.** Do server work in setup (silent). [More](vue-server-rendering.md)
13. **State in a module is shared by every request on the server.** Keep one user's state in `createContextStore`. A write to module state while a request renders throws. [More](vue-server-rendering.md#a-store-per-request)
14. **Fetch with `resource(source, fetcher)` from `@re-runes/vue/reactivity`, not with `$effect` and `fetch`.** The source is a getter. After a write, `set(value)` shows a whole answer and `update(fn)` changes a part of it. After an `await` name what the data belongs to, `set(value, { for: id })`: without it the answer lands on the page that is open now (silent). When two writes can overlap, or the user can sign out meanwhile, call `const write = data.begin()` before the request and `write.set(answer)` after it, and `invalidate()` if that gives `false`. Give resources that change together a `resourceGroup('…')` in `groups`, and call its `invalidate()` or `clear()`. A resource made at module level is followed for ever once read, and then asks after each `invalidate()` or `clear()`: give it `{ when: () => … }`, the page or the state for which it may ask. For the data of a user give the group `{ clearOnRestore: true, tabs: 'my-app/visitor' }`, so that a page from the back/forward cache and other tabs are cleared too. [More](resource.md#writing-data) With one server for most of them, bind the client once (`export const resource = bindResource(fetchClient({ baseURL: '/api' }))` in a file of the app) and write `resource<Todo[]>(() => ({ url: '/todos', query: { done } }))`: the source gives the call, which must be plain data. A list that grows is `pages(source, fetcher, { next })` with `more()` and `hasMore`, not an array that you push to.

## Samples

Rules 2, 3 and 7: no `.value`, a getter for `watch`, a typed union.

```vue file=src/Counter.vue
<script setup lang="ts">
import { watch } from 'vue';
import { $derived, $state } from '@re-runes/vue';

let count = $state(0); // `count++`, never `count.value++`
let view = $state<'list' | 'grid'>('list'); // write the union, or the template cannot assign 'grid'
const double = $derived(count * 2);

watch(() => count, (now, before) => console.log(before, now)); // a getter, not `watch(count, …)`
</script>

<template>
  <button @click="count++">{{ count }} doubled is {{ double }}</button>
  <button @click="view = 'grid'">{{ view }}</button>
</template>
```

Rule 5: a `const` object is exported as it is, a variable that is assigned goes behind getters.

```ts file=src/cart.rune.ts
import { $derived, $state } from '@re-runes/vue';

export const cart = $state({ items: [] as string[] }); // a const object can be exported
let owner = $state('ann'); // assigned below, so it cannot be exported as it is
const count = $derived(cart.items.length);

export const info = {
  get owner() {
    return owner;
  },
  get count() {
    return count;
  },
  rename(name: string) {
    owner = name;
  },
};
```

Rules 4 and 8: no destructuring, a snapshot for the request body.

```vue file=src/Cart.vue
<script setup lang="ts">
import { $state } from '@re-runes/vue';
import { cart, info } from './cart.rune';

const form = $state({ name: '' }); // not `const { name } = $state(…)`, a compile error
// Not `const { items } = cart`: setup runs once, so `items` would never change.

function save() {
  fetch('/api/save', { method: 'POST', body: JSON.stringify($state.snapshot(form)) });
}
</script>

<template>
  <input v-model="form.name" />
  <button @click="save">{{ cart.items.length }} items for {{ info.owner }}</button>
</template>
```

## Warnings of the browser in the terminal

re-runes warns in the browser's console, in development, and every such warning starts with `re-runes: `. You do not see that console. Read the dev server's output: the warning is there when Vite forwards it:

- **Vite 8:** on its own when Vite detects an AI assistant. Without that: `server: { forwardConsole: true }`.
- **Vite 5 to 7:** the re-runes plugin does it when an AI assistant runs the server. It reads `AI_AGENT` and the variables of the common assistants; if yours sets none, start the server with `AI_AGENT=1`.

## What differs from Svelte

- `$inspect.trace` in a `$derived.by` is a compile error. A `$derived` field cannot be assigned from outside its class.
- Two `$state` of one object are one state. `$effect.pre` is batched. `$effect.tracking()` is true in render.
- A class cannot have both `n` and `#n` as rune fields.

## What differs from Vue habits

- There is no `ref()` or `.value`. In `<script setup>` a `let` `$state` is a ref and a `const` `$state({…})` is a reactive.
- `computed` is `$derived`, `watchEffect` is `$effect`, `shallowRef` is `$state.raw` and `toRaw` is `$state.snapshot`.
- Shared state needs no Pinia: export it from a `.rune.ts` file. It is a convention here, not a compile error.
- Props, emits, `v-model`, `provide` and `inject` and the router stay as they are.
- A `Map` or `Set` in `$state` is reactive here, because Vue's own is.

See [Coming from `ref` and `reactive`](vue-coming-from-ref-reactive.md) and [Vue limits](vue-limits.md).

## Paste into AGENTS.md or CLAUDE.md

```text
This project uses re-runes (@re-runes/vue): Svelte 5 runes for Vue. It is newer than most AI training data, and Svelte or Vue habits are wrong here in places.
Before writing or changing code that uses $state, $derived or $effect, read node_modules/@re-runes/vue/docs/vue-ai-rules.md (older versions do not have it: read https://pavlovt.github.io/projects/re-runes/docs/vue-ai-rules/ instead).
The rules that matter most:
- Import the runes by name from '@re-runes/vue'. A $state variable has no .value: write count++, not count.value++.
- Give watch() and composables a getter (() => count), not the variable, which passes only the current value. A composable returns a getter too.
- Never destructure a rune or imported state: read cart.items where you use it.
```
