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
- The reactive built-ins of [`reactivity`](reactivity.md): `ReactiveMap`, `ReactiveSet`, `ReactiveDate`, `ReactiveURL`, `ReactiveURLSearchParams`, `MediaQuery`, `persisted`, `resource`, `pages`, `keyed`, `bindResource`, `bindPages`, `fetchClient`, `searchParam`, `createSubscriber` and the window values. Import them from `@re-runes/vue/reactivity` or `@re-runes/angular/reactivity` instead of `@re-runes/react/reactivity`.
- `untrack`, `batch` and `getAbortSignal`.
- A rune is a function that the compiler removes. If a file reaches the browser without being compiled, calling a rune throws an error that says how to set up the plugin.

## One rune file for several frameworks

A store that a React, a Vue and an Angular app share is written once. Import the runes from `@re-runes/core/runes`, and the rest from `@re-runes/core/runes/reactivity` and `@re-runes/core/runes/reactivity/window`:

```ts file=basket.rune.ts
import { $derived, $state } from '@re-runes/core/runes';
import { resource, type Resource } from '@re-runes/core/runes/reactivity';

export interface Line {
  id: string;
  count: number;
}

export class Basket {
  open = $state(false);
  saved: Resource<Line[], Line[]> = $state.raw(
    resource(({ signal }) => fetch('/api/basket', { signal }).then((r) => r.json() as Promise<Line[]>), {
      initial: [],
      when: () => this.open,
    }),
  );
  count = $derived(this.saved.current.reduce((sum, line) => sum + line.count, 0));
}

export const basket = new Basket();
```

The plugin or the builder that compiles the file reads these imports as imports of its own package: `@re-runes/react`, `@re-runes/vue` or `@re-runes/angular`. What the app runs is what it would run if you had written that name. Nothing else has to be set up.

- **Install `@re-runes/core`** where the file is, in the version of the other packages. It gives the editor and TypeScript the types.
- **It has what all three packages have**, so no `$inspect.trace`, `useFactory` or `createContextStore`. A component, a hook or a `.vue` file belongs to one framework: keep it out of the shared folder. A few types are narrower: `ReactiveMap` is a `Map`, and no more is promised.
- **The rules of every compiler hold.** React's is the strictest: state that modules share is in a `*.rune.ts` file, and a `ReactiveMap` or a `resource` in a class is in a rune field. A file that React takes is the safest start. Build the file in each of the apps.
- **The name is read where it is written out**: in an `import`, an `export … from`, an `import()`, an `import('…')` type, `require` and `vi.mock`. A name that is put together (`import(name)`) or written with an escape is not.
- **What differs between the frameworks still differs**: when an effect runs, that a React render reads a snapshot, and that a resource of a module is followed for ever in Vue and Angular (give it [`when`](resource.md#only-on-its-page-when)).
- **The file is source, not a package from npm.** A path to a folder or a package of the same workspace works. What is really in `node_modules` is not compiled, and a rune in it throws an error that says so. In Next.js, name a workspace package in `transpilePackages`.
- **Where the packages are found.** Compiled, the file imports the package of the app's framework. With npm or Yarn workspaces it is found at the root. With pnpm, Vite looks in the app when the shared package does not have it; for Angular, Next.js and the other bundlers, list the framework packages in the `devDependencies` of the shared package too.

### A package's entry for re-runes

A package can have an entry for re-runes for each framework, as [torioki](https://pavlovt.github.io/projects/torioki/docs/re-runes/) has `torioki/re-runes/react`, `torioki/re-runes/vue` and `torioki/re-runes/angular`. In a shared file, leave the framework out:

```ts file=api.rune.ts
import { createClient } from 'torioki';
import { bind } from 'torioki/re-runes';

export const { resource, action } = bind(createClient({ baseURL: '/api' }));
```

The plugin or the builder reads `torioki/re-runes` as the entry for its own framework, in the same places as `@re-runes/core/runes`. This needs torioki 0.31 or later, whose `torioki/re-runes` gives the editor and TypeScript the types.

It holds for every package: a name, or a scope and a name, and then `/re-runes` with nothing after it. A relative path such as `./re-runes` is left alone. A path alias that looks like a package, such as `src/re-runes`, is not told apart from one: give that folder another name, or import it by a relative path.

## What is different

- **React** has no reactive state of its own, so it needs the most from re-runes: while a component renders, state is a read-only snapshot, and there are rules about where a rune can go. Vue and Angular have no snapshots, and state is live everywhere. See [What are runes?](what-are-runes.md) for the React part.
- **Vue** already has `ref` and `reactive`. The runes are the same machinery written as plain variables, so `v-model`, props, `watch` and the Vue devtools see them as ordinary state. See [coming from `ref` and `reactive`](vue-coming-from-ref-reactive.md).
- **Angular** already has signals, which are flat and read as `count()`. A rune field is a signal with a getter and a setter, so templates read `count`, and an object in `$state` is deep. See [coming from signals](angular-coming-from-signals.md).

## How the three are tested

Each package has unit tests of the compiler and of the runtime, and each has an example app (`examples/next` and `examples/vite`, `examples/vue`, `examples/angular`) that runs in a browser against the development server and a production build. React is the oldest and has the most use. Vue and Angular are newer and have had far less use: read [Vue limits](vue-limits.md) and [Angular limits](angular-limits.md) before relying on them.

## Larger apps

Two apps in the repository of [Hino](https://pavlovt.github.io/projects/hino/) keep their state in rune files that React, Vue and Angular share. [How to run them](https://github.com/pavlovt/hino/tree/main/integrations).

| To see | App |
|---|---|
| A store: the rune files of all three frameworks, with `resource` over GraphQL | [store-client](https://github.com/pavlovt/hino/tree/main/integrations/store-client) |
| The store in each framework | [store-react](https://github.com/pavlovt/hino/tree/main/integrations/store-react), [store-vue](https://github.com/pavlovt/hino/tree/main/integrations/store-vue), [store-angular](https://github.com/pavlovt/hino/tree/main/integrations/store-angular) |
| A task tracker: rune files that read with torioki's `query`, tested under the three frameworks | [tracker-client](https://github.com/pavlovt/hino/tree/main/integrations/tracker-client) |
| The whole tracker in React, with React Compiler | [react](https://github.com/pavlovt/hino/tree/main/integrations/react) |
| The same rune files in Vue and in Angular without zone.js | [tracker-vue](https://github.com/pavlovt/hino/tree/main/integrations/tracker-vue), [tracker-angular](https://github.com/pavlovt/hino/tree/main/integrations/tracker-angular) |

The guide for the tracker is [React, Vue and Angular with re-runes and torioki](https://pavlovt.github.io/projects/hino/docs/re-runes/).
