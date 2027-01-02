# Caching on a server

A client in a browser serves one person. A client on a server serves many from one cache, and there one user's answer must never reach another. getby has a rule for that, and it is on outside a browser.

## The rule

A request that has an `authorization`, `cookie`, `proxy-authorization`, `x-api-key`, `api-key`, `x-goog-api-key`, `x-auth-token`, `x-access-token`, `x-session-token`, `x-session-id`, `x-user-token`, `x-token` or `apikey` header is **not cached**, unless you say whose it is. `x-api-key`, `api-key` and `x-goog-api-key` carry the keys of model providers (see [with language models](ai.md)).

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

It is a string, or a function `(request) => string`. An empty scope counts as none. Use an id that belongs to one user, or to one tenant when everyone in it sees the same. Do not use the token.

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

Some `fetch` functions add a visitor's cookies where getby cannot see them. SvelteKit's `event.fetch` is one. So the rule also covers:

- a `fetch` given to `create()` or to a call;
- a `fetch` given to `createClient` together with a `store`.

These are not cached without a `scope` or a `key` either. For a `fetch` given to `create()` or to a call it has to be said there too, or in a later `create()`: one of the client before is of the account before, and no function can read what a `fetch` adds.

The `fetch` given to `createClient` without a `store` is trusted: it serves every call of that client. If it adds a credential of its own that differs from visitor to visitor, give each call a `scope`.

`api.set`, `api.peek`, `api.keyOf` and `api.where` run the `onRequest` hooks as a call does, so they hold to the same rule, also for a credential that a hook adds: on a shared client, for a call with no `scope` and no `key`, `set` writes nothing and gives `false`, and the others find no place. The key of what `set` writes and `peek` reads is that of the request after the hooks, as it is for a call.

## Who gets which answer

Three may ask: **the client** that `createClient` made, a client made from it with **`create()`**, and **a call** with options of its own. Each may bring the credential in fixed `headers`, in a function that is `headers`, in an `onRequest` hook, by `credentials`, or unseen in a `fetch`. A client of `create()` or a call that brings none asks as the client it belongs to. This is what the key of an answer says of the account then, and whether one person can be given the answer of another:

| Who asks | The credential is from | `scope` or `key` | Shared | The key says | One gets the answer of another |
|---|---|---|---|---|---|
| the client | headers, function, hook | none | yes | not cached | no |
| the client | credentials, fetch | none | yes | nothing | the app decides (1) |
| the client | any | none | no | nothing | the app decides (2) |
| the client | any | its own | any | what the app says | the app decides (3) |
| `create()`, a call | headers, function, hook | none | yes | not cached | no |
| `create()`, a call | headers, function, hook | none | no | a hash | no |
| `create()`, a call | headers, function, hook | of the client, without the request | any | a hash | no |
| `create()`, a call | credentials | none | yes | the option | the app decides (1) |
| `create()`, a call | credentials | none | no | the option | the app decides (2) |
| `create()`, a call | credentials | of the client, without the request | any | the option | the app decides (1, 2) |
| `create()`, a call | headers, function, hook, credentials | of the client, with the request | any | what the app says | the app decides (3) |
| `create()`, a call | fetch | none | yes | not cached | no |
| `create()`, a call | fetch | of the client, without the request | yes | not cached | no |
| `create()`, a call | fetch | of the client, with the request | yes | not cached | no |
| `create()`, a call | fetch | none | no | nothing | the app decides (4) |
| `create()`, a call | fetch | of the client, without the request | no | what the app says | the app decides (4) |
| `create()`, a call | fetch | of the client, with the request | no | what the app says | the app decides (4) |
| `create()`, a call | any | its own | any | what the app says | the app decides (3) |

- **Shared** is a client outside a browser without `shared: false`.
- **Its own** is a `scope` or a `key` that is said in the same place as the credential, or after it: in the same `create()` or call, or in one that comes later.
- **Without the request** is a text, or a function that takes no parameter, such as `() => session.userId`: it knows the person of the client and nothing of another credential. **With the request** is a function that takes it, such as `(request) => userOf(request.headers)`. getby counts the parameters, so one that reads `arguments` counts as one without. It can only miss then.
- **A hash** is one of the credentials in the headers, with the option `credentials`. **The option** is that word alone, such as `omit`: it keeps the answer without a cookie from the one with it, and says nothing of whose cookie it is. The same credential finds its answer again, from another client and after a restart. A token that is renewed does not.

Where the app decides:

1. The `fetch` of a server has no cookies to add, whatever `credentials` says, and a `fetch` that the client was made with is trusted. If yours adds what differs from visitor to visitor, give each call a `scope`. With a `store` beside that `fetch` nothing is cached until there is one.
2. A client that is not shared is one person's, and so are the clients of `create()` and the calls that go with the browser's cookie, as with `credentials: 'include'`: getby cannot see whose cookie that is. The same holds for a client whose `headers` give the token of the moment. When another person signs in, or this one signs out, call `api.invalidate()`.
3. The `scope` or the `key` names the person, and getby believes it. **A `key` that leaves the account out, such as `(request) => new URL(request.url).pathname`, gives one person's answer to the next.** Say the account in it, or give a `scope` with it.
4. Such a `fetch` counts as the same visitor, as `event.fetch` of SvelteKit is. If it adds the credential of somebody else, give it a `scope`.

**The table is about what is kept.** A client that is not shared also remembers what it has shown, to show it again at once, and it does so by the call as it is written: the token of the moment is not in that. So after a change of the person `api.known()`, and a query at its first read, can still give the answer of the one before, until that call has been made again. Call `api.invalidate()` at every sign-in and every sign-out, also with a client of `create()`, whose key does have a hash.

Whichever it is, a header that is not in [the list](#the-rule) is no credential here: name it in `vary`, or give a `scope`.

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

A test that runs in Node is outside a browser, so the client of a browser app is a shared one there, and the rule holds: a call with a `fetch` of its own, or with a credential, is not cached, and `known()` gives nothing. Whether a client is in a browser is decided when it is made, by whether there is a `window` and a `document`. So run such a test in an environment that has both (jsdom, happy-dom or a real browser), set up before the module that makes the client is loaded. Or test a client that the test makes itself, with `cache: { shared: false }`.

Where the test should stay in plain Node, without such an environment, say that it is a browser with `testAsBrowser()` of [`@re-runes/core/testing`](https://pavlovt.github.io/projects/re-runes/docs/resource/), in a setup file that runs before the modules of the app. It is one switch for re-runes and for getby: the client of the app is then one visitor's, and a query, an action or a resource keeps its `error` as in a page. It does nothing in production: re-runes throws there, and getby does not listen to it.

Do not add `shared: false` to the app's client to make a test pass: the same module on a server would then be without the rule.

## What the server's answer says

Where the store is shared, an answer with `Set-Cookie` or `Cache-Control: private` is not kept. A `304 Not Modified` with one of them removes what is kept.
