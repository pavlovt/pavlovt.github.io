# Getting started with Vue

`@re-runes/vue` needs Vue 3.5.12 or later and Vite. The plugin needs Node.js 20.19 or later. Nuxt 4 is tried for server rendering (see [Server rendering](vue-server-rendering.md#nuxt)); webpack is not tried.

## 1. Create an app

Skip this if you have one.

```powershell
npm create vite@latest my-app -- --template vue-ts
```

## 2. Install

```powershell
npm install @re-runes/vue
```

## 3. Add the plugin

In `vite.config.ts`, with `reRunes()` before the Vue plugin, so that it sees your code as you wrote it:

```ts file=vite.config.ts
import vue from '@vitejs/plugin-vue';
import reRunes from '@re-runes/vue/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [reRunes(), vue()],
});
```

Only files that import from `@re-runes/vue` are changed.

## 4. Write a component with state

Create `src/Counter.vue`:

```vue file=src/Counter.vue
<script setup lang="ts">
import { $derived, $state } from '@re-runes/vue';

let count = $state(0);
const double = $derived(count * 2);
</script>

<template>
  <button @click="count++">Clicked {{ count }} times, doubled {{ double }}</button>
</template>
```

In `<script setup>` a `let` that holds `$state` is a `ref`, so a template can assign it. `count++` in the template works.

## 5. Share state between components

State outside a component goes in a file whose name ends in `.rune.ts`. Create `src/cart.rune.ts`:

```ts file=src/cart.rune.ts
import { $state } from '@re-runes/vue';

export const cart = $state({ items: [] as string[] });

export function addApple() {
  cart.items.push('apple');
}
```

And a component that uses it, `src/Cart.vue`:

```vue file=src/Cart.vue
<script setup lang="ts">
import { addApple, cart } from './cart.rune';
</script>

<template>
  <button @click="addApple">Items in cart: {{ cart.items.length }}</button>
</template>
```

Show both in `src/App.vue` and run `npm run dev`.

## 6. Classes

A class can have rune fields. Put it in a `.rune.ts` file, or in any file that imports from `@re-runes/vue`.

```ts file=src/todo.rune.ts
import { $derived, $state } from '@re-runes/vue';

export class Todo {
  done = $state(false);
  text = $state.raw('');
  label = $derived(`${this.done ? '[x]' : '[ ]'} ${this.text}`);
}
```

## Reactive built-ins

`ReactiveMap`, `ReactiveSet`, `ReactiveDate`, `ReactiveURL`, `ReactiveURLSearchParams`, `persisted`, `resource`, `searchParam`, `MediaQuery`, `ReactiveValue`, `createSubscriber` and the window values are in `@re-runes/vue/reactivity` and `@re-runes/vue/reactivity/window`. They are described in [Reactive built-ins](reactivity.md), where React's import path is used: use the Vue one. `resource` is described in [its own page](resource.md). `ReactiveMap` and `ReactiveSet` are Vue's own reactive collections. The rest are built on `@re-runes/core` and reach Vue through a bridge, which follows the browser for as long as the component that made the value lives, and for ever when it is made at module level.

## Redux DevTools and `entryState`

`entryState(name, initial)` of `@re-runes/vue/reactivity` is state that belongs to the current history entry: Back, Forward and a reload bring each entry's value back. It works as [described](reactivity.md#kept-with-the-history-entry-entrystate) for React (it needs the Navigation API), and a template binds it as it binds `persisted`:

```vue file=Note.vue
<script setup lang="ts">
import { $derived } from '@re-runes/vue';
import { entryState } from '@re-runes/vue/reactivity';

const note = entryState('note', '');
const length = $derived(note.current.length);
</script>

<template>
  <textarea v-model="note.current"></textarea>
  <small>{{ length }}</small>
</template>
```

`devtools(state, { name })` of `@re-runes/vue/devtools` shows state in the [Redux DevTools](https://github.com/reduxjs/redux-devtools) browser extension: each change is listed with a snapshot, and jumping to an earlier entry, `Rollback` and `Reset` set the state back in place, so every component that reads it updates:

```ts file=cart-devtools.rune.ts
import { $state } from '@re-runes/vue';
import { devtools } from '@re-runes/vue/devtools';

export const cart = $state({ items: [] as string[], owner: 'ann' });

devtools(cart, { name: 'cart' });
```

Pass an object or an array made by `$state`. A class instance is not shown, and a `$state` number or string is copied when it is passed. It does nothing in production, on the server, or when the extension is not installed. Jumping in the real panel has not been tried by hand; the calls to the extension and the shape of its messages are tested. See [Redux DevTools](inspect.md#redux-devtools) for what is listed.

## TypeScript

Runes are identity functions for the type checker, so `let count = $state(0)` is a `number`. `let on = $state(true)` is a `boolean`. A union of literals needs its type written, as it does for a plain `let`: `$state<'a' | 'b'>('a')` (see [Vue limits](vue-limits.md)).

## For AI coding assistants

An AI coding assistant does not know re-runes from its training, and habits from Svelte or from the framework are wrong here in places. Put this in your project's `AGENTS.md` or `CLAUDE.md`. The page it points to, [Rules for AI coding assistants](vue-ai-rules.md), ships inside the package since 0.14.0.

```text
This project uses re-runes (@re-runes/vue): Svelte 5 runes for Vue. It is newer than most AI training data, and Svelte or Vue habits are wrong here in places.
Before writing or changing code that uses $state, $derived or $effect, read node_modules/@re-runes/vue/docs/vue-ai-rules.md (older versions do not have it: read https://pavlovt.github.io/projects/re-runes/docs/vue-ai-rules/ instead).
The rules that matter most:
- Import the runes by name from '@re-runes/vue'. A $state variable has no .value: write count++, not count.value++.
- Give watch() and composables a getter (() => count), not the variable, which passes only the current value. A composable returns a getter too.
- Never destructure a rune or imported state: read cart.items where you use it.
```

## Next

- [Coming from `ref` and `reactive`](vue-coming-from-ref-reactive.md)
- [Server rendering with Vue](vue-server-rendering.md)
- [Vue limits](vue-limits.md)
