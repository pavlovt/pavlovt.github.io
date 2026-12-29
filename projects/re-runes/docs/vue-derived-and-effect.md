# `$derived` and `$effect` in Vue

`$derived` is Vue's `computed`, and `$effect` is a `watchEffect`. This page says where they differ from writing those by hand. The table of what every rune becomes is in [Coming from `ref` and `reactive`](vue-coming-from-ref-reactive.md).

## `$derived`

```vue file=Cart.vue
<script setup lang="ts">
import { $derived, $state } from '@re-runes/vue';

let items = $state([{ name: 'tea', price: 3 }]);
const total = $derived(items.reduce((sum, item) => sum + item.price, 0));
const label = $derived.by(() => (items.length ? `${items.length} items, ${total}` : 'empty'));
</script>

<template>
  <button @click="items.push({ name: 'cake', price: 5 })">Add</button>
  <p>{{ label }}</p>
</template>
```

- **It is lazy and cached**, as a `computed` is: it runs when it is read after what it reads has changed.
- **`$derived(expression)` is an expression**, so it cannot refer to a `const` that is declared later in the file. Move the declaration up, or write `$derived.by(() => …)`, which reads its variables when it runs.
- **It can be assigned.** `total = 0` keeps `0` until something that the derived reads changes, and then the computed value wins again (an optimistic update). `current`, `loading` and `error` of a `resource` change together, so derive from a `$derived` of the data, not from `current` itself, or a refetch drops what was assigned. The sample above would need `let total`.
- **A derived in a class** is a field of the class with a getter, as `label` in the class of [Getting started](vue-getting-started.md).
- **To hand one to an API that wants a `ref`**, pass a getter: `useFetch(() => url)`, `watch(() => total, ...)`.
- **To return one from a composable**, return a getter: `return { get slug() { return slug; } }`. `return slug` gives the value it has then, and never changes (**silent**).

## `$effect`

```ts file=title.rune.ts
import { $effect, $state, getAbortSignal } from '@re-runes/vue';

export const page = $state({ title: 'Home' });

$effect.root(() => {
  // Runs after the DOM has changed, and again when `page.title` does.
  $effect(() => {
    document.title = page.title;
  });

  $effect(() => {
    const signal = getAbortSignal();
    fetch(`/api/pages?title=${encodeURIComponent(page.title)}`, { signal }).catch(() => {});
    return () => console.log('the next run, or a stop');
  });
});
```

- **`$effect(fn)`** is `watchEffect(fn, { flush: 'post' })`: it runs after Vue has updated the DOM, once per flush however many writes there were, and it follows what it reads. A function it returns is its cleanup. `getAbortSignal()` gives a signal that aborts before the cleanup, when the effect runs again or stops; call it before the first `await`.
- **`$effect.pre(fn)`** is the same with `flush: 'pre'`, before the DOM changes.
- **In a component** an effect belongs to the component and stops with it. **At module level** use `$effect.root`, which returns the function that stops its effects. An `$effect` made where no component or scope owns it (at module level outside `$effect.root`, in an event handler, or after an `await`) never stops, and development warns about it, as Svelte throws `effect_orphan`.
- **On the server** a component's effects do not run, as in Vue.
- **It is not `watch`.** `watch(() => x, (value, previous) => …)` runs only on a change and gives the previous value, and it is still the right call when you need that. `$effect` runs once at the start, and has no previous value. [A recipe](vue-recipes.md) makes a `reaction` of it.
- **`untrack(fn)`** reads inside `fn` without being followed. Wrap the work of an effect that writes state it also reads.
- **`$effect.tracking()`** says whether a read is followed: `true` while an effect, a `$derived`, a `watch` source or a render reads it, and `false` elsewhere and inside `untrack`.

## `$inspect.trace`

As the first statement of the function given to `$effect` or `$effect.pre`, `$inspect.trace()` logs why the effect runs: "first run", then, in a collapsed group, what changed since the last run, as the name of the field (or `$state` for a variable) and its new value.

```ts file=trace.rune.ts
import { $effect, $inspect, $state } from '@re-runes/vue';

export const search = $state({ query: '', page: 1 });

$effect.root(() => {
  $effect(() => {
    $inspect.trace('search');
    document.title = `${search.query} (page ${search.page})`;
  });
});
```

It takes an optional label; without one, it is labelled with its file and line. It uses what Vue tells a watcher about what triggered it, which only the development build of Vue does, so in production, and on the server, it does nothing. In a `$derived.by` it is a compile error: a `computed` has no such report.

## Next

- [Forms and inputs (Vue)](vue-forms.md)
- [Recipes (Vue)](vue-recipes.md)
- [Vue limits](vue-limits.md)
