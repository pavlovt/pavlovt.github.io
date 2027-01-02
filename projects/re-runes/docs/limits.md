# Known limits

What `@re-runes/react` does not do, or does differently from what you might expect. Items marked **silent** give no error. For the other packages see [Vue limits](vue-limits.md) and [Angular limits](angular-limits.md).

## Components that do not update (silent)

In development, re-runes warns once for each state and key when a component reads shared state that it does not follow, so it will not update when it changes. That is a component from a package, from a file that `exclude` leaves out or from a file with no runes; and an instance that reaches a component through props, `useState` or `useRef`. A `let` of a rune file that is read through a getter or a function in such a component, and the cases below that do not say that development warns, give no warning. There is no check in production.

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
- A change anywhere inside a key of a shared object re-renders every component that reads that key; one that passes the object on, spreads it or reads a getter of it re-renders for any change.
- A computed key (`record[id]`, `map.get(id)`, `map.has(id)`, `set.has(id)`) is followed alone only when the component knows it from the start: a prop or a field of one (`row.id`), a constant, a variable declared in the component's body before its first `return`, or a template of these. For a key from a loop, from other state (`record[ui.id]`), from an import or from `ref.current`, the component re-renders for any change of the object or the map. To narrow it, give the key to a child as a prop.
- An array is always followed whole. `memo` children skip unchanged parts.
- A `$derived` in a component that uses a value declared below it is computed again on every render, unless it is assigned somewhere (then that is a compile error).

- A write outside a DOM event and `flushSync` (in a timer, after an `await`, in a `useEffect`, or in a callback of a `WebSocket` or an observer) is rendered in a task of its own, as `setState` is there, and not before the next microtask. If React is rendering a transition (a route change, in most routers), the components on the screen show the write when that transition has rendered. Two such writes with only an `await` between them can come in one render. `flushSync(() => { ... })` renders the writes inside it at once; it leaves one that was made before it, as it leaves a `setState`. So a test that looks at the page right after such a write, or after `flushSync(() => {})`, has to wait: with `act`, or `findBy` and `waitFor` of Testing Library.
- Do not start something in a render that writes state later, for example a timer, or a callback of an editor that is created in `useState(() => ...)`. The screen that it belongs to may never be shown, and React may render it twice. If the write is inside `startTransition` or a DOM event, and a component on the screen reads that state, the write also starts an unfinished transition over; if each start causes such a write, React ends the loop only after about 5 seconds, with the processor busy. Make the write in an `$effect`, which runs only for a screen that is shown. The same holds for content that suspended outside a transition (a lazy route in `<Suspense>`, or a hidden `<Activity>`), with any write, also one in a timer: React then has no time limit, and the fallback can stay for ever.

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

- **An imported plain object with a method is not the object itself in a component.** With `export const NODES = { a: 'x', make() { … } }`, a component that has runes gets an object that stands for it, with the same properties and its methods bound, so that what a method reads is followed. So `NODES` in the component is not `===` to `NODES` outside, and a test that compares an argument by identity fails: compare by content (`toEqual`), or by a property such as an id. An object of plain values only, an array and a class instance without runes are themselves.
- A subclass that declares a plain field under the name of a parent's rune field hides it.
- A factory or class that arrives as a prop, through context or from a package is not checked for being called during render, if the component has no other runes. The state is then new on every render (**silent**).
- State that holds other state keeps it in memory until it is removed from the holder. The other way round it does not: shared state does not keep alive a local state that wrapped it, so `$state({ shared })` in a component can be collected once the component is gone.

## Server

