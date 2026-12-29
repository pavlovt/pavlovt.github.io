# Compared with other libraries

This page is about React. For Vue see [coming from `ref` and `reactive`](vue-coming-from-ref-reactive.md), and for Angular [coming from signals](angular-coming-from-signals.md).

How re-runes stands next to React's own hooks and the state libraries people use most with React: Zustand, Jotai, Redux Toolkit, MobX, Valtio and Preact Signals. Each section takes one question and answers it for all of them. The last section says when to choose something else.

What is said here about other libraries is a summary, for comparison. Check their own documentation before you decide.

## The idea behind each

| Library | Model | You change state by |
|---|---|---|
| re-runes | signals and proxies, written as plain variables by a compiler | assigning and mutating |
| `useState` / `useReducer` + context | values owned by a component | calling a setter or dispatching |
| Zustand | one store, read through selectors | calling `set` with a new object |
| Jotai | small pieces of state (atoms) | calling an atom's setter |
| Redux Toolkit | one store, reducers and actions | dispatching an action (Immer lets the reducer mutate a draft) |
| MobX | observable objects and classes | mutating, usually inside actions |
| Valtio | a proxy, read through snapshots | mutating the proxy |
| Preact Signals | signals with a `.value` | assigning `.value` |

re-runes is closest to MobX and Valtio: you mutate, and React follows. What sets it apart is that it is a compiler plugin. State is a plain variable in a component, and there is nothing to call to read it.

## What you write

| | Read in a component | Derived value | Side effect | Shared state |
|---|---|---|---|---|
| re-runes | the variable | `$derived` | `$effect` | a `$state` exported from a `.rune.ts` file |
| `useState` + context | the variable | `useMemo` with dependencies | `useEffect` with dependencies | a provider and `useContext` |
| Zustand | `useStore(selector)` | a selector, or computed in the component | `subscribe` or `useEffect` | the store is a module |
| Jotai | `useAtom` / `useAtomValue` | a derived atom | `useEffect`, or an effect library | atoms are modules |
| Redux Toolkit | `useSelector(selector)` | `createSelector` | middleware, listeners or `useEffect` | a `<Provider>` at the top |
| MobX | the property, inside `observer` | `computed` or a getter | `autorun`, `reaction` | the observable is a module |
| Valtio | `useSnapshot(state)`, then the snapshot | a getter | `subscribe` | the proxy is a module |
| Preact Signals | `signal.value` | `computed` | `effect` | signals are modules |

No dependency arrays, no selectors, no setters and no wrapper around components: that is the whole point of re-runes. A `$derived` or `$effect` in a component also follows `useState` values and props it reads.

## The same cart in each

A list of items shared by components, and a button that adds one.

re-runes:

```ts file=cart.rune.ts
import { $state } from '@re-runes/react';

export const cart = $state({ items: [] as string[] });
```

```tsx file=cart-button.tsx
import { cart } from './cart.rune';

export function CartButton() {
  return <button onClick={() => cart.items.push('apple')}>{cart.items.length} in cart</button>;
}
```

Zustand:

```tsx file=zustand.tsx
import { create } from 'zustand';

export const useCart = create<{ items: string[]; add: (item: string) => void }>()((set) => ({
  items: [],
  add: (item) => set((state) => ({ items: [...state.items, item] })),
}));

export function CartButton() {
  const count = useCart((state) => state.items.length);
  const add = useCart((state) => state.add);
  return <button onClick={() => add('apple')}>{count} in cart</button>;
}
```

Jotai:

```tsx file=jotai.tsx
import { atom, useAtom } from 'jotai';

export const itemsAtom = atom<string[]>([]);

export function CartButton() {
  const [items, setItems] = useAtom(itemsAtom);
  return <button onClick={() => setItems((items) => [...items, 'apple'])}>{items.length} in cart</button>;
}
```

Redux Toolkit, plus a `<Provider store={store}>` around the app:

