# Caching on a server

A client in a browser serves one person. A client on a server serves many from one cache, and there one user's answer must never reach another. torioki has a rule for that, and it is on outside a browser.

## The rule

A request that has an `authorization`, `cookie`, `proxy-authorization`, `x-api-key`, `api-key`, `x-goog-api-key`, `x-auth-token`, `x-access-token` or `x-session-token` header is **not cached**, unless you say whose it is. `x-api-key`, `api-key` and `x-goog-api-key` carry the keys of model providers (see [with language models](ai.md)).

This list cannot be complete. A header of your own that says who is asking is not seen: give such a call a `scope`. A `key` function of your own lifts the rule too, as a `scope` does, so what it returns has to say whose the answer is.

```ts
// not cached: nothing says whose orders these are
await api('/orders', { headers: { authorization: `Bearer ${userToken}` } })
```

Such a call works, and it goes to the network every time.

## Say whose it is

`scope` is part of the key, so each user has answers of their own:

```ts
await api('/orders', {
  headers: { authorization: `Bearer ${userToken}` },
  cache: { scope: userId, staleTime: 30_000 },
})
```

It is a string, or a function that gives one. An empty scope counts as none. Use an id that belongs to one user, or to one tenant when everyone in it sees the same. Do not use the token.

## One key for everyone

A service that calls another API with its own key gets the same answer for every user. Say so with a scope that is the same for all:

```ts
const rates = createClient({
  baseURL: 'https://rates.example.com',
  headers: { authorization: `Bearer ${serviceKey}` },
  cache: { scope: 'service', staleTime: 60_000 },
})
```

## A fetch that adds cookies

Some `fetch` functions add a visitor's cookies where torioki cannot see them. SvelteKit's `event.fetch` is one. So the rule also covers:

- a `fetch` given to `create()` or to a call;
- a `fetch` given to `createClient` together with a `store`.

These are not cached without a `scope` or a `key` either.

The `fetch` given to `createClient` without a `store` is trusted: it serves every call of that client. If it adds a credential of its own that differs from visitor to visitor, give each call a `scope`.

`api.set`, `api.peek`, `api.keyOf` and `api.where` run the `onRequest` hooks as a call does, so they hold to the same rule, also for a credential that a hook adds: on a shared client, for a call with no `scope` and no `key`, `set` writes nothing and gives `false`, and the others find no place. The key of what `set` writes and `peek` reads is that of the request after the hooks, as it is for a call.

## A URL from a visitor

Do not give a client a URL that a visitor wrote. A full URL goes wherever it says, with the headers of the client. A path such as `//other/x` stays on the host of `baseURL`, but it still reaches any path of that API: check it first.

## Turning the rule off

`cache: { shared: false }` says that the store is one visitor's. It is right for a client that is made in a request, without a `store`, and goes away with it:

```ts
const forRequest = createClient({
  baseURL: 'https://api.example.com',
  headers: { authorization: `Bearer ${userToken}` },
  cache: { shared: false },
})
```

**Never set it on a client that lives longer than a request, or on one with a store that several users share.** One user would then be given another's answers.

## In a test

A test that runs in Node is outside a browser, so the client of a browser app is a shared one there, and the rule holds: a call with a `fetch` of its own, or with a credential, is not cached, and `known()` gives nothing. Whether a client is in a browser is decided when it is made, by whether there is a `window` and a `document`. So run such a test in an environment that has both (jsdom, happy-dom or a real browser), set up before the module that makes the client is loaded. Or test a client that the test makes itself, with `cache: { shared: false }`. Do not add `shared: false` to the app's client to make a test pass: the same module on a server would then be without the rule.

## What the server's answer says

Where the store is shared, an answer with `Set-Cookie` or `Cache-Control: private` is not kept. A `304 Not Modified` with one of them removes what is kept.
