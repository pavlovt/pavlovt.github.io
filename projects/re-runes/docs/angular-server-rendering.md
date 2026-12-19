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

On a server a module is shared by every request. State in a `.rune.ts` file is shared with it, so a write to it while a request renders could show up in the next one. Add `provideRunesServer()` to the server config, and such a write fails the request:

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

It marks each request with `AsyncLocalStorage`, and the runtime refuses a write to a module `$state` object, or to a module-level handle, inside it. The request ends with an error status (404 or another of 400 and over, as Angular answers a render error) and the message in the server's log, and nothing is leaked to the page.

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
