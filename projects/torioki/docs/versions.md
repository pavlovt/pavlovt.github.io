# Versions

torioki follows [semantic versioning](https://semver.org). The [changelog](https://pavlovt.github.io/projects/torioki/docs/changelog/) has each release.

## Before 1.0

A minor version may break something. Its line in the changelog begins with **Breaking:** and says what to do.
A patch version does not. So pin the minor version, which is what `npm install` writes:

```json
{ "dependencies": { "torioki": "~0.31.0" } }
```

A fix is made for the last version only.

## From 1.0

What breaks something is a major version. These stay as they are until then:

- **What the package exports.** The names, the options, their defaults and the types, of `torioki`,
  `torioki/reactive` and every entry of a framework that is there on the day of 1.0: Svelte and SvelteKit,
  React and Next.js, Vue and Nuxt, Angular, and those of re-runes: the three, and `torioki/re-runes`. No entry is experimental.
- **The rules of the cache.** What is kept, for how long, what a write drops, how requests are shared, and
  the [rule of a server](server.md) that keeps one user's answer from another.
- **What is stored and what is handed over.** The keys, the tags, the entry in a store and the data of
  `dehydrate()`.

An option, an entry or a method that is added is a minor version. A fix that makes torioki do what its
documentation says is a patch version, also when some code relied on the mistake: the changelog says so.
A rule that shows one user another's answer is fixed at once, in whatever version that takes.

## What is in a store after an upgrade

A store such as Redis outlives a release, so it can hold entries that an older version wrote. An entry has a
format number, `v: 1`, and an entry with another number is not used: the call asks the server, and writes a
new one. The data of `dehydrate()` has the same number, and `hydrate()` takes nothing of another. So a later
format is safe to deploy while old entries or old pages are around.

The data of `dehydrate()` may get a field without a new number too. `failures`, since 0.25.0, has the calls that the server was refused. A browser with an older torioki does not read it, and asks for those calls, as before. A newer one takes a page without it.

A newer version may add a field to an entry without a new number. One such field is `byHand`, since 0.16.0:
an answer written with `set` is marked, and no `onResponse` hook runs on it. An older torioki that reads the
same store does not know the mark, and runs the hooks. While two versions share a store, give them a
`namespace` of their own.

Another is `vary`, since 0.30.0: the headers that [the `Vary` of the answer](cache.md#the-vary-of-an-answer) named, with what the request had of each. An older torioki does not read it, and gives the answer to a request with another value, as it did before. An entry without it, as an older version wrote, is given to every request.
