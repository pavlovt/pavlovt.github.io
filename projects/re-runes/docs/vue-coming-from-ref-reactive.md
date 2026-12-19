# Coming from `ref` and `reactive`

re-runes for Vue writes `ref`, `reactive`, `computed` and `watchEffect` for you. What it makes is Vue's own state, so `v-model`, props, `watch` and the Vue devtools see it like any other. You can use both in one component.

## What each rune becomes

| You write | Vue gets |
|---|---|
| `let x = $state(v)` | `ref`. In `<script setup>` a `let` is always a ref, so that a template can assign it |
| `const x = $state({…})` | `reactive` |
| `$state.raw(v)` | `shallowRef` |
| `$derived(e)`, `$derived.by(fn)` | `computed`. One that is assigned keeps the assigned value until what it reads changes |
| `$effect(fn)` | `watchEffect` that runs after the DOM changes, with the cleanup `fn` returns |
| `$effect.pre(fn)` | the same, before the DOM changes |
| `$effect.root(fn)` | an effect scope that no component owns. It returns what stops it |
| `$state.snapshot(x)` | a plain copy |
| `$inspect(a, b)` | logs in development, and `.with(fn)` calls `fn` |

## What you stop writing

| Vue | re-runes |
|---|---|
| `const count = ref(0)`, `count.value++` in script, `count++` in the template | `let count = $state(0)`, `count++` everywhere |
| `const state = reactive({ items: [] })` | `const state = $state({ items: [] })` |
| `const double = computed(() => count.value * 2)` | `const double = $derived(count * 2)` |
| `watchEffect(() => { … })` | `$effect(() => { … })`, which tracks the same way |
| `shallowRef(x)` | `$state.raw(x)` |
| `toRaw(state)` | `$state.snapshot(state)`, a plain copy |
| a Pinia store for state that several components share | an exported `$state` in a `.rune.ts` file |

## What differs from plain Vue

- **No `.value`.** A variable declared with `$state` is read and assigned by name. A `ref` that Vue gives you (a template ref, the result of `useRoute`) keeps its `.value`.
- **A rune cannot be destructured.** `const { items } = $state(…)` is an error, as in Svelte, because the variable would lose its connection.
- **Exports.** A `$state` that is assigned in its file, or a `$derived`, cannot be exported as a variable, because the importer would read a copy. Export an object with getters, or functions. A `const` object from `$state` can be exported, and importers share it.
- **Effects.** `$effect` runs in the browser only, after the DOM has changed. On the server a component's effects do not run, as in Vue.

## What stays as it is

Props, emits, slots, `v-model`, `provide` and `inject`, the router and the `watch` function are Vue's, and you use them as before. State from a rune can be passed as a prop, bound with `v-model` and watched.

## Next

- [Getting started with Vue](vue-getting-started.md)
- [`$derived` and `$effect`](vue-derived-and-effect.md)
- [Vue limits](vue-limits.md)
