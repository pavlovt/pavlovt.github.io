# Classes

A class keeps state and the code that changes it in one place. Its fields are runes, its methods are plain methods, and TypeScript knows its type without a separate interface. It suits state that has rules ("a quantity is never below one"), state you need many of (one per tab, per row, per form), and a store that grows large enough to be split into parts.

This page starts with the rules of a single class, then shows how to build the state of a whole application from classes, with an online shop as the example.

## A first class

```ts file=counter.rune.ts
import { $derived, $state } from '@re-runes/react';

export class Counter {
  count = $state(0);
  step: number;
  double = $derived(this.count * 2);

  constructor(step = 1) {
    this.step = $state(step);
  }

  increment() {
    this.count += this.step;
  }

  reset() {
    this.count = 0;
  }
}

// One for the whole app.
export const likes = new Counter();
```

```tsx file=counter.tsx
import { useFactory } from '@re-runes/react';
import { Counter, likes } from './counter.rune';

export function Counters() {
  // One for each `Counters` on the page.
  const own = useFactory(() => new Counter(5));

  return (
    <div>
      <button onClick={() => likes.increment()}>likes: {likes.count}</button>
      <button onClick={() => own.increment()}>
        own: {own.count} (double {own.double})
      </button>
    </div>
  );
}
```

- [`useFactory`](use-factory.md) makes one instance for each component that calls it, and ends its effects with the component. `likes` above is made once, for everyone.
- A class with runes is declared at the top level of a rune file (a file whose name ends in `.rune.ts`, `.rune.tsx` and so on, see [Shared modules](shared-modules.md)).
- `$state`, `$state.raw`, `$derived` and `$derived.by` can be field initializers, or be assigned by a top-level statement of the constructor, as `step` is. The constructor form is for a value that comes from an argument.
- A component reads fields directly. It renders again when a field it read changes, and only then.
- Plain fields (`step: number` with no rune) are not state. Changing one updates nothing.

Unlike `$state({ … })`, an instance is not made deeply reactive as a whole: only its rune fields are. What a rune field holds is reactive as usual, so `items = $state<string[]>([])` gives a reactive array.

## Fields

### `$state` and `$state.raw`

`$state` makes what it holds deeply reactive: `this.items.push(x)` and `this.items[0].qty++` update the screen.

