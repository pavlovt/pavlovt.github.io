# The public API

From version 1.0, what this page lists stays for all of 1.x. Until then a minor version can still change it: see [upgrading](upgrading.md).

There are three kinds:

- **Public exports and build tools** are what you import or configure yourself. They follow semantic versioning: a listed name keeps working, and its types do not change in a way that breaks code that type-checked.
- **For compiled code only** are the names that compiled output imports. Code compiled by one 1.x version runs on the runtime of the same or a later 1.x version, so a library can ship compiled code. Do not import these names yourself.
- **Internal** entries are parts of re-runes for its own packages. They can change in any version.

## The runes

| form | React | Vue | Angular |
| :-- | :-- | :-- | :-- |
| `$state`, `$state.raw`, `$state.snapshot` | yes | yes | yes |
| `$derived`, `$derived.by` | yes | yes | yes |
| `$effect`, `$effect.pre`, `$effect.root`, `$effect.tracking` | yes | yes | yes |
| `$inspect`, `$inspect(…).with` | yes | yes | yes |
| `$inspect.trace` | yes | yes | no |

Also promised:

- Runes are imported from the package by name, for example from `@re-runes/react`.
- State that modules share goes in files named `*.rune.ts`, `*.rune.tsx`, `*.rune.js`, `*.rune.jsx` and their `.mjs`, `.cjs`, `.mts` and `.cts` forms.
- The rules for AI coding assistants are in `node_modules` at `@re-runes/react/docs/ai-rules.md`, `@re-runes/vue/docs/vue-ai-rules.md` and `@re-runes/angular/docs/angular-ai-rules.md`.
- What `persisted` wrote to storage stays readable.
- Warnings start with `re-runes: `.

## Public exports

### `@re-runes/react`

The `react-server` form of this entry has the same names.

- `$state`
- `$derived`
- `$effect`
- `$inspect`
- `untrack`
- `batch`
- `getAbortSignal`
- `useFactory`
- `useKeepPrevious`
- `createContextStore`
- type `StoreProviderProps`

### `@re-runes/vue`

- `$state`
- `$derived`
- `$effect`
- `$inspect`
- `untrack`
- `batch`
- `getAbortSignal`
- `createContextStore`
- `hydration`

### `@re-runes/angular`

- `$state`
- `$derived`
- `$effect`
- `$inspect`
- `untrack`
- `batch`
- `getAbortSignal`
- `provideRunes`

### `@re-runes/angular/server`

- `provideRunesServer`

### `@re-runes/react/reactivity`, `@re-runes/vue/reactivity`, `@re-runes/angular/reactivity`

