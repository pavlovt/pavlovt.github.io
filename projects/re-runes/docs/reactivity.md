# Reactive `Map`, `Set`, `Date`, `URL` and browser values

`$state` makes plain objects and arrays deeply reactive, but not built-in classes: changing a `Map` held in `$state` shows nothing. `@re-runes/react/reactivity` has versions that do, as `svelte/reactivity` does:

| Class | Version of |
| --- | --- |
| `ReactiveMap` | `Map` |
| `ReactiveSet` | `Set` |
| `ReactiveDate` | `Date` |
| `ReactiveURL` | `URL` |
| `ReactiveURLSearchParams` | `URLSearchParams` |

Each is a subclass of the built-in, so it works wherever the built-in does. `ReactiveMap` also has `getOrInsert(key, value)` and `getOrInsertComputed(key, make)` on every engine, also one whose `Map` has none yet: the value of the key, which is set first when the key is new. The same classes are in `@re-runes/vue/reactivity` and `@re-runes/angular/reactivity`, with `.current` for values as here; the examples on this page are React.

## Shared

Make one in a rune file and import it. Components that show it update when it changes.

```ts file=selection.rune.ts
import { ReactiveSet } from '@re-runes/react/reactivity';

export const selected = new ReactiveSet<string>();
```

```tsx file=row.tsx
import { selected } from './selection.rune';

export function Row({ id }: { id: string }) {
  return (
    <label>
      <input
        type="checkbox"
        checked={selected.has(id)}
        onChange={() => (selected.has(id) ? selected.delete(id) : selected.add(id))}
      />
      {id} ({selected.size} selected)
    </label>
  );
}
```

Outside a component or custom hook they can only be made in a `*.rune` file, like other shared state. Anywhere else it is a compile error, because components importing the file would not update.

## In a component

Wrap it in `$state`, so that it is made once and not on every render. Making one while rendering throws.

```tsx file=picker.tsx
import { $derived, $state } from '@re-runes/react';
import { ReactiveMap } from '@re-runes/react/reactivity';

export function Basket() {
  const amounts = $state(new ReactiveMap<string, number>());
  const total = $derived([...amounts.values()].reduce((sum, n) => sum + n, 0));

  return (
    <button onClick={() => amounts.set('apple', (amounts.get('apple') ?? 0) + 1)}>
      {total} items
    </button>
  );
}
```

## In state and in classes

They can be held in `$state` objects and arrays. In a class with rune fields, declare the field with `$state`: a plain one is a compile error, because it would go unnoticed. A built-in `Map` or `Set` in `$state` gets a warning in development.

```ts file=library.rune.ts
import { $state } from '@re-runes/react';
import { ReactiveDate, ReactiveMap, ReactiveSet } from '@re-runes/react/reactivity';

export const filters = $state({ tags: new ReactiveSet<string>(), since: new ReactiveDate(0) });

export class Library {
  books = $state(new ReactiveMap<string, string>());
}
```

## What is reactive inside