`$state.raw` only follows assignment of the field itself. Use it for a large value that you replace as a whole, such as a list that comes from the server, and for references to other instances (see [Stores that use other stores](#stores-that-use-other-stores)).

```ts file=feed.rune.ts
import { $state } from '@re-runes/react';

type Post = { id: string; title: string };

export class Feed {
  // Replaced as a whole: no need to make every post reactive.
  posts = $state.raw<Post[]>([]);
  // Changed in place.
  hidden = $state<string[]>([]);

  receive(posts: Post[]) {
    this.posts = [...this.posts, ...posts];
  }

  hide(id: string) {
    this.hidden.push(id);
  }
}
```

### `$derived` and `$derived.by`

A derived field is computed from other fields of the instance when it is read, and kept until one of them changes.

```ts file=form.rune.ts
import { $derived, $state } from '@re-runes/react';

export class SignUpForm {
  email = $state('');
  password = $state('');
  emailValid = $derived(this.email.includes('@'));
  errors = $derived.by(() => {
    const errors: string[] = [];
    if (!this.emailValid) errors.push('Enter an email address');
    if (this.password.length < 8) errors.push('Use at least 8 characters');
    return errors;
  });
}
```

- `$derived(expression)` for one expression, `$derived.by(() => …)` for a block.
- A derived field that reads a field assigned only in the constructor needs `$derived.by`, or TypeScript reports error 2729 ("used before its initialization").
- A derived field cannot read state of the module, such as another store imported from a rune file, a value of `@re-runes/react/reactivity/window` such as `innerWidth`, or something imported through a barrel that leads to shared state. That is a compile error. Pass the other store to the constructor instead, as in [Stores that use other stores](#stores-that-use-other-stores).

### Private fields and getters

A private field (`#name`) can be a rune too. With a getter in front, the outside can read it but only the class's methods can change it. This keeps rules in one place.

```ts file=stock.rune.ts
import { $derived, $state } from '@re-runes/react';

export class Stock {
  #units = $state(0);
  #reserved = $state(0);
  available = $derived(this.#units - this.#reserved);

  get units() {
    return this.#units;
  }

  receive(count: number) {
    if (count <= 0) throw new Error('count must be positive');
    this.#units += count;
  }

  reserve(count: number) {
    if (count > this.available) return false;
    this.#reserved += count;
    return true;
  }
}
```

A component that reads `stock.units` updates when `#units` changes. A getter is computed again on each read. Use a `$derived` field when the computation is costly or when you want it cached.

## Methods

Methods are plain methods: there is no `action` to mark them with.

A method passed on its own loses `this`, as in any JavaScript class. Either wrap it in an arrow at the call site, or declare it as an arrow field:

```ts file=toggle.rune.ts
import { $state } from '@re-runes/react';

export class Toggle {
  on = $state(false);

  // A method: call it as `toggle.flip()`, or pass `() => toggle.flip()`.
  flip() {
    this.on = !this.on;
  }

  // An arrow field: `onClick={toggle.close}` works, and its identity never changes.
  close = () => {
    this.on = false;
  };
}
```

```tsx file=toggle.tsx
import { useFactory } from '@re-runes/react';
import { Toggle } from './toggle.rune';

export function Menu() {
  const menu = useFactory(() => new Toggle());
  return (
    <div>
      <button onClick={() => menu.flip()}>{menu.on ? 'Close' : 'Open'} menu</button>
      {menu.on && <button onClick={menu.close}>×</button>}
    </div>
  );
}
```

Arrow fields are worth it for methods you pass to children wrapped in `memo`, because the function stays the same from one render to the next. Each instance gets its own copy of an arrow field, which only matters for classes you make by the thousand.

### Async methods

An async method can write fields before and after `await`. Each write updates the screen. Keep loading and error state as fields, next to the data.

```ts file=profile.rune.ts
import { $state } from '@re-runes/react';

type Profile = { name: string; bio: string };

export class ProfileEditor {
  profile = $state<Profile>({ name: '', bio: '' });
  saving = $state(false);
  error = $state<string | null>(null);

  async save() {
    this.saving = true;
    this.error = null;
    try {
      const response = await fetch('/api/profile', {
        method: 'PUT',
        body: JSON.stringify($state.snapshot(this.profile)),
      });
      if (!response.ok) throw new Error(`Saving failed (${response.status})`);
    } catch (error) {
      this.error = error instanceof Error ? error.message : String(error);
    } finally {
      this.saving = false;
    }
  }
}
```

`$state.snapshot` gives a plain copy for code that should not see state proxies, such as `JSON.stringify` or a Server Action.

#### Server data in a class

A method like `save` is a write. Data that a class only reads from a server, with its `loading`, `error` and a request that is replaced when what it depends on changes, is what [`resource`](resource.md) is for, so it does not need a hand-written `loading` flag, an `async load()` and a guard against answers that arrive late. A class holds a resource in a `$state.raw` field, as it holds any other instance, and makes it in the constructor, after the fields that its source reads:

```ts file=notes.rune.ts
import { $state } from '@re-runes/react';
import { resource, type Resource } from '@re-runes/react/reactivity';

type Note = { id: number; text: string };

export class Notes {
  folder = $state('inbox');
  notes: Resource<Note[]>;

  constructor() {
    this.notes = $state.raw(
      resource(
        () => this.folder,
        (folder, { signal }) => fetch(`/api/notes?folder=${folder}`, { signal }).then((r) => r.json() as Promise<Note[]>),
      ),
    );
  }

  open(folder: string) {
    this.folder = folder;
  }
}
```

A component reads `notes.notes.current`, `.loading` and `.error`. The resource is lazy, so it fetches when the first component reads it, and it stops with the last one. The online shop below uses it for its products, a product's details and the order history.

## Using an instance in a component

| Where the instance lives | How | Lives as long as |
|---|---|---|
| One for the whole app | `export const x = new X()` in a rune file | the page |
| One for a component | `useFactory(() => new X())` | the component |
| Several in a component's state | `$state([new X(), new X()])` | the component |
| One for a part of the tree, or for one request on the server | `createContextStore(() => new X())` | the provider |

`new X()` written directly in a component body throws in development, because it would make a new instance, with new state, on every render.

What a component reads during render is not a frozen copy of the instance: calling its methods in a handler works. Assigning a field from a component (`todo.done = true`) also works, but React Compiler then skips that component, so prefer a method.

An instance can be passed to a child as a prop. The child updates for the fields it reads, as long as the instance came from a component with runes or from a rune file. One that comes through `useState`, `useRef` or `useMemo` is not followed; development warns about it.

## Effects in a class

A constructor can create effects. They belong to whoever made the instance: `useFactory` and `createContextStore` start them when the component or provider mounts and stop them when it unmounts.

```ts file=clock.rune.ts
import { $effect, $state } from '@re-runes/react';

export class Clock {
  now = $state(Date.now());

  constructor(ms = 1000) {
    $effect(() => {
      const id = setInterval(() => (this.now = Date.now()), ms);
      return () => clearInterval(id);
    });
  }
}
```

```tsx file=clock.tsx
import { useFactory } from '@re-runes/react';
import { Clock } from './clock.rune';

export function Time() {
  const clock = useFactory(() => new Clock());
  return <time>{new Date(clock.now).toLocaleTimeString()}</time>;
}
```

An instance made at module level has no owner, so `$effect` in its constructor throws. Wrap the effects in `$effect.root` and keep the function it returns, which stops them:

```ts file=title.rune.ts
import { $effect, $state } from '@re-runes/react';

export class DocumentTitle {
  text = $state('Shop');
  stop: () => void;

  constructor() {
    this.stop = $effect.root(() => {
      $effect(() => {
        document.title = this.text;
      });
    });
  }
}
```

## Inheritance

A subclass inherits rune fields and can add its own. This is a way to share behaviour between stores, such as the loading state every store that talks to a server needs:

```ts file=loadable.rune.ts
import { $state } from '@re-runes/react';

export class Loadable<T> {
  data: T;
  status = $state<'idle' | 'loading' | 'error'>('idle');
  error = $state<string | null>(null);

  constructor(initial: T) {
    this.data = $state.raw(initial);
  }

  protected async run(load: () => Promise<T>) {
    this.status = 'loading';
    this.error = null;
    try {
      this.data = await load();
      this.status = 'idle';
    } catch (error) {
      this.error = error instanceof Error ? error.message : String(error);
      this.status = 'error';
    }
  }
}

type Order = { id: string; total: number };

export class OrderList extends Loadable<Order[]> {
  filter = $state<'all' | 'open'>('all');

  load() {
    return this.run(async () => (await fetch('/api/orders')).json());
  }
}
```

For data that comes from a server, [`resource`](resource.md) does this job, with a cache and without the late-answer problem: prefer it to a base class of your own. A subclass must not declare a plain field with the name of a parent's rune field: it would hide it. Prefer a small base class like this one over deep hierarchies. When two stores share behaviour without being the same kind of thing, give one an instance of the other instead.

## Snapshots and JSON

- `JSON.stringify(instance)` leaves rune fields out, because they live on the prototype. Use `$state.snapshot(instance)`, which gives a plain object of the public rune fields and own properties.
- To decide what the plain copy holds, give the class a `toJSON()`. `$state.snapshot` and `JSON.stringify` both use it.

```ts file=draft.rune.ts
import { $state } from '@re-runes/react';

export class Draft {
  title = $state('');
  body = $state('');
  #dirty = $state(false);

  edit(title: string, body: string) {
    this.title = title;
    this.body = body;
    this.#dirty = true;
  }

  toJSON() {
    return { title: this.title, body: this.body };
  }
}
```

## What a class cannot have

- A rune in a `static`, computed-name (`[key] = $state(0)`), decorated or `accessor` field.
- A plain field that holds a built-in `Map` or `Set` that you change: use [`ReactiveMap`, `ReactiveSet`](reactivity.md#in-state-and-in-classes) in a `$state` field.
- Class components: runes are for function components and the classes they use.

[Known limits](limits.md#classes-and-factories) lists the rest.

## Building an app's state from classes

The rest of this page builds the state of an online shop: a catalog of products, a cart, the signed-in customer and a checkout. The same structure fits any app with several areas of state that refer to each other.

### The structure

- **One class per area** of the domain: `Catalog`, `Cart`, `Session`, `Checkout`. Each owns its data and the rules for changing it. Components change state only through methods.
- **A root class**, `Shop`, makes one of each and hands each the others it needs. It is the only place that knows how they are wired together.
- **No class imports another store.** A store gets the other stores it uses through its constructor, so it can be tested alone and there is a single instance of each.
- **Server calls in plain functions**, in a file without state. Stores call them, usually through a [`resource`](resource.md) for what they read and a method for what they write; components do not. The functions take an `AbortSignal`, so that a request that is no longer needed can be aborted.
- **Components stay thin**: they read fields and call methods.

```text
src/
  shop/
    api.ts               fetch calls and types, no state
    catalog.rune.ts      Catalog: products and a product's details (resources), search
    cart.rune.ts         Cart: lines, totals, kept in localStorage
    session.rune.ts      Session: the signed-in customer
    orders.rune.ts       Orders: the customer's order history (a resource)
    checkout.rune.ts     Checkout: address, placing the order
    shop.rune.ts         Shop: makes the stores and wires them together
    instance.rune.ts     the app's one Shop (or a context store, in Next.js)
  components/
    ProductList.tsx
    CartSummary.tsx
    CheckoutForm.tsx
    OrderHistory.tsx
```

The samples below are in one folder so that they can import each other.

### Calls to the server

```ts file=api.ts
export type Product = { id: string; name: string; price: number };
export type User = { id: string; name: string };
export type Line = { productId: string; quantity: number };
export type Address = { street: string; city: string };
export type Order = { id: string; total: number; open: boolean };

async function json<T>(response: Response): Promise<T> {
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json() as Promise<T>;
}

export const api = {
  products: (signal?: AbortSignal) => fetch('/api/products', { signal }).then((r) => json<Product[]>(r)),
  product: (id: string, signal?: AbortSignal) => fetch(`/api/products/${id}`, { signal }).then((r) => json<Product>(r)),
  me: (signal?: AbortSignal) => fetch('/api/me', { signal }).then((r) => json<User | null>(r)),
  signIn: () => fetch('/api/session', { method: 'POST' }).then((r) => json<User>(r)),
  signOut: () => fetch('/api/session', { method: 'DELETE' }).then((r) => json<null>(r)),
  orders: (status: 'all' | 'open', signal?: AbortSignal) =>
    fetch(`/api/orders?status=${status}`, { signal }).then((r) => json<Order[]>(r)),
  placeOrder: (order: { lines: readonly Line[]; address: Address }) =>
    fetch('/api/orders', { method: 'POST', body: JSON.stringify(order) }).then((r) => json<{ id: string }>(r)),
};
```

### The catalog

```ts file=catalog.rune.ts
import { $derived, $state } from '@re-runes/react';
import { resource, type Resource } from '@re-runes/react/reactivity';
import { api, type Product } from './api';

export class Catalog {
  // The list comes from the server. It is a resource: it has `current`, `loading` and `error`,
  // fetches when a component first reads it, and stops when the last one goes.
  products: Resource<Product[]>;
  // The product that the customer looks at, and its details. Each product is fetched once:
  // going back to one that was seen shows it at once.
  selected = $state<string | undefined>();
  details: Resource<Product>;
  query = $state('');

  #byId = $derived.by(() => new Map((this.products.current ?? []).map((product) => [product.id, product])));
  visible = $derived.by(() => {
    const query = this.query.trim().toLowerCase();
    const products = this.products.current ?? [];
    return query ? products.filter((p) => p.name.toLowerCase().includes(query)) : products;
  });

  // `products` is what the server already gave, if the page has it: it counts as fresh for a minute.
  constructor(products?: Product[]) {
    this.products = $state.raw(
      resource((context) => api.products(context.signal), { initial: products, staleTime: 60_000, name: 'products' }),
    );
    this.details = $state.raw(
      resource(
        () => this.selected,
        (id, { signal }) => api.product(id, signal),
        { staleTime: 60_000, name: 'product details' },
      ),
    );
  }

  find(id: string) {
    return this.#byId.get(id);
  }

  search(query: string) {
    this.query = query;
  }

  select(id: string | undefined) {
    this.selected = id;
  }
}
```

The search stays in the browser, because the whole list is there already, and the cart needs every product's price, whatever the search shows. When the server has to apply a filter, as it does for the order history below, the filter goes into the source of a resource.

### The cart

The cart refers to the catalog for names and prices, so it gets the catalog in its constructor. Its lines are kept in `localStorage` with [`persisted`](reactivity.md#kept-in-the-browser-persisted).

```ts file=cart.rune.ts
import { $derived, $state } from '@re-runes/react';
import { persisted } from '@re-runes/react/reactivity';
import type { Line } from './api';
import type { Catalog } from './catalog.rune';

export class Cart {
  catalog: Catalog;
  #saved = $state(persisted('cart', { lines: [] as Line[] }));

  count = $derived.by(() => this.lines.reduce((sum, line) => sum + line.quantity, 0));
  total = $derived.by(() =>
    this.lines.reduce((sum, line) => sum + (this.catalog.find(line.productId)?.price ?? 0) * line.quantity, 0),
  );

  constructor(catalog: Catalog) {
    // `$state.raw`, not a plain field: see "Stores that use other stores".
    this.catalog = $state.raw(catalog);
  }

  get lines(): readonly Line[] {
    return this.#saved.current.lines;
  }

  add(productId: string) {
    const line = this.#saved.current.lines.find((l) => l.productId === productId);
    if (line) line.quantity++;
    else this.#saved.current.lines.push({ productId, quantity: 1 });
  }

  setQuantity(productId: string, quantity: number) {
    const lines = this.#saved.current.lines;
    const index = lines.findIndex((l) => l.productId === productId);
    if (index === -1) return;
    if (quantity <= 0) lines.splice(index, 1);
    else lines[index]!.quantity = quantity;
  }

  clear() {
    this.#saved.current.lines = [];
  }
}
```

The lines are private, so that every change goes through `add`, `setQuantity` or `clear`, which keep the rule "no line with a quantity of zero".

### The session

```ts file=session.rune.ts
import { $derived, $state } from '@re-runes/react';
import { api, type User } from './api';

export class Session {
  user: User | null;
  signedIn = $derived.by(() => this.user !== null);

  constructor(user: User | null = null) {
    this.user = $state.raw(user);
  }

  async refresh() {
    this.user = await api.me();
  }

  async signIn() {
    this.user = await api.signIn();
  }

  async signOut() {
    await api.signOut();
    this.user = null;
  }
}
```

The session could hold its user in a resource too, as `resource((context) => api.me(context.signal))`, with `set(null)` to sign out. It is a field here, because who is signed in is something the customer does, and in Next.js the Server Component gives it with the request. The cart is not a resource either, whatever it holds: it is state of the browser, kept with `persisted`, and the server never sends it.

### The order history

The order history is server data that depends on state: the customer, and a filter that the server applies. Both go into the source. A source that gives `undefined` means "do not fetch yet", so nothing is asked before the customer has signed in, and each filter keeps its own list. `keepPrevious` leaves the list of the filter before on screen while the next one loads, and `history.previous` says that it is that one, so the component dims it.

```ts file=orders.rune.ts
import { $state } from '@re-runes/react';
import { resource, type Resource } from '@re-runes/react/reactivity';
import { api, type Order } from './api';
import type { Session } from './session.rune';

export class Orders {
  session: Session;
  filter = $state<'all' | 'open'>('all');
  history: Resource<Order[]>;

  constructor(session: Session) {
    this.session = $state.raw(session);
    this.history = $state.raw(
      resource(
        // The user's id is in the source: another user is another key.
        () => (this.session.user ? { user: this.session.user.id, filter: this.filter } : undefined),
        ({ filter }, { signal }) => api.orders(filter, signal),
        // The list of the filter before stays while the next one loads. `clear()` at the sign-out drops it.
        { staleTime: 30_000, keepPrevious: true, name: 'orders' },
      ),
    );
  }

  show(filter: 'all' | 'open') {
    this.filter = filter;
  }
}
```

### The checkout

The checkout uses the cart, the session and the order history. Placing an order is a write: a plain async method that sends it, and then tells the history to fetch again.

```ts file=checkout.rune.ts
import { $derived, $state } from '@re-runes/react';
import { api, type Address } from './api';
import type { Cart } from './cart.rune';
import type { Orders } from './orders.rune';
import type { Session } from './session.rune';

export class Checkout {
  cart: Cart;
  session: Session;
  orders: Orders;
  address = $state<Address>({ street: '', city: '' });
  placing = $state(false);
  error = $state<string | null>(null);
  orderId = $state<string | null>(null);

  canPlace = $derived.by(
    () =>
      this.cart.count > 0 &&
      this.session.signedIn &&
      this.address.street.trim() !== '' &&
      this.address.city.trim() !== '' &&
      !this.placing,
  );

  constructor(cart: Cart, session: Session, orders: Orders) {
    this.cart = $state.raw(cart);
    this.session = $state.raw(session);
    this.orders = $state.raw(orders);
  }

  setAddress(address: Partial<Address>) {
    Object.assign(this.address, address);
  }

  async place() {
    if (!this.canPlace) return;
    this.placing = true;
    this.error = null;
    try {
      const order = await api.placeOrder({
        lines: $state.snapshot(this.cart.lines),
        address: $state.snapshot(this.address),
      });
      this.orderId = order.id;
      this.cart.clear();
      // The new order is on the server: fetch the lists again.
      await this.orders.history.invalidate();
    } catch (error) {
      this.error = error instanceof Error ? error.message : String(error);
    } finally {
      this.placing = false;
    }
  }
}
```

### The root

```ts file=shop.rune.ts
import { $state } from '@re-runes/react';
import type { Product, User } from './api';
import { Cart } from './cart.rune';
import { Catalog } from './catalog.rune';
import { Checkout } from './checkout.rune';
import { Orders } from './orders.rune';
import { Session } from './session.rune';

// What a server already has. Without it, the browser asks.
export type ShopData = { products?: Product[]; user?: User | null };

export class Shop {
  catalog: Catalog;
  session: Session;
  cart: Cart;
  orders: Orders;
  checkout: Checkout;

  constructor(data: ShopData = {}) {
    this.catalog = $state.raw(new Catalog(data.products));
    this.session = $state.raw(new Session(data.user));
    this.cart = $state.raw(new Cart(this.catalog));
    this.orders = $state.raw(new Orders(this.session));
    this.checkout = $state.raw(new Checkout(this.cart, this.session, this.orders));
  }

  async signOut() {
    await this.session.signOut();
    // The orders are the user's: drop them, so that nobody who signs in next finds them.
    this.orders.history.clear();
  }
}
```

The order of the lines is the order of the dependencies: a store is made after the stores it is given.

### Stores that use other stores

Every reference to another instance, here `Shop.cart` and `Cart.catalog`, is a `$state.raw` field, never a plain one. A component follows the instance it reads and every instance it can reach through rune fields. Through a plain field it would not follow the other instance:

- If `Shop.cart` were a plain field, `shop.cart.count` in a component could keep showing its first value.
- If `Checkout.cart` were a plain field, `checkout.canPlace` would not update when the cart changes, because what the component read is state of another instance.

In development, a component that reads such an object warns once for each of these fields, naming it ("`Checkout.cart` holds a Cart in a plain field"). `$state.raw` costs little here: the instance is not copied or wrapped, and the field is assigned once. A component that reads an instance through such a field sees a view of it that is new after each change of the instance, as for any instance a component reads, so that React Compiler computes again what depends on it; the view is not the instance, so compare instances by an id, not with `===`. While a component follows the holder, the instance in a rune field (and what that holds in turn) that runs while it is followed, such as a [`resource`](resource.md), runs too, and the holder looks at its rune fields again when one of them is assigned an instance or loses one.

Two limits come with it. An instance in a `#private` rune field runs only after a component has read it while rendering, through a getter, a method or a `$derived` field of the class: a component that only reads the holder does not start it before that. An instance inside an array or a plain object is not found this way: a component that reads such a resource itself (`products.current`) follows it, and one that only reads the holder does not start it. In a plain field, private or not, an instance is not followed at all: `#products = $state.raw(resource(…))`, not `#products = resource(…)`.

A store does not import another store from its module either. A derived field that does so is a compile error, and a method or getter that does so has the second problem above. Passing stores to the constructor avoids both, and lets a test make a `Cart` with a `Catalog` of its own.

### Where the root lives

**In a single-page app** (Vite, no server rendering), make one at module level:

```ts file=instance.rune.ts
import { Shop } from './shop.rune';

export const shop = new Shop();

// The catalog and the order history are resources: they fetch when a component reads them.
if (typeof window !== 'undefined') {
  void shop.session.refresh();
}
```

Components import `shop` and read what they need:

```tsx file=ProductList.tsx
import { shop } from './instance.rune';

export function ProductList() {
  const { catalog } = shop;
  const { products } = catalog;
  if (products.loading && !products.current) return <p>Loading…</p>;
  if (products.error && !products.current) return <button onClick={() => products.refetch()}>Try again</button>;

  return (
    <section>
      <input placeholder="Search" value={catalog.query} onChange={(event) => catalog.search(event.target.value)} />
      <ul>
        {catalog.visible.map((product) => (
          <li key={product.id}>
            <button onClick={() => catalog.select(product.id)}>{product.name}</button>, {product.price} €
            <button onClick={() => shop.cart.add(product.id)}>Add to cart</button>
          </li>
        ))}
      </ul>
    </section>
  );
}
```

A product's page reads `catalog.details`. Selecting a product that was seen shows it at once, from the kept answer, and fetches it again only when it is a minute old.

```tsx file=ProductDetails.tsx
import { shop } from './instance.rune';

export function ProductDetails() {
  const { details } = shop.catalog;
  if (details.loading && !details.current) return <p>Loading…</p>;
  if (!details.current) return null;

  return (
    <article>
      <h2>{details.current.name}</h2>
      <p>{details.current.price} €</p>
      <button onClick={() => shop.catalog.select(undefined)}>Back</button>
    </article>
  );
}
```

```tsx file=CartSummary.tsx
import { shop } from './instance.rune';

export function CartSummary() {
  const { cart } = shop;
  if (cart.count === 0) return <p>Your cart is empty.</p>;

  return (
    <section aria-label="Cart">
      <ul>
        {cart.lines.map((line) => (
          <li key={line.productId}>
            {cart.catalog.find(line.productId)?.name ?? 'Unknown product'}
            <input
              type="number"
              value={line.quantity}
              onChange={(event) => cart.setQuantity(line.productId, Number(event.target.value))}
            />
          </li>
        ))}
      </ul>
      <p>
        {cart.count} items, {cart.total} €
      </p>
    </section>
  );
}
```

```tsx file=CheckoutForm.tsx
import { shop } from './instance.rune';

export function CheckoutForm() {
  const { checkout, session } = shop;
  if (checkout.orderId) return <p>Thank you! Your order is {checkout.orderId}.</p>;
  if (!session.signedIn) return <p>Sign in to place your order.</p>;

  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        void checkout.place();
      }}
    >
      <input
        placeholder="Street"
        value={checkout.address.street}
        onChange={(event) => checkout.setAddress({ street: event.target.value })}
      />
      <input
        placeholder="City"
        value={checkout.address.city}
        onChange={(event) => checkout.setAddress({ city: event.target.value })}
      />
      {checkout.error && <p role="alert">{checkout.error}</p>}
      <button disabled={!checkout.canPlace}>{checkout.placing ? 'Placing…' : 'Place order'}</button>
    </form>
  );
}
```

```tsx file=OrderHistory.tsx
import { shop } from './instance.rune';

export function OrderHistory() {
  const { orders } = shop;
  const { history } = orders;
  if (!shop.session.signedIn) return null;

  return (
    <section aria-label="Orders">
      <button onClick={() => orders.show(orders.filter === 'all' ? 'open' : 'all')}>showing {orders.filter}</button>
      {history.loading && !history.current ? <p>Loading…</p> : null}
      <ul aria-busy={history.previous} style={{ opacity: history.previous ? 0.5 : 1 }}>
        {history.current?.map((order) => (
          <li key={order.id}>
            {order.id}: {order.total} €
          </li>
        ))}
      </ul>
    </section>
  );
}
```

Taking `catalog` out of `shop` at the top of a component is fine: it is a read like any other, and the component follows it.

**In Next.js, or any app rendered on a server**, module state is shared by every request (see [Server Components](server-components.md#module-state-is-shared-by-every-request)), so a customer's cart must not live at module level. Make one `Shop` per provider with `createContextStore`, and let a Server Component give it the request's data:

```ts file=shop-context.rune.ts
'use client';

import { createContextStore } from '@re-runes/react';
import { Shop, type ShopData } from './shop.rune';

export const [ShopProvider, useShop] = createContextStore((data: ShopData) => new Shop(data));
```

```tsx file=layout.tsx
import type { ReactNode } from 'react';
import { api } from './api';
import { ShopProvider } from './shop-context.rune';

export default async function Layout({ children }: { children: ReactNode }) {
  const [products, user] = await Promise.all([api.products(), api.me()]);
  return <ShopProvider initial={{ products, user }}>{children}</ShopProvider>;
}
```

```tsx file=CartButton.tsx
'use client';

import { useShop } from './shop-context.rune';

export function CartButton() {
  const shop = useShop();
  return <a href="/cart">Cart ({shop.cart.count})</a>;
}
```

The rest is the same: the classes do not change between the two setups, only where the root is made. Effects in the constructors run while the provider is mounted. A provider in the root layout keeps the shop while the customer moves from page to page.

### Testing a store

Stores are plain classes, so a test makes them, calls methods and reads fields, with no component. The test runner needs the re-runes plugin, as the app does: with Vitest, add it to `vitest.config.ts` the way [Getting started with Vite](getting-started-vite.md) adds it to `vite.config.ts`. The cart uses `localStorage`, so run these tests in a browser-like environment, such as `jsdom`.

```ts file=cart.test.ts
import { expect, test } from 'vitest';
import { Cart } from './cart.rune';
import { Catalog } from './catalog.rune';

test('the total follows quantities and prices', () => {
  localStorage.clear();
  const catalog = new Catalog([{ id: 'apple', name: 'Apple', price: 2 }]);
  const cart = new Cart(catalog);

  cart.add('apple');
  cart.add('apple');
  expect(cart.total).toBe(4);

  cart.setQuantity('apple', 0);
  expect(cart.lines).toEqual([]);
});
```

Server calls go through `api`, so a test can replace them with `vi.spyOn(api, 'placeOrder')`.

### Guidelines

- **Change state through methods.** A component that assigns fields itself spreads the rules of a store across the app, and React Compiler skips it.
- **Keep fields that only one component uses in that component**, as `$state` there. A dropdown being open is not shop state.
- **Read server data through a [`resource`](resource.md)**, in a `$state.raw` field of the class that owns it: it brings `loading`, `error`, a cache and the abort of requests that are no longer needed. Keep a hand-written `async` method for what the customer does, such as placing an order. Use [TanStack Query](tanstack-query.md) for what `resource` leaves out, such as lists with paging, and keep in classes what the customer is doing: the cart, the checkout, filters, drafts.
- **Use `$state.raw` for big lists from the server** and for references to other stores; use `$state` for what you change in place.
- **Name methods after what happens** (`add`, `place`, `signOut`), not after fields (`setLines`).
- **One file per store**, named after its class. A store that grows past a few hundred lines is usually two stores.
- **Look at the state while developing** with [`$inspect`](inspect.md) and the [Redux DevTools](inspect.md#redux-devtools).

### The full example

This shop is built as a running app, with a fake server and browser tests: [`examples/shop-resource`](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource), whose files are the ones above. The same shop is also built with TanStack Query, [`examples/shop-tanstack`](https://github.com/pavlovt/re-runes/tree/main/examples/shop-tanstack), and the page [The online shop, twice](shop-comparison.md) compares them. The classes run unchanged in [Vue](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource-vue) and [Angular](https://github.com/pavlovt/re-runes/tree/main/examples/shop-resource-angular) too, with the views written for each.

## Classes, factories or objects?

All three hold the same state and update components the same way. Choose by what reads best:

| | Best for |
|---|---|
| `$state({ … })` object | a few values with no rules, shared as they are |
| a factory function | one-off state with private variables, when you prefer closures to `this` |
| a class | state with rules and methods, many instances of the same kind, stores that refer to each other, inheritance |

A class has two small costs: methods lose `this` when passed on their own, and a reference to another instance has to be a `$state.raw` field. In return it gives private fields, `instanceof`, a type without a separate interface and one obvious place for each rule.

## Differences from Svelte

- An instance held in a plain field of another instance is not followed by components. In Svelte it works because the template reads the fields themselves. Use `$state.raw` for such fields.
- A derived field cannot read state of the module.
- Svelte's reactive `Map`, `Set`, `Date` and `URL` are [`ReactiveMap` and so on](reactivity.md) here.
