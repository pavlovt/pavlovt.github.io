# re-runes

[re-runes](https://pavlovt.github.io/projects/re-runes/) brings Svelte's runes to React, Vue and Angular. torioki works as the fetcher of its `resource`:

```ts no-check
export const todos = resource(
  () => filter.status,
  (status, { signal }) => api<Todo[]>('/todos', { query: { status }, signal }),
)
```

`resource` gives `current`, `loading` and `error`, and torioki gives the parsing, the cache and the shared requests under it. [Its guide](https://pavlovt.github.io/projects/re-runes/docs/resource/) has the details.

A write drops the answers that torioki keeps, but `resource` does not hear of it. Call its `refetch()` after a write.

In React, [`useQuery()`](react.md) of `torioki/react` does hear of it. `query()` for rune files in React, Vue and Angular is planned.