- **No `document` means the server.** The runtime tells the server from the browser by `typeof document === 'undefined'`, not by `window`. In a web worker, or a Node unit test without a DOM (no jsdom or happy-dom), a `resource` never fetches and stays `loading`, `persisted` and the browser values (`MediaQuery`, the window values) show their fallback and read no storage, and a search parameter cannot be set. Give the test a DOM, or run the code in the browser. A test must define `document` before it imports re-runes. Or [say that the test is a browser](resource.md#tests-without-a-dom), for `resource` and `persisted`.
- **A list of `pages` is asked for again page by page.** A refetch, an `invalidate()` or a stale start costs one request for each page that is shown. There is no window of pages, and no page before the first. [More](resource.md#a-list-that-grows-pages)
- **State put into a row of a plain list behind a function can be missed** (**silent**). A component calls `rowsOf()`, which gives a plain list with no state in it, and later code does `rows[0] = user` or `rows[0].user = user` with `user` from `$state`. The list is looked through for state once, and again only when it is another list, has another length, or state that the function read changes. The same holds for a list inside an object that the function gives, and for an object that is the value of a `$state.raw` variable. Put state in by making a new list, or have the list in `$state`. With React Compiler this holds for a plain object that a function gives too.
- **A family of `keyed` is followed in the file that names it.** A component or a hook that calls `family.of(id)` follows that resource if it reaches the family from a rune file: as an export, inside an exported plain object or array, from a function that it calls, or in what `useFactory` made. A family in a field of a class instance, in a `Map` or in `$state` is not followed; development warns. What `keyed` keeps are resources: it takes no other state, and `keepPrevious` does not reach from one key to another ([`useKeepPrevious`](resource.md#the-answer-of-the-key-before-react) does). With `max: 0`, a render that began before the last reader of a key left, and one that asks for the key after it left, hold two resources of it, which is two requests: the second one starts anew on purpose. [More](resource.md#a-resource-for-each-key-keyed)
- **A resource taken in render is another object after each change of it**, also one that `family.of(id)` gives. It has to be: React Compiler and `memo` see a change by the identity. So a `useEffect` with the resource in its deps, also in a helper hook that gets it as an argument, runs again when an answer comes, and one that fetches asks twice. A `WeakMap` with it as the key does not find it again. Put the id in the deps, or use it as the key, and call `family.of(id)` inside the effect: there, as in an `$effect` or a handler, it gives the same object each time.
- **A reader that takes the place of the last one asks for nothing** (**silent**). If the last reader of a resource goes and another comes in the same commit, or before the next microtask, the resource counts as read all the time, and an answer that it has is not asked for again, even with `staleTime: 0`. StrictMode, which mounts twice, would otherwise ask twice. Call `refetch()` or `invalidate()` if the new reader needs a new answer. [More](resource.md#caching-in-practice)
- **An answer that its client dropped while nothing read the resource is shown as settled at first** (**silent**). It is for a bound resource with `staleTime` whose client has a cache of its own: the client can say that the answer is old only once the resource is read, so the first render has the old answer with `loading: false`, and the next one `loading: true`. Call `invalidate()` on the resource with the write to have it loading from the first render.
- **Putting back an old answer undoes an `update()` that came meanwhile** (**silent**). `begin()` orders only the writes that began with it. If an optimistic write is refused and its `set()` puts the old list back, an item that `update()` or a plain `set()` added while the request ran is gone until the next fetch. Call `invalidate()` after it, or take back your own change with `update()`. [More](resource.md#writing-data)
- **A call of a bound resource is plain data.** With `bindResource`, the call that the source gives is the key of its answer, so a `URL`, a `Headers` object, a `FormData` or a `URLSearchParams` in it throws, naming the resource. Give the URL as a string and the query as an object. `fetchClient` sends a body as JSON or as a string, so it uploads no file: a write is a plain function with `fetch`. It has no retries, no time limit and no cache of its own; [getby](resource.md#getby) has them.
- See [Server Components](server-components.md#module-state-is-shared-by-every-request) for the writes that are not caught.

## Browser values

- A `$derived` that reads a `MediaQuery` or a window value, read only in a handler while nothing shows or follows that value, can give an old result (**silent**).
- If data that was stored with no version is exactly `{ version: number }`, with or without `value`, adding the `version` option of `persisted` reads it as re-runes' own wrapper. Use a new key.
- A write to `entryState` through a reference kept from before a navigation is not stored. Read `.current` again.
- `useSearchParam` in Next.js: if a `<Link>` replaces a change that has not landed yet, a `set()` within the next 3 seconds can drop the link's parameters.

## Build tools

- `.mdx` files are not processed.
- **In a component that uses runes, React Compiler refuses some uses of an imported constant.** Fine are a CSS module, JSON, and from a `.ts` or `.js` file of the app a `const` of a string or a number, and an enum or a `const` object or list of such values that its own file only reads. If that file gives the object to a function or writes into it, it is read as if it were state (`Object.freeze({ ... })` around plain values keeps it a constant). A constant from a package, a rune file or a `.tsx` file, or one that a call makes, is read as if it were state, and React Compiler then refuses it in a `case`, as a computed key, as a default in a destructuring, and in a `useMemo` whose deps do not name it. Copy it to a `const` in the component first, and name that one in the deps of a `useMemo`; `===` and `??` are fine too.
- **State that another file puts into an imported constant is not followed** (**silent**). `registry.ts` has `export const registry = { name: 'app' }`, and `setup.ts` does `registry.cart = cart`: nothing in `registry.ts` shows that, so a component that reads `registry.cart` does not update. Import `cart` from its rune file, or start the registry empty (`{}`), which is never taken for a constant.
- In Next.js with webpack, a `?raw` import of a file with runes gives the compiled text.
- In a file that re-exports state, put the `export ... from` lines above any regular expression that contains `/*`.
- Files in `node_modules` are not processed.
- `next dev --webpack` and Vite add no Fast Refresh information to `.ts` files, so adding a hook to a custom hook in one breaks the page until a reload. Plain React hooks behave the same.
- Turbopack drops source maps from loaders for browser code, so a production stack trace there shows the rewritten code. Our transform keeps each line where it was, so the line is the right one, unless React Compiler is on: it runs after ours and does not keep the lines, so the stack and the source map show its output, on other lines than your file's (Next.js 16.5.3). A webpack build (`next build --webpack`) points at your own line.
- With `"type": "commonjs"` in an app's `package.json`, Turbopack fails to build.
- Rollup, esbuild, webpack and Rspack are only tested by building a small app.
- In development, a warning says when two copies of `@re-runes/core` or `@re-runes/react` that differ in version or in format (ESM and CommonJS) are loaded, which happens when your code and a dependency reach the package through `import` and through `require`. Each copy has its own state, so what one makes is not seen by the other. Two copies of the same version and format are not reported, because Next.js loads one for Server Components and one for the rest on purpose.
- A component with runes becomes a `const`, so it cannot be used above its declaration, for example across a circular import.
