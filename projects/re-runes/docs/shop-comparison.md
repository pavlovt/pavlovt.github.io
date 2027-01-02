# The online shop, twice: `resource` and TanStack Query

The shop of [Classes](classes.md#building-an-apps-state-from-classes) is built as a running app two times, with the same pages, the same fake server and the same browser tests. In one the server data is read with [`resource`](resource.md), in the other with [TanStack Query](tanstack-query.md). Read the code side by side to see what each one asks of you.

- [`examples/shop-resource`](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource): classes for the catalog, cart, session, orders and checkout, and `resource()` for what comes from the server. The classes are the ones of the Classes page.
- [`examples/shop-tanstack`](https://github.com/pavlovt/re-runes/tree/main/examples/shop-tanstack): the same shop with `useQuery` and `useMutation`. Classes keep only what the customer is doing (the search, the cart, the address, the filter).

Both are React, Vite and React Compiler. The same shop in [Vue and Angular](#other-frameworks) is at the end of this page.

## Run them

The apps install the built packages of this repository, so build it first. In PowerShell, from the root of the repository:

```powershell
npm install
npm run build
cd examples\shop-resource
npm install
npm run dev
```

Use `examples\shop-tanstack` for the other one. Each has `npm test`, which builds the repository, type-checks the app and runs its browser tests against the dev server and a production build.

The server is a small fake in the page (`src/mock-server.ts`, the same file in all the apps): it answers `fetch('/api/...')` after 150 ms and lists every request in `window.requests`, which is what the tests count. Add `?fail=products` to the address to make the first list of products fail, or `?fail=place` to make the first order fail.

## What the shop does

- A list of products with a search. The whole list is fetched once, and the search runs in the browser.
- A product's page. A product that was seen shows at once when the customer comes back to it, and is not fetched again for a minute.
- A cart that is kept in `localStorage`, and survives a reload. It works out the total from the prices of the catalog.
- Sign in and sign out.
- Checkout: an address, then an order. Placing it empties the cart and fetches the order history again.
- The order history, which is not asked for before the customer has signed in, and which the server filters (`all` or `open`). Each filter keeps its own list, and the list before is dimmed while the next one loads.
- A loading state, an error with a way to try again, and an error for a failed order. Every failed request also shows in one banner, with one handler and no code in the components.

Both apps pass the same file of 7 browser tests (`tests/shop.spec.ts`), in the dev server and in a production build, with the same expectations of how many requests are sent.

## How big they are

Lines of source, without the fake server and without tests, counted with `wc -l`:

| | `shop-resource` | `shop-tanstack` |
|---|---:|---:|
| Server calls (`shop/api.ts`) | 22 | 22 |
| Classes (`cart`, `catalog`, `checkout`, `orders`, `session`, `shop`, `instance`, `failures`) | 261 | 117 |
| Queries and mutations (`shop/queries.ts`) | 0 | 66 |
| Components, `App` and `main` | 170 | 211 |
| **Total** | **453** | **416** |
| Production build, JavaScript | 294.6 kB, 91.3 kB gzipped | 315.6 kB, 97.3 kB gzipped |

The TanStack shop has fewer lines, about 8% fewer. The reason is where the code went, not that there is less of it: the rules that were in classes (when an order can be placed, the total of the cart, whether a request is under way) are in components now, 41 lines more of them. The bundle of the `resource` shop is 21 kB smaller (6 kB gzipped): both have `@re-runes/react` for the state, and the TanStack shop adds TanStack Query on top of it.

Same lines, file by file: `api.ts` is identical. `cart.rune.ts` loses its reference to the catalog (and with it the total); `session.rune.ts` disappears, because who is signed in is a query; `orders.rune.ts` shrinks to the filter.

## The same feature in both

### Reading the products

With `resource`, the class that owns the list owns the request. Its source and the `staleTime` are in one place, and the components read `current`, `loading` and `error`:

```text
// shop-resource: shop/catalog.rune.ts
this.products = $state.raw(
  resource((context) => api.products(context.signal), { initial: products, staleTime: 60_000, name: 'products', groups: [requests] }),
);
this.details = $state.raw(
  resource(
    () => this.selected,
    (id, { signal }) => api.product(id, signal),
    { staleTime: 60_000, name: 'product details', groups: [requests] },
  ),
);
```

```text
// shop-resource: components/ProductList.tsx
const { catalog } = shop;
const { products } = catalog;
if (products.loading && !products.current) return <p>Loading…</p>;
if (products.error && !products.current) return <button onClick={() => products.refetch()}>Try again</button>;
```

With TanStack Query, the request is described once, as options, and each component that needs the data calls the hook:

```text
// shop-tanstack: shop/queries.ts
export const productsQuery = queryOptions({
  queryKey: ['products'],
  queryFn: ({ signal }) => api.products(signal),
  staleTime: 60_000,
});
export const productQuery = (id: string) =>
  queryOptions({ queryKey: ['product', id], queryFn: ({ signal }) => api.product(id, signal), staleTime: 60_000 });
```

```text
// shop-tanstack: components/ProductList.tsx
const products = useQuery(productsQuery);
if (products.isPending) return <p>Loading…</p>;
if (products.isError) return <button onClick={() => products.refetch()}>Try again</button>;
```

Two differences show here. The details of a product follow `catalog.selected` by themselves with `resource`, because the source reads that field. With TanStack the component that shows the product is given the id and calls `useQuery(productQuery(id))`: the state that decides what is fetched is a prop, not a field. And the `resource` list is read by the class too (`catalog.visible` filters it, `cart.total` prices the lines with it), while a query made with `useQuery` can be read only by a component, so the filter became `catalog.filter(products)` and the total moved into `CartSummary`. That is a choice of this app, not a limit of TanStack Query with re-runes: [`createQuery`](tanstack-query.md#hooks-or-createquery) of `@re-runes/react/query` makes a query that a class reads as state, as `catalog.products` is read here, and a class can own its mutations with `createMutation`. It is React only, and the shop uses the hooks, which is how most TanStack apps are written.

### A product that was seen

In both, going back to a product that was fetched shows it at once with no "Loading…", and sends no second request. Both keep the answer for a minute (`staleTime: 60_000`). It is the same test, and neither needed code for it beyond the option.

### Placing an order

With `resource`, a plain method sends the order, and then tells the history to fetch again:

```text
// shop-resource: shop/checkout.rune.ts
async place() {
  if (!this.canPlace) return;
  this.placing = true;
  this.error = null;
  try {
    const order = await api.placeOrder({ lines: $state.snapshot(this.cart.lines), address: $state.snapshot(this.address) });
    this.orderId = order.id;
    this.cart.clear();
    await this.orders.history.invalidate();
  } catch (error) {
    this.error = error instanceof Error ? error.message : String(error);
  } finally {
    this.placing = false;
  }
}
```

With TanStack Query, a mutation knows whether it is pending and whether it failed, so the class has no `placing` and no `error`:

```text
// shop-tanstack: components/CheckoutForm.tsx
const place = useMutation({
  mutationFn: api.placeOrder,
  onSuccess: async (order) => {
    checkout.placed(order.id);
    cart.clear();
    await client.invalidateQueries({ queryKey: ['orders'] });
  },
});
const canPlace = cart.count > 0 && checkout.filled && !place.isPending;
```

This is the place where TanStack Query is plainly shorter: the three states of a write come with it, and `invalidateQueries` finds every list of orders by the start of the key. What it costs, with the hooks, is that the rule "can the order be placed" is in the component now, next to the mutation, and a test of it needs React. With `resource` the rule is a `$derived` field of `Checkout`, and the test of the [Classes page](classes.md#testing-a-store) needs no component. (`createMutation` would let `Checkout` own the mutation and the rule, in React only.)

### Who is signed in

`Session` is a class with a `user` field in the `resource` shop, because the customer signs in and out, and the Order history reads `session.user` in its source, to wait and to key the list by user (`Shop.signOut` calls `clear()` on the list, empties the cart, and resets the checkout). In the TanStack shop it is a query with two mutations (`useSession` in `queries.ts`), and every component that needs to know calls the hook; the `enabled` option of the orders query does the waiting, and the key has the user's id, so that another user is another key. Signing out removes the orders from the cache (`removeQueries`), and empties the cart and the checkout form:

```text
// shop-tanstack: components/OrderHistory.tsx
const { user } = useSession();
const history = useQuery({ ...ordersQuery(user?.id ?? '', orders.filter), enabled: user !== null });
```

```text
// shop-resource: shop/orders.rune.ts
resource(
  () => (this.session.user ? { user: this.session.user.id, filter: this.filter } : undefined),
  ({ filter }, { signal }) => api.orders(filter, signal),
  { staleTime: 30_000, keepPrevious: true, name: 'orders', groups: [requests] },
);
```

### The list before, and one place for errors

While another filter loads, both keep the list before on screen and dim it: `keepPrevious` and `history.previous` in the `resource` shop, `placeholderData` and `isPlaceholderData` in the other. With TanStack, `placeholderData` is a function here that looks at the user's id in the key, since the data before may be another user's. In the `resource` shop, `clear()` at the sign-out drops it.

A failed request is heard once for the whole app. The `resource` shop has a group with an `onError`, and each resource names the group. The TanStack shop gives one to its `QueryCache`, which hears every query with nothing to name:

```text
// shop-resource: shop/failures.rune.ts
export const requests = resourceGroup('requests', {
  onError: (_error, name) => {
    failures.message = `Could not load: ${name}`;
  },
});
```

```text
// shop-tanstack: shop/queries.ts
queryCache: new QueryCache({
  onError: (_error, query) => {
    failures.message = `Could not load: ${query.queryKey[0]}`;
  },
}),
```

## What is easier with which

**With `resource`:**

- Server data is state like the rest. A derived field can use it, a class can own it with the rules, and a source can read any field. There is nothing to wire between "what the customer is doing" and "what is fetched".
- The classes are the same in React, Vue and Angular (see below). The hooks of the TanStack shop are React only: Vue and Angular have their own adapters, with other APIs.
- No provider, no query client, no keys to keep in step with the filters. The source is the key.
- The bundle is smaller (see the table above), though the source is not: the TanStack shop has fewer lines.

**With TanStack Query:**

- Writes. `useMutation` gives `isPending`, `error` and a place for `onSuccess`, `onError` and `onSettled`. `resource` leaves writes to you, which is a `try` and a `finally` per method.
- The cache is global: any component can read or change any query by its key (`setQueryData`, `invalidateQueries` with a prefix). A `resource` is a value that a class holds, and only the code that has the class can reach it.
- Things the shop does not need but a larger one does: lists with pages and infinite lists, optimistic updates, retries with a delay (set to off in this example, so that the error shows at once), a devtools panel, prefetching and rendering on the server with a dehydrated cache.
- It is a library that many people already know, and that has an answer for most of the questions.

## What the two do by themselves

Both shops keep an answer for the same time (`staleTime`), and the tests do not tell them apart. They do not behave the same in every way:

- **Window focus and reconnecting.** TanStack Query refetches a stale query when the window gets focus and when the network comes back (`refetchOnWindowFocus` and `refetchOnReconnect` are on by default), and the TanStack shop keeps those defaults. `resource` does that only when asked (`refetchOnFocus: true`), and the `resource` shop does not ask. So after a minute away, the TanStack shop shows the page and fetches again when the customer comes back, and the `resource` shop shows what it had.
- **Retries.** TanStack Query retries a failed query three times, with growing delays. `resource` does not retry. The TanStack shop turns retries off (`retry: false` in `queries.ts`), so that an error shows at once and the two can run the same test.
- **How long answers are kept.** TanStack Query collects a query that nothing reads after five minutes (`gcTime`). A `resource` keeps its last 50 answers (`max`), for as long as the class that holds it lives.

## Which one

For this shop, either works, and the tests of the two apps are the same. Pick `resource` when the server data is read by classes and by derived state, when the same code has to run in React, Vue and Angular, or when what you read is a handful of lists that follow state. Pick TanStack Query when the app has many writes that need a state of their own, needs the paging or the optimistic updates, or when a global cache that any component can reach is what you want. The two also work in one app, each for what it does well. [When `resource` is not enough](resource.md#when-resource-is-not-enough) has the longer list, and [TanStack Query](tanstack-query.md) has the way to read a query as state.

## Other frameworks

The shop with `resource` is built for Vue and Angular too, as [`examples/shop-resource-vue`](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource-vue) and [`examples/shop-resource-angular`](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource-angular). They have the same fake server, the same pages and the same `tests/shop.spec.ts` as the React one, with the same number of requests expected in each test. There is no TanStack variant of them.

The classes are the same files. The eight files of `shop/` (`api.ts`, `cart.rune.ts`, `catalog.rune.ts`, `checkout.rune.ts`, `failures.rune.ts`, `orders.rune.ts`, `session.rune.ts`, `shop.rune.ts`) and `instance.rune.ts` differ from the React ones only in the two import lines (`@re-runes/react` becomes `@re-runes/vue` or `@re-runes/angular`, with `/reactivity` for `resource` and `persisted`), and in two details:

- In Angular, `$state<string | undefined>()` with no argument does not type-check, so `selected` is `$state<string | undefined>(undefined)`.
- In Angular, `@angular/core` has a `resource()` of its own, so the classes import it from `@re-runes/angular/reactivity` by name, with a comment.

Only the views and the wiring are different:

| | React | Vue | Angular |
|---|---|---|---|
| Classes in `shop/` | 283 lines in 9 files | the same | the same |
| Views | `components/*.tsx` (7 files), `App.tsx`, `main.tsx` (170 lines) | `components/*.vue` (7 files) and `App.vue`, `main.ts` (151 lines) | `components/*.ts` with inline templates (7 files), `app.ts` (214 lines) |
| Wiring | `vite.config.ts` with `reRunes()` and React Compiler | `vite.config.ts` with `reRunes()` and the Vue plugin | `angular.json` with the `@re-runes/angular` builder, `app.config.ts`, a server for the production build |
| Checked by | `tsc` | `vue-tsc` | `ng build` |
| Browser tests | `tests/shop.spec.ts`, dev and prod | the same file | the same file |

Two things differ by design. The shop is made at module level (`instance.rune.ts`), so in Vue and Angular its resources are never stopped, as [resource](resource.md#lifetime-and-the-frameworks) says; a comment in the file says so. And the Angular app is rendered in the browser (`RenderMode.Client`): module state is shared by every request on a server, so a shop made at module level is for a page that one browser owns. For a rendered app, make the shop per request, as [Classes](classes.md#where-the-root-lives) shows for Next.js.
