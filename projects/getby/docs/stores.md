# Stores

A store is where the answers are kept. Without one, a client keeps them in the memory of its process.

## Memory

```ts
import { createClient, memoryStore } from 'getby.js'

const api = createClient({
  cache: { store: memoryStore({ max: 5000 }), staleTime: 60_000 },
})
```

`max` is the number of answers, 1000 by default. When it is full, the one that was not used for the longest time goes first.

## Redis

The stores of [Hino](https://pavlovt.github.io/projects/hino/) are getby stores as they are. `redisStore` is one that several servers can share:

```ts
import { redisStore } from 'hinojs/cache'

const api = createClient({
  baseURL: 'https://rates.example.com',
  cache: { store: redisStore(redis, { prefix: 'getby:' }), staleTime: 60_000 },
})
```

Two clients that share a store and must not share answers need a `namespace` each.

A shared store is read for many users: see [Caching on a server](server.md).

## When a store fails

A store that throws on a read counts as having no answer, and the request is made. The failure goes to `onError`, once for a call. `api.invalidate` and `api.set` reject: the old answer may still be there. Who listens hears of the drop all the same: the client forgets what it remembers, and the queries ask again.

## A store of your own

A store has five functions, which may be async. Values are text.

```ts
import type { Store } from 'getby.js'

const store: Store = {
  get: (key) => undefined,
  set: (key, value, ttl, tags) => {},
  delete: (key) => {},
  deleteTags: (tags) => {},
  claim: (key, ttl, tags) => (value) => {},
}
```

- `ttl` is in milliseconds.
- `deleteTags` deletes every value that was stored with one of the tags. It gets a second argument, `except`, when a write and its event speak of the same change (see [Change streams](streams.md)): a value or a claim that has one of these tags too was loaded after the change and may stay. A store that does not read it deletes that as well, and the value is asked for once more.
- `claim` is called before a request, and gives a function that stores its answer. When a `set`, a `delete` or a `deleteTags` for the key came in between, that function must store nothing: the answer was old before it arrived. Called without a value, it only ends the claim.
