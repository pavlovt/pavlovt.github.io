# Angular

`query()`, `action()` and `stream()` from `getby.js/angular` make calls reactive, on signals. It needs Angular 22 or later.

```ts
import { signal } from '@angular/core'
import { query } from 'getby.js/angular'

class ListPage {
  readonly status = signal('all')
  readonly todos = query<Todo[]>(api, () => ({ url: '/todos', query: { status: this.status() } }), {
    staleTime: 5000,
    keepPrevious: true,
  })
}
```

```ts no-check
@Component({
  selector: 'app-todo',
  template: `
    @if (todo.error) {
      <p>Failed to load</p>
    } @else if (todo.current) {
      <h1>{{ todo.current.title }}</h1>
    } @else {
      <p>Loading</p>
    }
  `,
})
export class TodoPage {
  readonly id = input.required<number>()
  readonly todo = query<Todo>(api, () => `/todos/${this.id()}`)
}
```

`provideGetby` gives the app its client. It is needed [on a server](#on-a-server); an app that runs in the browser only works without it.

```ts no-check
bootstrapApplication(App, { providers: [provideGetby({ client: api })] })
```

## The source

The second argument is a function that gives what to fetch. It runs again when the signals it reads change, and the query then loads the new URL. So write `status()`, not `status`.

It gives a URL, an object with `url` and the options of a call, or `null`, `undefined` or `false` for "do not fetch yet". It has to give the same value while the state is the same, as [for Svelte](svelte.md#the-source).

A part of the address of a page is the visitor's. Put it in a path with [`params`](calls.md#path-parameters), or check it first: `..` in it would call another route, with their cookies.

## What a query has

The same as in [Svelte](svelte.md#what-a-query-has): `current`, `loading`, `error`, `stale`, `storedAt`, `refetch()`, `invalidate()`, `set(value)`, `change(value, write)`, `load()`, `stop()` and `clear()`. The options are the same too: `initial`, `keepPrevious`, `refetchOnFocus`, `refetchInterval`, `select`, `max` and the [cache options](cache.md#the-options). There is one more, `injector`.

**Read the properties where you use them**, such as `todos.current` in the template or in a `computed`. `const { current } = todos` copies the value of that moment, and it does not change. A query is not a signal: you read `todos.current`, not `todos()`.

The data is what was parsed: to change it, use `set` or `change`. A field that is changed by hand is not noticed, and it would change what the cache holds.

## Where to make it

Make a query in an injection context: a field initializer or a constructor of a component, a directive or a service. Elsewhere, give the `injector`:

```ts
import { inject, Injector } from '@angular/core'
import { query } from 'getby.js/angular'

class Page {
  private readonly injector = inject(Injector)

  open(id: number) {
    return query<Todo>(api, () => `/todos/${id}`, { injector: this.injector })
  }
}
```

A query that a module makes has neither, and the call throws. So no query is shared by the visitors of a server.

## When it fetches

- **When something reads it**: a template, a `computed`, an `effect` or any other code. A query that nobody has read makes no request.
- **While what made it lives.** A signal does not say who reads it, so it is the maker that counts and not the readers. When the component or service that made the query is destroyed, the query stops and its request is aborted. A query that was read stays followed until then, also while no template shows it.
- **When the source gives something else**, or **when its answer is dropped** by a write.

So a query that several components share is made in a service, such as one with `providedIn: 'root'`, or in a component above all of them. After its maker is destroyed, a query gives what it knew and fetches nothing, also to who still reads it.

## The state of a write

```ts
import { signal } from '@angular/core'
import { action } from 'getby.js/angular'

class NewTodo {
  readonly title = signal('')
  readonly add = action(api, async (text: string) => {
    await api.post('/todos', { title: text })
    this.title.set('')
  })
}
```

`add.run(title())` does not reject: a failure is in `add.error`, and `add.pending` is true while a run has not ended. `run(input, { throw: true })` rejects with what this very run threw: use it where the caller must know how its own run ended, since `add.error` is of the run that was started last. The second argument of `write` is the client. An action is made where a query is, and takes `{ injector }` as its third argument. `reset()` puts the `error` away, as for a message that is closed: a run that has not ended goes on, and its failure is not shown.

## An answer that comes in parts

`stream(api, open, options)` is an action whose answer grows, such as the text of a model. `open` gets the input of `run` and a signal, and gives the parts: what [`readEvents` or `readLines`](streams.md) make of a call. `reduce` says what `current` becomes with each part:

```ts
import { signal } from '@angular/core'
import { readEvents } from 'getby.js'
import { stream } from 'getby.js/angular'

class Chat {
  readonly message = signal('')
  readonly answer = stream(
    api,
    async (message: string, signal) =>
      readEvents(await api.post<ReadableStream<Uint8Array>>('/api/chat', { message }, { signal })),
    {
      initial: '',
      reduce: (text, event) => {
        // A failure in the middle comes as an event named `error`: the status was sent before it.
        if (event.event === 'error') throw new Error(JSON.parse(event.data).title)
        return text + JSON.parse(event.data).text
      },
    },
  )
}
```

```html
<form (ngSubmit)="answer.run(message())">
  <input [ngModel]="message()" (ngModelChange)="message.set($event)" name="message" />
  @if (answer.pending) {
    <button type="button" (click)="answer.stop()">Stop</button>
  } @else {
    <button>Ask</button>
  }
</form>
<p>{{ answer.current }}</p>
@if (answer.error) {
  <p role="alert">The answer was cut</p>
}
```

`answer.current` is what has come so far, `answer.pending` is true until the stream ends, and a failure is in `answer.error`, with what had come still in `current`. `run(input)` never rejects. It gives `{ end, value }`: `end` is `'done'` for a whole answer, `'stopped'` when the run was left before its end, and `'failed'`, with `error`, when it broke. `stop()` ends the request, and `reset()` also makes `current` `initial` again. A new `run` ends the one before, and none of its parts is shown.

- **The messages of a conversation are your own state**, and only a whole answer is one of them: `const result = await answer.run(message)`, then `if (result.end === 'done')` add `result.value` to the list. A run that was stopped, replaced by a newer one or cut gives what had come, and says so.
- **A route says a failure in the middle with an event**, because its status went out with the headers: Hino's `@Sse()` sends one named `error`, with the problem as JSON, and ends the stream as any other. So `reduce` throws for it, as above: the run has failed, `error` has what was thrown, and `current` keeps what came. Without that the event is taken for a part.

A stream is made where a query is, and takes `injector` among its options. Its request is aborted when what made it is destroyed. Give the signal to the call: aborting it is what closes the connection. [Calling a model](ai.md#a-stream-in-a-component) says what it does in each case.

## Signing out

Data on the screen follows the source. Give `null` when there is no user, and drop what is kept:

```ts
await api.invalidate()
```

## On a server

A client that a module exports serves every visitor of a server, so an app that renders a page needs one of its own. `provideGetby` makes it for each request:

```ts
import { provideGetby } from 'getby.js/angular'

// In the config of the app: the browser and the server have it.
const providers = [provideGetby({ client: api })]
```

With `@angular/ssr` this is all there is to do: the client of a request takes its origin and the visitor's cookie from Angular's `REQUEST`.

- **A query is waited for**, with `PendingTasks`, and its answer is in the HTML. Also one whose source reads the answer of another, or an input.
- **The answers go to the browser** in `TransferState`. The query of the browser shows them at its first read and asks for nothing.
- **The HTML has only what is handed over.** A query that failed, or whose answer is [not handed over](server-rendering.md#what-is-not-in-the-html) (not cached, or of a call with headers other than `accept`, a `scope` or a `key` of its own), renders as the browser has it before it has asked: `initial`, no `error`, and `loading` true. A failure with a status that stays, such as a `404`, is [handed over as that status](server-rendering.md#a-failure-is-handed-over-as-its-status): the query has `error` in the HTML and at the first read in the browser, which does not ask again.
- **`status: true` gives the page the status of a query that was refused:** `provideGetby({ client: api, status: true })`. A status that is handed over, such as `404`, is that of the page, a `401` leaves it alone, and any other failure makes it `503`. It writes to Angular's `RESPONSE_INIT`, which `@angular/ssr` provides. Without it the page answers `200`.
- **A session that is renewed while the page is rendered reaches the visitor.** An API may set a cookie with any answer, and here the server is the one that gets it. The providers put its `Set-Cookie` into `RESPONSE_INIT`, for a call that ends before the app is stable. It is one of a call to the site's own origin that carried the visitor's own cookie and no other credential: not of a call as another account, not of one with an `authorization` or an API key beside the cookie, as the session may be of the account that key names, and not of another site. A header that is not in [the list](server.md#the-rule) is not seen: a service that signs in by another name needs `credentials: 'omit'`. The answer of that page is then `private, no-store`, so that no cache gives the cookie to somebody else. It is on by default, because without it a visitor is signed out later and nothing says why. `cookies: false` of `provideGetby` turns it off. The calls that the page still makes go with the cookie it came with.
- **Where it runs is what Angular says**, its `PLATFORM_ID`, not whether there is a `window`: a server that defines one, as with domino, is still a server.
- **The cookie goes to the site's own origin and nowhere else**, and never over a `cookie` that a call has set.
- **For another account, such as a service with a token,** make a client from this one: `injectClient().create({ headers: { authorization }, credentials: 'omit' })`. Its answers are kept apart from the visitor's and are not handed over with them. Without `credentials: 'omit'` the visitor's cookie goes along too. See [A call as somebody else](cache.md#a-call-as-somebody-else).

`server` holds what the client of a request gets besides. Give it in the config that only the server has, for the same client, and it counts in place of the first:

```ts no-check
// app.config.server.ts
export const config = mergeApplicationConfig(appConfig, {
  providers: [
    provideServerRendering(withRoutes(serverRoutes)),
    // The API is in this process, so no request leaves it.
    provideGetby({ client: api, server: { fetch: (request) => backend.fetch(request) } }),
  ],
})
```

- `server.fetch` answers the calls to the site's own origin. There it takes the place of the client's own `fetch`; calls to other origins keep the client's.
- `server.origin` is where the server reaches itself, such as `http://localhost:4000`. Without it the origin is that of the request. **The host of a request is the visitor's word**: `AngularNodeAppEngine` checks it against its `allowedHosts`, and so does `renderApplication` when it is given `allowedHosts`. In a server of your own that does neither, give `server.origin`, or a visitor chooses which host your server calls.
- The other options of a client, such as `headers`, go to every call of the request.

A server that renders with `renderApplication` of `@angular/platform-server` provides `REQUEST` itself. A page that is built ahead has no request: give `server.origin` or `server.fetch`, or a path cannot be fetched there.

`injectClient()` gives the client of the providers, for a call of your own, and `query()`, `action()` and `stream()` use it by themselves when they are given `api`. See [Server rendering](server-rendering.md) for what is handed over and what is not.

Without `provideGetby`, a client that every visitor shares renders nothing but `initial`, with `loading` true, so no visitor's data can reach another through the HTML.

It was tried with Angular's zoneless change detection, which is the default. With `zone.js` it was not.
