# Caching on a server

A client in a browser serves one person. A client on a server serves many from one cache, and there one user's answer must never reach another. torioki has a rule for that, and it is on outside a browser.

## The rule

A request that has an `authorization`, `cookie`, `proxy-authorization`, `x-api-key`, `api-key` or `x-goog-api-key` header is **not cached**, unless you say whose it is. The last three carry the keys of model providers (see [with language models](ai.md)).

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

## What the server's answer says

Where the store is shared, an answer with `Set-Cookie` or `Cache-Control: private` is not kept.
