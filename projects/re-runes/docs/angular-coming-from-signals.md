# Coming from signals

re-runes for Angular writes `signal`, `computed`, `linkedSignal` and `afterRenderEffect` for you. What it makes is Angular's own, so templates, `computed`, `input()`, `OnPush` and zoneless change detection follow it like any other signal. You can use both in one class.

## What each rune becomes

| You write | Angular gets |
|---|---|
| `count = $state(0)` | a private `signal` with a getter and a setter, so `{{ count }}` is tracked |
| `$state({…})`, `$state([…])` | a deep proxy of `@re-runes/core`, followed through one signal for each object |
| `$state.raw(v)` | a signal that does not look inside |
| `$derived(e)`, `$derived.by(fn)` | `computed`. One that is assigned is a `linkedSignal` |
| `$effect(fn)` | `afterRenderEffect`, with the cleanup `fn` returns. Not on the server |
| `$effect.pre(fn)` | `effect` |
| `$effect.root(fn)` | effects that no component owns, without an injector. It returns what stops them |
| `$state.snapshot(x)` | a plain copy |
| `$inspect(a, b)` | logs in development, and `.with(fn)` calls `fn` |

## What you stop writing

| Angular | re-runes |
|---|---|
| `count = signal(0)`, `count()`, `count.set(1)`, `count.update(n => n + 1)` | `count = $state(0)`, `count`, `count = 1`, `count++` |
| `double = computed(() => this.count() * 2)` | `double = $derived(this.count * 2)` |
| `effect(() => { … })` | `$effect(() => { … })`, which runs after rendering |
| a signal holding an object, replaced with `update` on every change | `items = $state({ list: [] })`, then `items.list.push(x)` |
| a service that holds signals for state that components share | a `.rune.ts` file, or a service with rune fields |

## What differs from plain signals

- **Deep.** A signal is flat: changing a field inside it shows nothing, so you replace the value. `$state({...})` and `$state([...])` are deep, so `push` and assigning to a nested field work. The cost is that a change re-runs every binding that read that object or one that holds it, not only those that read the part that changed. In an `OnPush` or zoneless app this only re-runs template functions.
- **Fields, not variables.** A component has no `let` in a script, so state is a class field, and a `*.rune.ts` file holds state outside a class.
- **`$effect` is `afterRenderEffect`.** It runs in the browser after Angular has rendered, and not on the server. Write it in the constructor or a field initializer. A write to state it reads runs it again until the value settles, and if it never does, Angular reports an infinite change detection loop. Use `untrack` from `@re-runes/angular`, for a read that must not be followed. `$effect.pre` is a plain `effect`, which runs before.
- **Signals you still use.** `input()`, `output()`, `viewChild()`, `toSignal` and the router's signals stay as they are. A `$derived` can read them.
- **A rune is not a `Signal`.** An API that takes a `Signal`, such as `toObservable`, needs `computed(() => this.count)`: the getter is read inside `computed`, so it is followed.
- **Host bindings are strings.** In `host: { '[class.open]': 'open()' }` write `open`, not `open()`. The compiler does not rewrite these strings, and an animation binding (`'[@.disabled]'`) is not type-checked, so a stale call is a runtime error.

## Next

- [Getting started with Angular](angular-getting-started.md)
- [`$derived` and `$effect`](angular-derived-and-effect.md)
- [Angular limits](angular-limits.md)
