# Known limits

What `@re-runes/react` does not do, or does differently from what you might expect. Items marked **silent** give no error. For the other packages see [Vue limits](vue-limits.md) and [Angular limits](angular-limits.md).

## Components that do not update (silent)

In development, re-runes warns once for each state and key when a component reads shared state that it does not follow, so it will not update when it changes. It sees this only while a component with runes is rendering: a component from a package, or from a file with no runes, that renders under one and reads shared state; and an instance that reaches a component through props, `useState` or `useRef`. A component with no runes component around it, and the cases below that do not say that development warns, give no warning. There is no check in production.

- A call inside a function given to a hook, such as `useMemo(() => getTotal(), [])`: the hook's deps decide, as in React.
- State reached only through a `.tsx` or `.jsx` file, a package, `import()` or `require()`. Development warns when a component with runes renders around the one that reads it. Re-export state from a `.ts` file, not a `.tsx` one.
- A `$state.raw` value or an instance of a class without runes, changed inside.
- A built-in `Map` or `Set` changed inside (development warns once; use the [reactive ones](reactivity.md)).
- A plain object held in a reactive `Map` or `Set` and changed inside.
- A getter, or a `$derived` field going through a function, that reads state outside its instance. That includes one that calls a function made by `createSubscriber`: put an object with the getter into a `$state.raw` field instead (see [`createSubscriber`](reactivity.md#in-a-class)).
- An object in a `$state` field, or in a `$state` variable, with a getter that reads state outside the object or calls a function made by `createSubscriber`. Use `$state.raw`.
- An instance of a class that reaches a component through `useState`, `useRef`, `useMemo` or a parent without runes. Development warns when the component has runes.
- Plain fields of an instance. Development warns when one holds an instance with state, such as another store: use a `$state.raw` field (see [Classes](classes.md#stores-that-use-other-stores)).
- A plain object that is mutated after it was put into state: `const m = { text: '' }; list.push(m); m.text = 'x'` changes the raw object, not the state. Change the one in the state, for example by its id (**silent**).

## Snapshots during render

- Writing to a value taken during render throws, for example `todo.done = true` inside `todos.map(…)`.
- `===` with a value from render can be wrong. `indexOf`, `includes` and the keys of a reactive `Map` or `Set` find the item it stands for.
- In development, `structuredClone` of a value read during render throws. Use `$state.snapshot`.
- In a component, `$state(cart)` shares the object, while `$state(cart.items)` starts from a copy of what render saw.
- In development, a write to shared state during render throws. A component's own state can still be written then.
- A render prop that a class component calls on its own can get live state instead of a snapshot (**silent**).
- A value from render, such as `inner`, put into new state, such as `$state({ outer: { inner } })`, is a copy: later changes to `inner` do not reach it. Make both where the state is live, in a `*.rune` file, or put `inner` there.
- `Object.freeze`, `Object.seal`, `Object.preventExtensions` and `Object.setPrototypeOf` on state throw a `TypeError`: state keeps its shape so that render can freeze its own snapshots. Freeze a `$state.snapshot` instead.
- In a plain object that holds state, render does not see symbol keys if the object is frozen and has getters, and a null prototype inside an array becomes a normal one.
- In render, `intersection` and the like of a `ReactiveSet` do not match a plain `Set` of state objects. Use a `ReactiveSet` for both.

## Rendering

- A component re-renders for state it declares even if it only reads it in handlers.
- A change anywhere inside a key of a shared object re-renders every component that reads that key; one that passes the object on, spreads it or reads a getter of it re-renders for any change. `memo` children skip unchanged parts.
- A `$derived` in a component that uses a value declared below it is computed again on every render, unless it is assigned somewhere (then that is a compile error).

## Effects

- `$effect.pre` runs after React has changed the DOM.
- Only what is read before the first `await` is tracked.
- `ref.current`, `window` and other changeable values that are not state never re-run an effect.
- `untrack` does not cover props. An effect that calls a callback prop runs again whenever the parent passes a new function: [keep it in a ref](effect.md#a-callback-prop).
- The loop limit does not see a loop that goes through a parent's state and comes back as a prop.
- A `useEffect` whose deps hold a value from render, and which writes to the state that value came from, runs again after every write, because each write gives the value a new identity. In production this ends in React's "Maximum update depth exceeded" (error #185). Use an id or another primitive in the deps.
- Under `$effect.root`, an effect runs once for each write, so many writes in a row run it that many times. Put them in `batch(() => { ... })` or make them in one assignment.
- The `start` function of `createSubscriber` must not throw: other subscriptions of that component may then stay open.
- `$effect.tracking()` is `true` inside a store's method that a component calls while rendering.

## Classes and factories

- A subclass that declares a plain field under the name of a parent's rune field hides it.
- A factory or class that arrives as a prop, through context or from a package is not checked for being called during render, if the component has no other runes. The state is then new on every render (**silent**).
- State that holds other state keeps it in memory until it is removed from the holder. The other way round it does not: shared state does not keep alive a local state that wrapped it, so `$state({ shared })` in a component can be collected once the component is gone.

## Server

- **No `document` means the server.** The runtime tells the server from the browser by `typeof document === 'undefined'`, not by `window`. In a web worker, or a Node unit test without a DOM (no jsdom or happy-dom), a `resource` never fetches and stays `loading`, `persisted` and the browser values (`MediaQuery`, the window values) show their fallback and read no storage, and a search parameter cannot be set. Give the test a DOM, or run the code in the browser. A test must define `document` before it imports re-runes.
- **A list of `pages` is asked for again page by page.** A refetch, an `invalidate()` or a stale start costs one request for each page that is shown. There is no window of pages, and no page before the first. [More](resource.md#a-list-that-grows-pages)
- **A family of `keyed` is followed in the file that names it.** A component or a hook that calls `family.of(id)` follows that resource if it imports the family from a rune file. What `keyed` keeps are resources: it takes no other state, and `keepPrevious` does not reach from one key to another. [More](resource.md#a-resource-for-each-key-keyed)
- **A call of a bound resource is plain data.** With `bindResource`, the call that the source gives is the key of its answer, so a `URL`, a `Headers` object, a `FormData` or a `URLSearchParams` in it throws, naming the resource. Give the URL as a string and the query as an object. `fetchClient` sends a body as JSON or as a string, so it uploads no file: a write is a plain function with `fetch`. It has no retries, no time limit and no cache of its own; [torioki](resource.md#torioki) has them.
- See [Server Components](server-components.md#module-state-is-shared-by-every-request) for the writes that are not caught.

## Browser values

- A `$derived` that reads a `MediaQuery` or a window value, read only in a handler while nothing shows or follows that value, can give an old result (**silent**).
- If data that was stored with no version is exactly `{ version: number }`, with or without `value`, adding the `version` option of `persisted` reads it as re-runes' own wrapper. Use a new key.
- A write to `entryState` through a reference kept from before a navigation is not stored. Read `.current` again.
- `useSearchParam` in Next.js: if a `<Link>` replaces a change that has not landed yet, a `set()` within the next 3 seconds can drop the link's parameters.

## Build tools

- `.mdx` files are not processed.
- In Next.js with webpack, a `?raw` import of a file with runes gives the compiled text.
- In a file that re-exports state, put the `export ... from` lines above any regular expression that contains `/*`.
- Files in `node_modules` are not processed.
- `next dev --webpack` and Vite add no Fast Refresh information to `.ts` files, so adding a hook to a custom hook in one breaks the page until a reload. Plain React hooks behave the same.
- Turbopack drops source maps from loaders for browser code, so production stack traces there show the rewritten code, on the right lines.
- With `"type": "commonjs"` in an app's `package.json`, Turbopack fails to build.
- Rollup, esbuild, webpack and Rspack are only tested by building a small app.
- In development, a warning says when two copies of `@re-runes/core` or `@re-runes/react` that differ in version or in format (ESM and CommonJS) are loaded, which happens when your code and a dependency reach the package through `import` and through `require`. Each copy has its own state, so what one makes is not seen by the other. Two copies of the same version and format are not reported, because Next.js loads one for Server Components and one for the rest on purpose.
- A component with runes becomes a `const`, so it cannot be used above its declaration, for example across a circular import.
