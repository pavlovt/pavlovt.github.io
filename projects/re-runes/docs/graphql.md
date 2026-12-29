# GraphQL

GraphQL needs nothing special from re-runes. A query is a [`resource`](resource.md) whose source is the variables. A mutation is a plain async function that writes its answer, or says what it made old. A subscription is an `$effect` that changes the answer of a query.

The samples on this page are React. In Vue and Angular the resources are the same, from `@re-runes/vue/reactivity` and `@re-runes/angular/reactivity`. A whole store built this way, with a catalogue, a cart, a checkout, an account and a live stock, is in [`examples/store-graphql`](https://github.com/pavlovt/re-runes/tree/main/examples/store-graphql). The same store with an admin, on published packages, is in Hino's repository in [React](https://github.com/pavlovt/hino/tree/main/integrations/store-react), [Vue](https://github.com/pavlovt/hino/tree/main/integrations/store-vue) and [Angular](https://github.com/pavlovt/hino/tree/main/integrations/store-angular).

## The client

Any function that sends a query and takes an `AbortSignal` will do. This one is complete, for an endpoint that answers JSON:

```ts file=client.ts
export interface GraphqlFault {
  message: string;
  path?: (string | number)[];
  extensions?: Record<string, unknown>;
}

export class GraphqlError extends Error {
  readonly errors: GraphqlFault[];

  constructor(errors: GraphqlFault[]) {
    super(errors[0]?.message ?? 'The query failed');
    this.errors = errors;
  }
}

/** The text of an operation, with the types of its answer and its variables. */
export type Operation<Data, Variables> = string & { readonly types?: (variables: Variables) => Data };

interface Answer<Data> {
  data?: Data | null;
  errors?: GraphqlFault[];
}

/** Gives the answer as it came, with the errors of its parts. */
export async function ask<Data, Variables>(
  operation: Operation<Data, Variables>,
  variables: Variables,
  signal?: AbortSignal,
): Promise<Answer<Data>> {
  const response = await fetch('/api/graphql', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query: operation, variables }),
    signal,
  });
  return (await response.json()) as Answer<Data>;
}

/** Gives the data, and throws if any part of it failed. */
export async function send<Data, Variables>(operation: Operation<Data, Variables>, variables: Variables, signal?: AbortSignal): Promise<Data> {
  const { data, errors } = await ask(operation, variables, signal);
  if (errors?.length || !data) throw new GraphqlError(errors ?? []);
  return data;
}
```

The types here are written by hand, to keep the page short. In an app let a tool make them from the schema, such as [gql.tada](https://gql-tada.0no.co), which the example uses, or GraphQL Code Generator.

```ts file=operations.ts
import type { Operation } from './client';

export interface Product {
  id: string;
  name: string;
  stock: number;
  rating: number | null;
}

export const ProductDetails: Operation<{ product: Product | null }, { id: string }> = `
  query ProductDetails($id: ID!) { product(id: $id) { id name stock rating } }
`;

export const ProductList: Operation<{ products: Product[] }, { search?: string; after?: string }> = `
  query ProductList($search: String, $after: String) {
    products(search: $search, after: $after) { id name stock rating }
  }
`;

export const Rate: Operation<{ rate: Product }, { id: string; stars: number }> = `
  mutation Rate($id: ID!, $stars: Int!) { rate(id: $id, stars: $stars) { id name stock rating } }
`;

export const Home: Operation<{ offers: Product[] | null; news: { id: string; title: string }[] | null }, object> = `
  query Home { offers { id name stock rating } news { id title } }
`;
```

Do not put a client with a cache of its own, such as Apollo Client or urql, behind a `resource`: two caches would answer for the same data. Use one or the other.

### With `hinojs/client` and gql.tada

The stores use `createGraphqlClient` of [`hinojs/client`](https://pavlovt.github.io/projects/hino/docs/graphql/), which keeps no cache. gql.tada gives the types of the variables and the answer, so a fetcher and a mutation need none of their own:

```ts file=cart.rune.ts
import { resource, resourceGroup } from '@re-runes/react/reactivity';
import { graphql } from 'gql.tada';
import { createGraphqlClient } from 'hinojs/client';

export const gql = createGraphqlClient({ path: '/api/graphql' });

const CartDetails = graphql(`query CartDetails { cart { itemCount total } }`);
const AddToCart = graphql(`
  mutation AddToCart($variantId: ID!) { addToCart(variantId: $variantId) { itemCount total } }
`);

/** What belongs to one user. */
export const visitor = resourceGroup('visitor');

export const cart = resource(({ signal }) => gql.send(CartDetails, {}, { signal }), { groups: [visitor] });

/** Another number for each user who comes. */
let visit = 0;
/** The number of the newest mutation of the cart. */
let newest = 0;

export function userChanged() {
  visit += 1;
  visitor.clear();
}

export async function addToCart(variantId: string) {
  const here = visit;
  const mine = ++newest;
  const { addToCart } = await gql.send(AddToCart, { variantId });
  // Of the user who left, or older than another one: ask what the cart holds now.
  if (here !== visit || mine !== newest) void cart.invalidate();
  else cart.set({ cart: addToCart });
}
```

`set()` has no order: it takes what it is given and drops a request that is running. When a user clicks twice, the older answer may come last and would replace the newer one. Hence the number. `clear()` drops requests and answers of resources, not mutations that are under way, hence `visit`.

## Queries

The source gives the variables, and the fetcher sends them. When they change, the request that runs is aborted, and each set of variables has an answer of its own. `undefined` means "do not ask yet".

```ts file=store.rune.ts
import { $state } from '@re-runes/react';
import { resource, resourceGroup } from '@re-runes/react/reactivity';
import { send } from './client';
import { ProductDetails, ProductList } from './operations';

export const view = $state({ product: undefined as string | undefined, search: '' });

/** Every answer that shows a product. */
export const products = resourceGroup('products');

export const details = resource(
  () => (view.product === undefined ? undefined : { id: view.product }),
  (variables, { signal }) => send(ProductDetails, variables, signal),
  { staleTime: 30_000, groups: [products] },
);

export const list = resource(
  () => ({ search: view.search }),
  (variables, { signal }) => send(ProductList, variables, signal),
  { staleTime: 30_000, keepPrevious: true, groups: [products] },
);
```

```tsx file=product-page.tsx
import { details } from './store.rune';

export function ProductPage() {
  if (details.error) return <p role="alert">The product could not be loaded.</p>;
  if (!details.current) return <p>Loading</p>;
  const { product } = details.current;
  if (!product) return <p>There is no such product.</p>;
  return (
    <p>
      {product.name}, {product.stock} left
    </p>
  );
}
```

- Give only what the query needs. The variables are the key, so a value that changes for another reason asks again.
- For a page of a list, put its cursor or number in the variables. Each page is then kept.
- An `error` is what `send` threw, so `details.error instanceof GraphqlError` gives you the `extensions` that the server set.

## Mutations

The answer of a mutation can often be written instead of asked for. There are three cases:

| What the mutation answers | What to do |
|---|---|
| All the fields that a query asks for | `set(answer, { for: variables })` |
| Some of them | `update(fn, { for: variables })` |
| Nothing that a query shows, or it changes answers that you cannot list | `invalidate()` of the resource, or of a [group](resource.md#several-resources-at-once) |

```ts file=actions.ts
import { send } from './client';
import { Rate } from './operations';
import { details, products } from './store.rune';

export async function rate(id: string, stars: number) {
  const { rate } = await send(Rate, { id, stars });
  // The lists show the rating too, and so may the page of the product: all of them are old now.
  void products.invalidate();
  // This one is known, so it is shown, and not asked for. `id` may no longer be the product that is open.
  details.set({ product: rate }, { for: { id } });
}
```

`for` is what the source gives for that answer, so for a query it is the variables, and the order of their keys does not matter. A variable that is `undefined` does: `{ id, after: undefined }` is another key than `{ id }`. Without it the answer is written for the variables of now: if the user has gone to another product meanwhile, it would show there under the wrong address.

Write the fragment once and use it in the query and in the mutation. The answer then has the fields that `set()` needs, and TypeScript reports it when one is missing.

Answers come in any order, and `set()` does not know which mutation was sent later: number the mutations whose answers replace each other, as [`addToCart` above](#with-hinojsclient-and-gqltada) does.

## Data that belongs to a user

Make a group of those resources and call its `clear()` when another user signs in or out: see [Data that belongs to a user](resource.md#data-that-belongs-to-a-user).

A page that the browser restores from its back/forward cache comes back with its memory, so with the data of then, although the user may have signed out since. No request is made for it. Clear it on `pageshow`, in code that runs in the browser only:

```ts file=restored.ts
import { userChanged } from './cart.rune';

window.addEventListener('pageshow', (event) => {
  if (event.persisted) userChanged();
});
```

`clear()` asks again for what is on the screen. A resource that is not in the group, such as one for the header with the user's name, needs a `clear()` of its own here: `invalidate()` keeps showing the old name while the request runs, and for good when it fails.

## Subscriptions

Keep the query as the one place for the data, and let the events change it. `update()` is made for that: an event has a part of the answer, so it does not make the rest fresh, and it does not drop a request that is running.

```ts file=stock.ts
import { details } from './store.rune';

export interface StockEvent {
  id: string;
  stock: number;
}

/** Writes the events into the product, until the signal is aborted. */
export async function applyStock(events: AsyncIterable<StockEvent>, signal: AbortSignal) {
  try {
    for await (const { id, stock } of events) {
      if (signal.aborted) return;
      details.update(({ product }) => ({ product: product && { ...product, stock } }), { for: { id } });
    }
  } catch (error) {
    if (!signal.aborted) console.warn('The stock is no longer live', error);
  }
}
```

```tsx file=live-stock.tsx
import { $effect } from '@re-runes/react';
import { applyStock, type StockEvent } from './stock';

interface Props {
  id: string;
  /** Your client's subscription, such as `iterate` of `graphql-ws` or `graphql-sse`. */
  listen: (id: string, signal: AbortSignal) => AsyncIterable<StockEvent>;
}

export function LiveStock({ id, listen }: Props) {
  $effect(() => {
    const controller = new AbortController();
    void applyStock(listen(id, controller.signal), controller.signal);
    return () => controller.abort();
  });
  return null;
}
```

- Pass a `listen` that stays the same between renders, such as a function of a module. A new one on every render starts the subscription again.
- An event that comes before the first answer changes nothing, since there is no answer to change.
- An event can come while a request runs whose answer was read before it. That answer then replaces it, until the next event. If that matters, keep the newest event in `$state.raw` and apply it in an `$effect` that reads `current`, so that it is applied again to each new answer. The example does so.
- An event that only says "something changed" calls `invalidate()`. Several in a row, in the same task, make one request.
- An event that has the whole answer is written with `set()`, which drops a request that is running.
- With `hinojs/client`, `listen` is `gql.listen(Document, variables, { signal })`. The loop throws when the signal stops it, so catch it, as `applyStock` does.

## Vue and Angular

A resource made outside a component (in Angular, or a service) is never stopped once it has been read: it goes on following its source after the page that showed it is left. So an `invalidate()` or a `clear()` sends its request although nothing shows the answer. In React it stops when no component reads it.

Make the resource in `setup` or a service, or give it a source that is `undefined` on other pages, also when the query has no variables:

```ts file=pages.rune.ts
import { $state } from '@re-runes/vue';
import { resource } from '@re-runes/vue/reactivity';

export const view = $state({ page: 'home' });

export const cart = resource(
  () => (view.page === 'cart' ? {} : undefined),
  async (_, { signal }) => {
    const response = await fetch('/api/cart', { signal });
    return (await response.json()) as { itemCount: number };
  },
);

// From another page, `for` keeps the answer for when the cart is opened.
export const cartIs = (answer: { itemCount: number }) => cart.set(answer, { for: {} });
```

In Angular the same code imports from `@re-runes/angular`.

## Errors in a part of the answer

GraphQL can answer with `data` and `errors` together: one field failed, and the others are there. `send` above throws for that, which is right for most pages. For a page made of independent parts, let the errors be a part of the answer:

```ts file=home.rune.ts
import { resource } from '@re-runes/react/reactivity';
import { ask, GraphqlError } from './client';
import { Home } from './operations';

export const home = resource(
  async ({ signal }) => {
    const { data, errors = [] } = await ask(Home, {}, signal);
    // Nothing came: an error of the whole query.
    if (!data) throw new GraphqlError(errors);
    return { data, errors };
  },
  { staleTime: 60_000 },
);

/** Did this field fail? `null` without an error is an answer. */
export const failed = (field: string) => home.current?.errors.some((error) => error.path?.[0] === field) ?? false;
```

```tsx file=home-page.tsx
import { failed, home } from './home.rune';

export function HomePage() {
  if (home.error) return <p role="alert">The page could not be loaded.</p>;
  if (!home.current) return <p>Loading</p>;
  const { news, offers } = home.current.data;
  return (
    <>
      {failed('offers') ? <p role="alert">The offers could not be loaded.</p> : <p>{offers?.length ?? 0} offers</p>}
      <ul>
        {news?.map((item) => (
          <li key={item.id}>{item.title}</li>
        ))}
      </ul>
    </>
  );
}
```

An answer with a failed part is kept like any other, for the whole `staleTime`. Offer a button that calls `home.refetch()`.

A mutation can fail in a part too. If an order was placed and its payment failed, `data` has the order: look at `data` first, and at `errors` only when it is missing.

## What this does not do

- **There is no cache by object.** An answer is kept for its variables, whole. The same product in a list and on its own page is two copies, and a mutation that changes one does not change the other: that is what the groups are for. An app in which many queries show the same objects, and must agree without being told, is better served by a client that normalizes (Apollo Client, urql with Graphcache, Relay).
- **Nothing checks that a group is complete.** A resource that should have named a group and did not shows an old answer, with no error.
- **A list that grows as you scroll** has no support: a resource keeps each page as an answer of its own. Show one page at a time, or use [TanStack Query](tanstack-query.md), whose `useInfiniteQuery` takes the same `send`.
- **Server rendering with GraphQL has not been tried.** `load()`, `dehydrate()` and `hydrate` do not know what the fetcher does, so [the way for any resource](resource.md#server-rendering) should work, but the example renders in the browser only.
- **Requests are not batched or merged.** Two resources send two queries. If a page needs both at once, write one query.
