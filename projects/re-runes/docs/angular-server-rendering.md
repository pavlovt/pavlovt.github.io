# Server rendering with Angular

Angular's server rendering and hydration work with re-runes: the HTML has the state, a component's `$effect` does not run on the server, and the page hydrates without a warning. Add two providers. They are separate on purpose: one for the browser and one for the server.

## Hydration, in the browser

Values that come from the browser (`MediaQuery`, the window values, `persisted`) have no value on the server, so they give a fallback there. Add `provideRunes()` to the app config, so that while the app hydrates these values first give what the server gave, and take the real value once the app is stable:

```ts file=src/app/app.config.ts
import { ApplicationConfig } from '@angular/core';
import { provideClientHydration } from '@angular/platform-browser';
import { provideRunes } from '@re-runes/angular';

export const appConfig: ApplicationConfig = {
  providers: [provideClientHydration(), provideRunes()],
};
```

## The request guard, on the server

On a server a module is shared by every request. State in a `.rune.ts` file is shared with it, so a write to it while a request renders could show up in the next one. `provideRunesServer()` in the server config makes such a write fail the request. `ng add @re-runes/angular` adds it to an app that has a server (it finds the file with `provideServerRendering` from the `server` entry of the build), and prints the two lines to add when it does not recognise the config. In development, a server that renders without it warns once in the terminal. This is what it adds:

```ts file=src/app/app.config.server.ts
import { ApplicationConfig, mergeApplicationConfig } from '@angular/core';
import { provideServerRendering, withRoutes } from '@angular/ssr';
import { provideRunesServer } from '@re-runes/angular/server';
import { appConfig } from './app.config';
import { serverRoutes } from './app.routes.server';

const serverConfig: ApplicationConfig = {
  providers: [provideServerRendering(withRoutes(serverRoutes)), provideRunesServer()],
};

export const config = mergeApplicationConfig(appConfig, serverConfig);
```

It marks each request with `AsyncLocalStorage`, and the runtime refuses a write to a module `$state` object, or to a module-level handle, inside it. The request ends with an error status (404 or another of 400 and over, as Angular answers a render error) and the message in the server's log, and nothing is leaked to the page. The mark ends with the request: once Angular destroys the platform of the request, a write in a route handler or a later task is allowed again. With `renderApplication` that is when its promise settles; with `AngularNodeAppEngine` the destroy is a `void destroy()` on a `setTimeout(0)` after the `Response` is returned, so the mark ends then.

### Lazy routes, and top-level `await`

A lazy route (`loadComponent`, `loadChildren`) is first loaded while the first request renders. The state that its `.rune.ts` files make is still module state, shared by every request: the compiler marks the body of each file that has a rune or imports `@re-runes/angular/reactivity` as module code, whichever request loads it first. What the guard covers is the synchronous parts of the body, and what the body itself creates after its own top-level `await`s, also after one that rejects and is caught. The body may write to its own state and to the state of start-up (it runs once per process); a render may not.

A top-level `await` in such a file is supported. The time spent waiting is not counted as module code, and the rest of the body is again after the `await`. State that is made after an `await` *inside* an async function that the body calls is not covered, since the waiting time of that function is not module time:

```ts file=src/app/loaded.rune.ts
import { $state } from '@re-runes/angular';

async function load() {
  await fetch('/config.json');
  const s = $state({ n: 1 }); // made outside the guard: it counts as the state of the request
  return s;
}
export const store = await load(); // shared by every request, and a write in a render is not refused
```

Make the state in the body (`export const store = $state({...})`, after the `await`), and not in the helper. A computed key that waits (`class A { [await k]() {} }`, `{ [await k]() {} }`) and `await using` in a file of this kind are compile errors: compute the key first, and use `using` or a function.

If the body throws, the load of the module fails, and what runs after it in the same job (and in the microtasks that were queued before it) still counts as module code, until the end of that job: a write to start-up state is allowed there.

## A store per request

For state that depends on the user, put it in a service. A service with `providedIn: 'root'` is made for each server request, so its rune fields are a store of that request:

```ts file=src/app/session.ts
import { Injectable } from '@angular/core';
import { $state } from '@re-runes/angular';

@Injectable({ providedIn: 'root' })
export class Session {
  user = $state('anon');
}
```

Keep module state for what is the same for everyone.

## Effects

`$effect` is `afterRenderEffect`, so it does not run on the server. Do what must happen there in a constructor or `ngOnInit`, or in the route's resolver.

## Next

- [Angular limits](angular-limits.md)