- **What a collection holds is kept as it is**, as in Svelte. A plain object that you `set` or `add` is not made reactive. Instances of classes with runes stay reactive, and a change in one updates what shows the collection.
- Effects and `$derived` values hear of the keys they read: `map.get('a')` does not run again when `'b'` changes. Components render again for any change.
- `ReactiveURL` and its `searchParams` stay in step in both directions.
- The `constructor` of a `ReactiveDate` is `Date`, so a library that copies one, such as a date formatter, gets a plain `Date`.
- [`$state.snapshot`](state.md#statesnapshot) gives a plain `Map`, `Set`, `Date` or `URLSearchParams`, and a string for a URL.

## Keys that are objects

Prefer ids as keys. While rendering, you see snapshots of state objects, not the objects themselves, so `selected.has(todo)` can be `false` for a plain `$state` object that is in the set. Instances of classes with runes work as keys.

## Values from the browser

`MediaQuery` from `@re-runes/react/reactivity`, and the values in `@re-runes/react/reactivity/window`, follow the browser, as in Svelte. Read `.current`: a component that shows it renders again when it changes.

```tsx file=layout.tsx
import { innerWidth, online } from '@re-runes/react/reactivity/window';
import { wide } from './media.rune';

export function Layout() {
  return (
    <p>
      {wide.current ? 'two columns' : 'one column'}, {innerWidth.current ?? '?'} pixels wide
      {online.current === false && ', offline'}
    </p>
  );
}
```

```ts file=media.rune.ts
import { MediaQuery } from '@re-runes/react/reactivity';

export const wide = new MediaQuery('(min-width: 600px)');
```

- `new MediaQuery(query, fallback)` gives `window.matchMedia(query).matches`. Write the whole query, parentheses included. In a component, wrap it in `$state`, like the classes above.
- The window values are `innerWidth`, `innerHeight`, `outerWidth`, `outerHeight`, `scrollX`, `scrollY`, `screenLeft`, `screenTop`, `devicePixelRatio` and `online`.
- They listen to the browser only while something shows or follows them: a component, an `$effect` or a `$derived` that is in use.
- **On the server, and while the page hydrates,** a `MediaQuery` is its `fallback` (`false` if not given) and the window values are `undefined`, so that the HTML matches. The real value follows right after hydration. Without server rendering, it is there from the first render.

## Your own sources: `createSubscriber`

`createSubscriber(start)` lets runes follow anything that tells you when it changes: an event, a WebSocket, another library's store. It returns a function to call where the value is read. `start` runs when the first reader starts listening and gets an `update` function to call on each change. What `start` returns runs after the last reader stops.

```ts file=visibility.rune.ts
import { createSubscriber } from '@re-runes/react/reactivity';

const subscribe = createSubscriber((update) => {
  document.addEventListener('visibilitychange', update);
  return () => document.removeEventListener('visibilitychange', update);
});

export const page = {
  get visible() {
    subscribe();
    return document.visibilityState === 'visible';
  },
};
```

```tsx file=clock.tsx
import { page } from './visibility.rune';

export function Status() {
  return <p>{page.visible ? 'watching' : 'away'}</p>;
}
```

Call `subscribe` where a component can follow it: a getter or a function exported from a rune file, as in [What a component can read](shared-modules.md#what-a-component-can-read), or inside a `$derived` or an `$effect`.

### In a class

In a class, keep the object with the getter in a `$state.raw` field. A component that reads it, directly or through a getter, a method or a `$derived` field of the class, follows it, and `start` runs while such a component is there. The same holds for what another package makes with `createSubscriber`, such as a query of getby.

```ts file=page-store.rune.ts
import { $state } from '@re-runes/react';
import { page } from './visibility.rune';

export class PageStore {
  #page = $state.raw(page);

  get label() {
    return this.#page.visible ? 'watching' : 'away';
  }
}
```

A getter or a method of the class that calls `subscribe` itself is not followed.

## Your own value with `current`: `ReactiveValue`

`MediaQuery` and the window values are a `ReactiveValue`: a value read from outside, with `current`, a listener that runs only while something follows it, and a fallback for the server. Make your own with `new ReactiveValue(read, start, fallback)`. `read` gives the value now. `start` runs when the first reader starts listening and gets an `update` function to call on each change; what it returns runs after the last reader stops. `fallback` is what the server and the hydrating page show, so that the HTML matches.

```ts file=visible.rune.ts
import { ReactiveValue } from '@re-runes/react/reactivity';

export const visible = new ReactiveValue(
  () => document.visibilityState === 'visible',
  (update) => {
    document.addEventListener('visibilitychange', update);
    return () => document.removeEventListener('visibilitychange', update);
  },
  true,
);
```

```tsx file=away.tsx
import { visible } from './visible.rune';

export function Away() {
  return <p>{visible.current ? 'watching' : 'away'}</p>;
}
```

Use `createSubscriber` when a getter of your own reads the value, and `ReactiveValue` when an object with `current` and a server fallback is what you want.

## Kept in the browser: `persisted`

`persisted(key, initial, options?)` is `$state` that is kept in `localStorage`. Read and change it through `current`, deeply, as with `$state`. Each change is written once, after the code that made it has finished: read the storage yourself in the same turn, or leave the page there, and call `prefs.flush()` first, which writes it now. When another tab writes the same key, this one updates.

```ts file=prefs.rune.ts
import { persisted } from '@re-runes/react/reactivity';

export const prefs = persisted('prefs', { theme: 'light', visits: 0 });
```

```tsx file=prefs.tsx
import { prefs } from './prefs.rune';

export function Theme() {
  return (
    <button onClick={() => (prefs.current.theme = prefs.current.theme === 'light' ? 'dark' : 'light')}>
      {prefs.current.theme}
    </button>
  );
}
```

In a component, wrap it as with the other classes: `$state(persisted('draft', '', { storage: 'session' }))`.

- **The first paint shows `initial`.** The server cannot read the browser's storage, and hydration must match the server's HTML. So on the server and while hydrating, `current` is `initial`; the stored value follows right after hydration. If that flash is a problem for a value such as a theme, store it in a cookie too and read it on the server, or hide the part until it is known.
- **It listens to other tabs only while something reads it,** like the other browser values.
- **Two with the same key in one page hear each other.** A `persisted('draft', …)` made in each mount of a component is a separate object, since its `initial` and options may differ, but a change that one has written to storage is read by the other, as if it came from another tab. When both change in the same turn, the one that is written first wins and the other takes its value. Two copies of `@re-runes/core` on one page do not hear each other.
- **Options:**

| Option | Default | |
| --- | --- | --- |
| `storage` | `'local'` | `'session'` keeps it for the tab only. An object with `getItem`, `setItem` and `removeItem` is [a storage of your own](#a-storage-of-your-own). |
| `tabs` | `true` | With `false`, what another tab writes is not taken over: this page keeps its own value until it is loaded again. The tab that writes last is the one whose value is stored. Two in the same page still hear each other. |
| `serialize`, `deserialize` | `JSON.stringify`, `JSON.parse` | For values that JSON cannot hold, such as a `Date`. |
| `version`, `migrate` | none | With a `version`, the value is stored as `{ version, value }`. Data stored with another version goes through `migrate(value, storedVersion)` (`0` for data stored before versions were used). Without `migrate` it is ignored. |

- **Bad data does not break the page.** Text that cannot be read, a version without `migrate`, a full or blocked storage: you get a warning that names the key, and the value starts from `initial`. What is already stored is left alone until the value changes.
- Keep `initial` and what you store plain: objects, arrays and primitives. Do not put secrets in it; anything in the page's script can read web storage.
- **A value that equals `initial` is not stored while the key has nothing stored,** also when you set it, and `flush()` does not store it either. So a default that you change in a later version of the app reaches those who never chose another. A value that was changed and then set back to `initial` is stored. To store what the user chose whatever it is, give an `initial` that says "nothing chosen", such as `null`.
- A value of `undefined`, or one that `serialize` turns into nothing, removes the key from storage instead of storing text.

### A storage of your own

`storage` also takes an object that answers at once (not with a promise), such as one over a cookie:

```ts file=cookie.rune.ts
import { persisted, type PersistedStorage } from '@re-runes/react/reactivity';

const cookies: PersistedStorage = {
  getItem(key) {
    const found = document.cookie.split('; ').find((one) => one.startsWith(`${key}=`));
    return found === undefined ? null : decodeURIComponent(found.slice(key.length + 1));
  },
  setItem: (key, text) => {
    document.cookie = `${key}=${encodeURIComponent(text)}; path=/; max-age=31536000; samesite=lax`;
  },
  removeItem: (key) => {
    document.cookie = `${key}=; path=/; max-age=0`;
  },
};

export const theme = persisted('theme', 'light', { storage: cookies });
```

Make the object once, at module level: two `persisted` with the same key hear each other when they are given the same one. Nothing tells of a change in another tab, so that is read when the first reader comes. On a server `current` is `initial` here too, also for a cookie that the request has: read that one in the page's loader.

## State in the URL: `searchParam`

State that should survive a reload, be linked to, or reach server rendering, such as a filter, a sort order or a page number, belongs in the URL's search parameters. `searchParam(name, options?)` makes one of them a variable.

```ts file=filters.rune.ts
import { searchParam } from '@re-runes/react/reactivity';

export const page = searchParam('page', { default: 1, parse: Number, history: 'push' });
export const sort = searchParam('sort', { default: 'name' });
```

```tsx file=filters.tsx
import { page, sort } from './filters.rune';

export function Filters() {
  return (
    <div>
      <p>
        page {page.current}, sorted by {sort.current}
      </p>
      <button onClick={() => (page.current += 1)}>Next page</button>
    </div>
  );
}
```

On `/list?page=3`, `page.current` is `3`. Assigning changes the address bar without reloading the page, and every component that reads it updates, also after Back and Forward. In a browser with the [Navigation API](https://developer.mozilla.org/docs/Web/API/Navigation_API) it also hears a router, a link or your own code that calls `history.pushState` or `replaceState`: the components update in a microtask, just after the call. In an older browser there is no event for those calls, and the new value shows when a component renders again.

| Option | Default | |
| --- | --- | --- |
| `default` | `''` | The value while the parameter is missing. Setting the default removes the parameter, so `?page=1` never appears. `default: null` is kept as `null`, not turned into `undefined` or `''`. |
| `parse` | none | Turns the text into the value, such as `Number`. If it throws, the value is `default`: a hand-edited URL does not break the page. |
| `serialize` | `String` | Turns the value into text. |
| `history` | `'replace'` | `'push'` adds a history entry for each change, so that Back goes to the previous value. |

This version is for pages that the browser renders, such as a Vite app. On the server, and while hydrating, it is `default`, since the server has no address bar to read.

A change to the URL wakes only the parameters whose own value changed: setting `sort` does not re-render what reads `page`.

### In Next.js

The App Router owns the URL, and a Server Component gets it as a prop, so the Next.js version is a hook that goes through the router. It comes from its own entry, `@re-runes/react/next/navigation`, because `@re-runes/react/next` is for `next.config`.

```tsx file=next-filters.tsx
'use client';

import { useSearchParam } from '@re-runes/react/next/navigation';

export function Filters() {
  const page = useSearchParam('page', { default: 1, parse: Number, history: 'push' });
  return <button onClick={() => page.set(page.current + 1)}>page {page.current}</button>;
}
```

It takes the same options. Read the value as `page.current` and change it with `page.set(value)`, which calls `router.replace` (or `router.push`) without scrolling. Several `set` calls made together, in one handler or from different components, are one navigation with all of the changes, and one that would not change the URL does nothing. It is `set(...)` and not an assignment because React Compiler does not allow changing what a hook returns.

Server rendering shows the real value. The Server Component of the page can read `searchParams` as usual, and gets the new value after a change. The page must be rendered per request (reading `searchParams` does that) or the component placed inside `<Suspense>`, as Next.js requires for `useSearchParams`.

## Kept with the history entry: `entryState`

A form that is half filled in, or a panel that is open, should be as you left it when you go to another page and press Back, and after a reload. SvelteKit calls this a snapshot. `entryState(name, initial)` is `$state` that belongs to the current history entry.

```tsx file=note.tsx
import { $state } from '@re-runes/react';
import { entryState } from '@re-runes/react/reactivity';

export function Note() {
  const note = $state(entryState('note', ''));
  return <textarea value={note.current} onChange={(e) => (note.current = e.target.value)} />;
}
```

- **Each entry has its own value.** Going to a page by a link adds an entry, and it starts from `initial`. Back and Forward bring each entry's value back, and so does a reload. A link to the URL you are already on does not add an entry (the browser replaces it), so the value stays.
- **It is stored in `sessionStorage`,** under a key made of the entry and `name`, so it lasts as long as the tab. Anything in the page's script can read it.
- **It needs the [Navigation API](https://developer.mozilla.org/docs/Web/API/Navigation_API)** for the key of an entry. Where a browser has none, it is plain state: it works on the page but is not kept. Check which browsers you support. `history.state` does not do instead: Next.js replaces it whenever it updates the URL.
- **Names are per entry,** so two `entryState('note', …)` on one page share one value. Use different names for different values.
- **The first paint is `initial`,** as with [`persisted`](#kept-in-the-browser-persisted), and the value of the entry follows after hydration.
- It also works at module level, in a `*.rune` file: it then follows the entry as the user moves between pages, and shows the value of the one they are on.
