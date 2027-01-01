# In the browser

`getby.js/browser` has a store that survives a reload, brings the drops of one tab to the others, and [follows the changes of a server](streams.md#follow-changes).

## A store that survives a reload

`indexedDBStore()` keeps the answers in IndexedDB, so a page that is loaded again has them, and all tabs of the origin share them:

```ts
import { createClient } from 'getby.js'
import { indexedDBStore } from 'getby.js/browser'

const api = createClient({ cache: { store: indexedDBStore(), staleTime: 60_000 } })
```

An answer that is kept is asked for [as any other](cache.md#fresh-and-stale): a fresh one is given with no request, and a stale one with an `ETag` costs a `304`. It is kept for the larger of `staleTime` and `gcTime`, so set `gcTime` to how long a reload may show it.

| Option | |
|---|---|
| `name` | The name of the database. `getby`. |
| `max` | How many answers are kept, 500. The ones that end first go first. |

Where there is no IndexedDB, such as on a server, it keeps nothing, so a module may make it.

**A store on the disk can be read by whoever has the browser.** Empty it when the visitor signs out:

```ts
await api.post('/sign-out')
await api.invalidate()
```

`api.invalidate()` with no path drops everything of the client. After it the store still has the addresses of recent calls, with their query and their `scope`, for about a day, so that a request from before the sign-out writes nothing. The store has `clear()` too, which empties the whole database, those addresses with it. `clear()` alone does not empty what the client remembers, and tells no other tab: call it after `api.invalidate()`.

An answer whose lifetime has ended is not given, and a later write removes it from the disk.

A visitor who never signs out leaves what was kept for the next one, and a session in a cookie does not tell their keys apart. So give the client the id of the user as [its `scope`](cache.md), or keep sensitive answers out of the store with `cache: false`.

## Between tabs

A write in one tab drops what it made old there. `syncTabs` tells the other tabs:

```ts
import { syncTabs } from 'getby.js/browser'

const stop = syncTabs(api)
```

- After a write, or `api.invalidate()`, the other tabs drop the same answers, and their queries load again. So signing out in one tab empties them all.
- The answers are not sent, only the names of what was dropped. Each tab asks with its own cookie.
- The clients need the same `namespace`, as clients of one app do. Give `{ channel }` where two apps of one origin should not hear each other.
- Where there is no `BroadcastChannel`, or on a server, it does nothing. `stop()` ends it.

A change that another person makes on the server is not heard by this: that is what [`followChanges`](streams.md#follow-changes) and [`refetchOnFocus`](svelte.md#the-options) are for.