See [reactivity](reactivity.md) and [`resource`](resource.md). `bindResource`, `fetchClient` and `HttpError` are in [With an HTTP client](resource.md#with-an-http-client). `pages` is in [A list that grows](resource.md#a-list-that-grows-pages), and `keyed` in [A resource for each key](resource.md#a-resource-for-each-key-keyed). `Persisted`, `Resource`, `Pages`, `ResourceGroup` and `SearchParam` are what `persisted`, `resource`, `pages`, `resourceGroup`, `searchParam` and `entryState` give; making one with `new`, and testing with `instanceof`, are not promised.

- `ReactiveMap`
- `ReactiveSet`
- `ReactiveDate`
- `ReactiveURL`
- `ReactiveURLSearchParams`
- `MediaQuery`
- `ReactiveValue`
- `Persisted`
- `Resource`
- `Pages`
- `ResourceGroup`
- `SearchParam`
- `persisted`
- `resource`
- `resourceGroup`
- `pages`
- `bindPages`
- `keyed`
- `bindResource`
- `fetchClient`
- `HttpError`
- `searchParam`
- `entryState`
- `createSubscriber`
- type `PersistedOptions`
- type `PersistedStorage`
- type `ResourceOptions`
- type `ResourceClient`
- type `BoundResource`
- type `BoundPages`
- type `PagesOptions`
- type `PageContext`
- type `Keyed`
- type `KeyedOptions`
- type `FetchCall`
- type `FetchClientOptions`
- type `ResourceContext`
- type `ResourceDehydrated`
- type `ResourceLoadOptions`
- type `ResourceGroupOptions`
- type `ResourceGroupWrite`
- type `ResourceWrite`
- type `ResourceIdle`
- type `SearchParamOptions`

### `@re-runes/react/reactivity/window`, `@re-runes/vue/reactivity/window`, `@re-runes/angular/reactivity/window`

- `innerWidth`
- `innerHeight`
- `outerWidth`
- `outerHeight`
- `scrollX`
- `scrollY`
- `screenLeft`
- `screenTop`
- `online`
- `devicePixelRatio`

### `@re-runes/react/devtools`, `@re-runes/vue/devtools`, `@re-runes/angular/devtools`

- `devtools`
- type `DevtoolsOptions`

### `@re-runes/react/query`

See [TanStack Query](tanstack-query.md).

- `createQuery`
- `createMutation`
- `setQueryClient`
- type `CreateQueryOptions`
- type `CreateMutationOptions`
- type `QueryState`
- type `MutationState`

### `@re-runes/react/next/navigation`

- `useSearchParam`
- type `UrlParam`
- type `SearchParamOptions`

### `@re-runes/core/runes`

For a rune file that several frameworks compile: see [One rune file for several frameworks](frameworks.md#one-rune-file-for-several-frameworks). Its `/reactivity` and `/reactivity/window` are below.

- `$state`
- `$derived`
- `$effect`
- `$inspect`
- `untrack`
- `batch`
- `getAbortSignal`

### `@re-runes/core/runes/reactivity`

- `ReactiveMap`
- `ReactiveSet`
- `ReactiveDate`
- `ReactiveURL`
- `ReactiveURLSearchParams`
- `MediaQuery`
- `ReactiveValue`
- `persisted`
- `resource`
- `resourceGroup`
- `pages`
- `bindPages`
- `keyed`
- `bindResource`
- `fetchClient`
- `HttpError`
- `searchParam`
- `entryState`
- `createSubscriber`
- type `BoundResource`
- type `BoundPages`
- type `PagesOptions`
- type `PageContext`
- type `Keyed`
- type `KeyedOptions`
- type `FetchCall`
- type `FetchClientOptions`
- type `Persisted`
- type `PersistedOptions`
- type `PersistedStorage`
- type `Resource`
- type `Pages`
- type `ResourceContext`
- type `ResourceDehydrated`
- type `ResourceLoadOptions`
- type `ResourceGroup`
- type `ResourceGroupOptions`
- type `ResourceClient`
- type `ResourceGroupWrite`
- type `ResourceIdle`
- type `ResourceOptions`
- type `ResourceWrite`
- type `SearchParam`
- type `SearchParamOptions`

### `@re-runes/core/runes/reactivity/window`

- `innerWidth`
- `innerHeight`
- `outerWidth`
- `outerHeight`
- `scrollX`
- `scrollY`
- `screenLeft`
- `screenTop`
- `online`
- `devicePixelRatio`

### `@re-runes/core/testing`

For tests alone: see [Tests without a DOM](resource.md#tests-without-a-dom).

- `testAsBrowser`

## Build tools

Each plugin entry gives a function. Those of `@re-runes/react` take `include` and `exclude`, as in [Add the plugin](getting-started-vite.md#3-add-the-plugin). What it returns goes into the tool's `plugins`; how many plugins that is, and what each does, is not promised. With `require`, the function is `require(…).default`.

### `@re-runes/react/vite`, `@re-runes/react/rollup`, `@re-runes/react/esbuild`, `@re-runes/react/webpack`, `@re-runes/react/rspack`

- `default`

### `@re-runes/vue/vite`

- `default`

### `@re-runes/react/next`

- `withReRunes`

### `@re-runes/react/node`

A loader for [Node.js without a bundler](getting-started-vite.md#nodejs-without-a-bundler): `node --import @re-runes/react/node`. It gives no names.

### `@re-runes/react/eslint`

The plugin is used under the name `re-runes`, and its rules take no options. See [ESLint plugin](eslint.md).

- `default`

Rules: `no-factory-in-render`, `no-snapshot-mutation`
Configs: `recommended`

### `@re-runes/angular/builders.json`

The builders of `angular.json`. `browser`, `webpack-dev-server` and `webpack-karma` are kept as long as the Angular in use has the webpack builders they stand in for.

- `application`
- `dev-server`
- `karma`
- `unit-test`
- `browser`
- `webpack-dev-server`
- `webpack-karma`

### `@re-runes/angular/collection.json`

What `ng add` runs.

- `ng-add`

## For compiled code only

### `@re-runes/react/internal`

- `accessors`
- `assertNotRendering`
- `computed`
- `derivedField`
- `effect`
- `effectRoot`
- `field`
- `fresh`
- `inspect`
- `isTracking`
- `lazy`
- `moduleStart`
- `moduleEnd`
- `moduleWait`
- `moduleResume`
- `proxy`
- `raw`
- `rawField`
- `snapshot`
- `state`
- `trace`
- `update`
- `updatePre`
- `useDerivedRune`
- `useEffectRune`
- `useInspectRune`
- `useModuleFunction`
- `useModuleRune`
- `usePreEffectRune`
- `useRawRune`
- `useRuneScope`
- `useStateRune`
- `useWritableDerivedRune`
- `withRunes`
- type `StateRune`
- type `DerivedRune`
- type `RuneScope`

### `@re-runes/vue/internal`

- `effect`
- `effectPre`
- `effectRoot`
- `inspect`
- `snapshot`
- `trace`
- `tracking`
- `writableDerived`

Own use: `batch`, `getAbortSignal`, `untrack`

### `@re-runes/vue/internal/guarded`

What a server build imports.

- `listSource`
- `ref`
- `shallowRef`
- `reactive`
- `computed`
- `markRaw`
- `moduleStart`
- `moduleEnd`
- `moduleWait`
- `moduleResume`

### `@re-runes/angular/internal`

- `ref`
- `shallowRef`
- `reactive`
- `computed`
- `writableDerived`
- `effect`
- `effectPre`
- `effectRoot`
- `snapshot`
- `inspect`
- `tracking`
- `moduleStart`
- `moduleEnd`
- `moduleWait`
- `moduleResume`

Own use: `batch`, `getAbortSignal`, `untrack`, `lifetime`, `forEver`, `deep`

## Internal

The framework packages depend on these two at exactly their own version.

- `@re-runes/core`, `@re-runes/core/reactivity`, `@re-runes/core/reactivity/window`, `@re-runes/core/devtools`, `@re-runes/core/vite`
- `@re-runes/transform`

## Not promised

These can change in any version: the text of messages (the `re-runes: ` they start with stays), the exact compiled output and source maps, types that no entry exports, members keyed by a symbol, the members of the plugin objects, and the paths of files under `dist/`.

## Versions in 1.x

- A minor version can raise the minimum of Node.js, a framework or a tool, once its makers no longer support the old one.
- Support for a new major version of a framework comes in a minor version.
- A minor version can add a compile error only for code that was already wrong when it ran.
