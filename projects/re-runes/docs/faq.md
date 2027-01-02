# FAQ

### Which versions are supported?

React 19 only, for `@re-runes/react`. Vue 3.5.12 and later for `@re-runes/vue`, and Angular 22 and later for `@re-runes/angular`. See [React, Vue and Angular](frameworks.md). The rest of this page is about React.

### Do I need a Babel config?

No. `withReRunes` for Next.js, or the bundler plugin for others, is the whole setup.

### Does it work with TypeScript?

Yes. Runes are typed as identity functions, so `let count = $state(0)` is a `number`. No editor plugin is needed.

### My component does not update

In development, look in the console first: re-runes warns when a component reads shared state that it does not follow (see [Known limits](limits.md)). Otherwise, the usual causes, most likely first:

1. It reaches state through a `.tsx` file, a package, `import()` or `require()`. Import from the `.rune` file, or add `import '@re-runes/react';` to the component.
2. The state is inside a `Map`, a `Set`, a `Date`, a `$state.raw` value or an instance of a class without runes. Assign a new value instead of changing it.
3. It calls a function that reads shared state inside `useMemo` or another hook's callback, whose deps leave it out.
4. The shared state is declared in a file whose name does not end in `.rune.ts` (a compile error tells you, if it uses runes).
5. A class keeps another instance, such as another store, in a plain field. Declare the field with `$state.raw` (see [Classes](classes.md#stores-that-use-other-stores)).

### "this value is a read-only snapshot"

A value read during render was changed later. Write through the state variable: `todos[index]!.done = true`, not `todo.done = true`. See [State is read-only while rendering](state.md#state-is-read-only-while-rendering).

### "… ran without being compiled"

The bundler plugin did not process the file. Check the setup, and note that files in `node_modules` and `.mdx` files are not processed. A test runner needs the plugin too: with Vitest, add `reRunes()` to the Vite plugins.

### "… was called while a component was rendering"

A factory or a class that creates state was called in a component body. Wrap it: `useFactory(() => createThing())`.

### Can I use it together with `useState`, context or another state library?

Yes. Runes become ordinary hooks. A `$derived` or `$effect` that uses a value from `useState` follows it.

### Can class components use runes?

No. Write a function component.

### How big is it?

The runtime is about 4 kB gzipped for a component with state and about 7 kB if you use all of re-runes, without React; the reactive Map, Set, Date and URL add about 1.5 kB. The compiler is only used while building and adds nothing to what the browser downloads.

### Is state kept during Fast Refresh?

Yes for components, except that adding or removing a hook starts the component over, as in plain React.

An edit of a rune file that holds state (`export const ui = $state(...)`), or of a file that it imports, reloads the page in Vite. The file runs again with its initial state, so an update would leave the page without what it had loaded. A rune file with only functions, classes and `$derived` is updated as usual, and so is one that uses `import.meta.hot` itself, to carry its state over. State that a plain file makes with a function of a rune file (`export const list = createList()` in `store.ts`) is not seen: give that file the name `*.rune.ts`. Next.js has no such reload: reload the page yourself after such an edit.
