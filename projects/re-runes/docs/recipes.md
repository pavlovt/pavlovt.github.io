# Recipes

Small things that other libraries ship as a feature and that take a few lines here. Each sample is run by the test suite.

## Undo and redo

`$state.snapshot` copies the state as plain data. An effect that reads the snapshot runs after every change, so it can keep the version from before the change. An undo then writes an old version back.

```ts file=history.rune.ts
import { $effect, $state, batch, untrack } from '@re-runes/react';

export const draft = $state({ title: '', body: '' });

/** What the buttons read. */
export const history = $state({ canUndo: false, canRedo: false });

type Draft = typeof draft;
const undoStack: Draft[] = [];
const redoStack: Draft[] = [];
let current: Draft = $state.snapshot(draft);

function refresh() {
  history.canUndo = undoStack.length > 0;
  history.canRedo = redoStack.length > 0;
}

// Runs after each change of the draft and records what it was before.
$effect.root(() => {
  $effect(() => {
    const next: Draft = $state.snapshot(draft);
    untrack(() => {
      if (JSON.stringify(next) === JSON.stringify(current)) return;
      undoStack.push(current);
      redoStack.length = 0;
      current = next;
      refresh();
    });
  });
});

function restore(version: Draft) {
  // Set first, so that the effect finds nothing new to record.
  current = version;
  batch(() => Object.assign(draft, version));
  refresh();
}

export function undo() {
  const previous = undoStack.pop();
  if (!previous) return;
  redoStack.push(current);
  restore(previous);
}

export function redo() {
  const next = redoStack.pop();
  if (!next) return;
  undoStack.push(current);
  restore(next);
}
```

```tsx file=editor.tsx
import { draft, history, redo, undo } from './history.rune';

export function Editor() {
  return (
    <div>
      <input aria-label="title" value={draft.title} onChange={(event) => (draft.title = event.target.value)} />
      <textarea aria-label="body" value={draft.body} onChange={(event) => (draft.body = event.target.value)} />
      <button disabled={!history.canUndo} onClick={undo}>
        Undo
      </button>
      <button disabled={!history.canRedo} onClick={redo}>
        Redo
      </button>
    </div>
  );
}
```

How it works:

- **Recording.** Under `$effect.root` an effect runs right after each write, so every change to `draft` is a step. A version equal to the current one, such as the first run, is skipped.
- **Restoring.** `restore` sets `current` first and writes the old version in one `batch`. The effect then runs once, finds a state equal to `current` and records nothing, so an undo is not itself a step.
- **A new change after an undo** empties the redo stack, as in an editor.
- **The buttons** read `history`, which is state, so they update when the stacks change. The stacks themselves are plain arrays, because nothing renders them.
- **Many writes, one step.** A function that changes several fields wraps the writes in `batch`, and they are one step. Typing in a field makes a step for each key; the recipe does not group them.

For state that is a class instance, `$state.snapshot(instance)` gives its rune fields, and `Object.assign(instance, version)` writes them back through the setters.

## Run something when a value changes

MobX's `reaction(expression, effect)` runs `effect` when `expression` gives a new value, not the first time, and without making `effect` follow what it reads. It is an `$effect` that remembers the last value and `untrack` around the work:

```ts file=reaction.rune.ts
import { $effect, $state, untrack } from '@re-runes/react';

/** Runs `run` when the value of `expression` changes, not when it is first read. Returns a function that stops it. */
export function reaction<T>(expression: () => T, run: (value: T, previous: T) => void): () => void {
  return $effect.root(() => {
    let previous = undefined as T;
    let first = true;
    $effect(() => {
      const value = expression();
      if (first) {
        first = false;
        previous = value;
        return;
      }
      if (Object.is(value, previous)) return;
      const before = previous;
      previous = value;
      untrack(() => run(value, before));
    });
  });
}

export const filters = $state({ query: '', page: 1, size: 20 });

// A new search starts on the first page. A change of `size` does not.
export const stop = reaction(
  () => filters.query,
  () => {
    filters.page = 1;
  },
);
```

- The effect follows only what `expression` reads. `run` is inside `untrack`, so a write it makes, such as `filters.page = 1`, does not start it again.
- `Object.is` skips a run that was started by a change that left the value as it was, for example a getter that gives the same result.
- It is made under `$effect.root`, so it lives until you call the function it returns. For one that belongs to a component, use a plain `$effect` there (see [Effects](effect.md)).
- An expression that makes an object or an array gives a new one each time, so `run` runs each time. Return the one field you care about.
- Effects run after each write, so a reaction to a change made by a function with several writes runs for each one. Wrap them in `batch`.
