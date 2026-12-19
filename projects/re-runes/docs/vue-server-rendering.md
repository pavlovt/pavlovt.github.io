# Server rendering with Vue

A Vue app rendered on the server and hydrated in the browser works with re-runes. Hydration needs one line, and Nuxt needs a plugin.

## Hydration

Values that come from the browser (`MediaQuery`, the window values, `persisted`) have no value on the server, so they give a fallback there. If the browser took the real value at once, the HTML would not match and Vue would warn. Add the `hydration` plugin to the app, so that these values first give what the server gave, and take the real value after the mount:

```ts file=src/main.ts
import { createSSRApp } from 'vue';
import { hydration } from '@re-runes/vue';
import App from './App.vue';

createSSRApp(App).use(hydration).mount('#app');
```

It is for an app made with `createSSRApp`. A client-side app (`createApp`) does not need it.

A component that hydrates after the mount returns, such as one with an async `setup` under `<Suspense>`, gets the same: what the server gave while it hydrates, then the real value once it has rendered. A read in `setup` after an `await` happens outside the component and is not covered: read the value in the render function, in a `computed` or in the template.

## A store per request

On a server, a module is shared by every request. State in a `.rune.ts` file is shared with it, so if it holds something that depends on the user, one request can see another's.

For state that belongs to one request, make it when the app is set up, with `createContextStore`:

```ts file=src/cart-store.ts
import { $state, createContextStore } from '@re-runes/vue';

class Cart {
  items = $state<string[]>([]);
}

export const [provideCart, useCart] = createContextStore((initial: string[]) => {
  const cart = new Cart();
  cart.items = initial;
  return cart;
});
```

`provideCart(initial)` goes in the `setup` of a component above the ones that use it, usually the root, and `useCart()` in the ones below. Each app instance, so each request, has its own.

## The request guard

Module state is shared by every request, so a write to it while a request renders would show one user what another did. `@re-runes/vue` refuses such a write, as `@re-runes/react` and `@re-runes/angular` do. Nothing to add: the Vite plugin compiles state with a check on every write when Vite builds for the server (`ssr`, which Nuxt and `vite build --ssr` set), and a request is rendering while a component's `setup` or render runs. A build for the browser is not changed, and costs nothing.

A write to state that a module made, from a component that renders, throws "module-level state was changed while rendering on the server": a field, a nested object, an array method, a `Map` or `Set`, a `delete`, and a `ref` that was assigned. In Nuxt such a page answers with a 500. State that the request made itself (in `setup`) can be written. Writes outside a component (at start-up, in a route handler) are not refused.

Keep state that depends on a user in `createContextStore` anyway: the guard finds a mistake, and the store avoids it.

## Nuxt

The plugin is a Vite plugin, so it goes in the Vite options of Nuxt, and the hydration plugin in a client plugin:

```ts file=nuxt.config.ts
import reRunes from '@re-runes/vue/vite';

export default defineNuxtConfig({
  vite: { plugins: [reRunes()] },
});
```

```ts file=app/plugins/runes.client.ts
import { hydration } from '@re-runes/vue';

export default defineNuxtPlugin((nuxtApp) => {
  nuxtApp.vueApp.use(hydration);
});
```

Checked with Nuxt 4: `<script setup>` runes and a `*.rune.ts` file render on the server, `nuxt build` and `nuxt dev` both refuse a write to module state from a page.

## Effects

`$effect` does not run on the server, as `watchEffect` does not run there either. Do what must happen on the server in `setup` or before the render.

## Next

- [Vue limits](vue-limits.md)