```tsx file=redux.tsx
import { configureStore, createSlice, type PayloadAction } from '@reduxjs/toolkit';
import { useDispatch, useSelector } from 'react-redux';

const cart = createSlice({
  name: 'cart',
  initialState: { items: [] as string[] },
  reducers: {
    add(state, action: PayloadAction<string>) {
      state.items.push(action.payload);
    },
  },
});

export const store = configureStore({ reducer: { cart: cart.reducer } });
type State = ReturnType<typeof store.getState>;

export function CartButton() {
  const count = useSelector((state: State) => state.cart.items.length);
  const dispatch = useDispatch();
  return <button onClick={() => dispatch(cart.actions.add('apple'))}>{count} in cart</button>;
}
```

MobX:

```tsx file=mobx.tsx
import { makeAutoObservable } from 'mobx';
import { observer } from 'mobx-react-lite';

class Cart {
  items: string[] = [];
  constructor() {
    makeAutoObservable(this);
  }
  add(item: string) {
    this.items.push(item);
  }
}

export const cart = new Cart();

export const CartButton = observer(function CartButton() {
  return <button onClick={() => cart.add('apple')}>{cart.items.length} in cart</button>;
});
```

Valtio:

```tsx file=valtio.tsx
import { proxy, useSnapshot } from 'valtio';

export const cart = proxy({ items: [] as string[] });

export function CartButton() {
  const snap = useSnapshot(cart);
  return <button onClick={() => cart.items.push('apple')}>{snap.items.length} in cart</button>;
}
```

Preact Signals, with its Babel transform or a `useSignals()` call in the component:

```tsx file=preact-signals.tsx
import { signal } from '@preact/signals-react';

export const items = signal<string[]>([]);

export function CartButton() {
  return <button onClick={() => (items.value = [...items.value, 'apple'])}>{items.value.length} in cart</button>;
}
```

## What re-renders

| Library | A component renders again when |
|---|---|
| re-runes | state it declares changes, or anything inside a key of a shared object that it reads |
| `useState` + context | its state changes, or any value of a context it uses |
| Zustand | what its selector returns changes |
| Jotai | an atom it uses changes |
| Redux Toolkit | what its selector returns changes |
| MobX | a property it read during its last render changes |
| Valtio | a property it read from the snapshot changes |
| Preact Signals | a signal it read changes; a signal put directly in JSX can update the text without a render |

