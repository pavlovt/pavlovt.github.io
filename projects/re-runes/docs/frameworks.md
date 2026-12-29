# React, Vue and Angular

re-runes has one package for each framework. They share the runes, the compiler and the runtime that holds state, so a rune means the same in all of them. What differs is how the result reaches the framework.

| | `@re-runes/react` | `@re-runes/vue` | `@re-runes/angular` |
|---|---|---|---|
| Framework | React 19 | Vue 3.5.12 and later | Angular 22 and later |
| Where runes go | function components, hooks, `*.rune.ts` | `<script setup>`, `*.rune.ts` | class fields and constructors, `*.rune.ts` |
| Turns `$state` into | a hook over core's signals | `ref`, `reactive`, `shallowRef` | `signal`, with accessors on a class |
| Turns `$derived` into | `useMemo`-like, follows what it reads | `computed` | `computed`, or `linkedSignal` when assigned |
| Turns `$effect` into | `useEffect`, after the screen updates | `watchEffect`, after the DOM changes | `afterRenderEffect`, after rendering |
| Build integration | a plugin for Next.js, Vite, Rollup, esbuild, webpack, Rspack | a Vite plugin | builders for `angular.json` (build, dev server, karma, unit-test, and the webpack ones), added by `ng add` |
| Request guard on the server | yes | yes | yes |
| ESLint plugin | yes | no | no |
| Start here | [Next.js](getting-started-nextjs.md), [Vite](getting-started-vite.md) | [Getting started](vue-getting-started.md) | [Getting started](angular-getting-started.md) |

## What is the same

- `$state`, `$derived`, `$effect`, `$state.raw`, `$state.snapshot`, `$derived.by`, `$effect.pre`, `$effect.root` and `$inspect`, with the same meaning as in Svelte 5.
- State in a `*.rune.ts` file is shared by every component that imports it, with no provider.
- Classes with rune fields.
- The reactive built-ins of [`reactivity`](reactivity.md): `ReactiveMap`, `ReactiveSet`, `ReactiveDate`, `ReactiveURL`, `ReactiveURLSearchParams`, `MediaQuery`, `persisted`, `resource`, `searchParam`, `createSubscriber` and the window values. Import them from `@re-runes/vue/reactivity` or `@re-runes/angular/reactivity` instead of `@re-runes/react/reactivity`.
- `untrack`, `batch` and `getAbortSignal`.
- A rune is a function that the compiler removes. If a file reaches the browser without being compiled, calling a rune throws an error that says how to set up the plugin.

## What is different

- **React** has no reactive state of its own, so it needs the most from re-runes: while a component renders, state is a read-only snapshot, and there are rules about where a rune can go. Vue and Angular have no snapshots, and state is live everywhere. See [What are runes?](what-are-runes.md) for the React part.
- **Vue** already has `ref` and `reactive`. The runes are the same machinery written as plain variables, so `v-model`, props, `watch` and the Vue devtools see them as ordinary state. See [coming from `ref` and `reactive`](vue-coming-from-ref-reactive.md).
- **Angular** already has signals, which are flat and read as `count()`. A rune field is a signal with a getter and a setter, so templates read `count`, and an object in `$state` is deep. See [coming from signals](angular-coming-from-signals.md).

## How the three are tested

Each package has unit tests of the compiler and of the runtime, and each has an example app (`examples/next` and `examples/vite`, `examples/vue`, `examples/angular`) that runs in a browser against the development server and a production build. React is the oldest and has the most use. Vue and Angular are newer and have had far less use: read [Vue limits](vue-limits.md) and [Angular limits](angular-limits.md) before relying on them.