For shared state the unit is a top-level key: a component that shows `cart.owner` does not render again when `cart.items` changes, but one that shows `cart.items.length` does when any item changes. The keys are found when the code is compiled, so a component that passes the whole object on, spreads it or reads a key it computes follows all of it. `memo` children that get an unchanged part are skipped. See [What re-renders](react-compiler.md#what-re-renders).

## Setup

| Library | Build step | Provider | In tests |
|---|---|---|---|
| re-runes | a bundler plugin (Next.js, Vite, Rollup, esbuild, webpack, Rspack) | no | the plugin, also in Vitest |
| `useState` + context | no | for context | nothing |
| Zustand | no | no | nothing |
| Jotai | no | optional | nothing |
| Redux Toolkit | no | yes | a store per test |
| MobX | no; decorators need TypeScript or Babel settings | no | nothing |
| Valtio | no | no | nothing |
| Preact Signals | a Babel transform, or `useSignals()` in each component | no | the same |

The bundler plugin is what re-runes costs: a file the plugin did not process fails with an error that says so. That includes files in `node_modules` and `.mdx` files. See [Known limits](limits.md#build-tools).

## React Compiler

| Library | Works with React Compiler |
|---|---|
| re-runes | yes, and tested with it; the plugin runs first |
| `useState` + context | yes |
| Zustand | yes: reads go through hooks |
| Jotai | yes: reads go through hooks |
| Redux Toolkit | yes: reads go through hooks |
| MobX | not as is: `observer` components must be kept out of the compiler (`"use no memo"`, which `mobx-react-plugin` adds) |
| Valtio | not stated in its documentation |
| Preact Signals | not stated in its documentation |

The libraries where you mutate state and React follows are the ones the compiler finds hard, because it memoizes on the assumption that values do not change in place. re-runes gives components a new snapshot when state changes, so the compiler sees the change. See [React Compiler](react-compiler.md).

## Next.js and the server

| Library | Server Components | Separate state per request |
|---|---|---|
| re-runes | runes work there, as plain values | `createContextStore`; writing module state while rendering on the server throws |
| `useState` + context | Client Components only | context is per render |
| Zustand | Client Components only | a store created in a provider |
| Jotai | Client Components only | a `<Provider>` |
| Redux Toolkit | Client Components only | a store created in a provider |
| MobX | `observer` components are Client Components | by hand |
| Valtio | `useSnapshot` is Client Components only | by hand |
| Preact Signals | Client Components only | by hand |

With every library, state kept in a module on the server is shared by every visitor. re-runes is the only one here that catches writing to it during a server render, which is how one visitor's data reaches another's page. See [Server Components](server-components.md).

## Classes, collections and other features

| | re-runes | Zustand | Jotai | Redux Toolkit | MobX | Valtio | Preact Signals |
|---|---|---|---|---|---|---|---|
| Deep mutation of objects and arrays | yes | no | no | in reducers | yes | yes | no |
| State in class fields | yes | no | no | no | yes | yes | yes, as signal fields |
| Reactive `Map` and `Set` | yes | no | no | no | yes | yes | no |
| State inside one component | yes | no | no | no | yes, with `useLocalObservable` | yes | yes, `useSignal` |
| Snapshot to send to the server | `$state.snapshot` | the state is plain | the state is plain | the state is plain | `toJS` | `snapshot` | `.value` |
| Logging changes | `$inspect` | devtools | devtools | devtools | `spy`, `trace` | devtools | no |
| Browser devtools | [yes, through Redux DevTools](inspect.md#redux-devtools) | yes, through Redux DevTools | yes | yes | yes | yes, through Redux DevTools | no |
| Persistence | [`persisted`](reactivity.md#kept-in-the-browser-persisted) | `persist` middleware | `atomWithStorage` | separate libraries | separate libraries | by hand | by hand |
| Async data and Suspense | [`resource()`](resource.md), or [torioki](https://pavlovt.github.io/projects/torioki/docs/re-runes/) or [TanStack Query](tanstack-query.md) beside it | by hand | async atoms | RTK Query | by hand | promises in state | by hand |
| Usable without React | no | yes | yes | yes | yes | yes | yes |

## Size

The re-runes runtime is about 4 kB gzipped for a component with state and about 7 kB with everything; the reactive collections add about 1.5 kB. The compiler is used only while building. Zustand, Jotai, Valtio and Preact Signals are smaller. Redux Toolkit with `react-redux`, and MobX with `mobx-react-lite`, are larger.

## Server data

re-runes has `resource()` for the common case: a fetch that follows state, with a cache, and server data that the browser gets without a second request. It does not retry, page, poll or send writes. For retries, polling and writes, use [torioki](https://pavlovt.github.io/projects/torioki/docs/re-runes/); for pages, use [TanStack Query](tanstack-query.md). [`resource`](resource.md#when-resource-is-not-enough) says which has what.

## When to choose something else

re-runes is young: version 0.1, with one maintainer and no ecosystem around it. Choose another library when you need:

- **Browser devtools, time travel or a log of every action**: Redux Toolkit. Zustand and Valtio connect to the same devtools.
- **Data fetching and caching built in**: RTK Query, or Jotai's async atoms with Suspense. With re-runes, use [`resource()`](resource.md), or [torioki](https://pavlovt.github.io/projects/torioki/docs/re-runes/) or [TanStack Query](tanstack-query.md) beside it for what `resource()` leaves out.
- **No build step**, or state in a package that others install: any of the others. re-runes does not process `node_modules`.
- **React 18 or earlier**, or class components: re-runes needs React 19.
- **The same state outside React**, for example in a Vue app or a Node script: Zustand, Jotai, MobX, Valtio or Preact Signals all have a core without React.
- **Re-renders limited to the exact properties a component reads**: MobX or Valtio, or Zustand and Redux with careful selectors.
- **Something that has run in production for years.**

Choose re-runes when you want React to read like Svelte 5: plain variables, plain mutation, no dependency arrays and no selectors, working with React Compiler and Server Components. If you come from Zustand, see [Coming from Zustand](coming-from-zustand.md); from Redux Toolkit, [Coming from Redux Toolkit](coming-from-redux-toolkit.md); from MobX or Valtio, [Coming from Valtio or MobX](coming-from-valtio-mobx.md); from Svelte, [Coming from Svelte](coming-from-svelte.md). Read the [known limits](limits.md) before relying on it.
