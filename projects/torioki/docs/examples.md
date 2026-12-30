# Examples

Apps and scripts in the repository, each with what it shows. They run without an account, a key or the network; [how to run them](https://github.com/pavlovt/torioki/tree/v0.31.1/examples) is there.

| To see | Example |
|---|---|
| calls, errors, the cache, dropping, hooks, retries, stores | [node](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/node) |
| a cache on a server that many visitors share | [node/server-cache.ts](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/node/server-cache.ts) |
| queries with no framework | [vanilla](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/vanilla) |
| React, in `StrictMode` | [react](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/react) |
| Next.js with server rendering, Server Components and Client Components | [next](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/next) |
| Vue, with components in `.vue` files | [vue](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/vue) |
| Nuxt with server rendering, with the `torioki/nuxt` module | [nuxt](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/nuxt) |
| Angular with server rendering, the API in the same process | [angular](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/angular) |
| rune files in React, Vue and Angular, through re-runes | [re-runes](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/re-runes) |
| the store that survives a reload, and events between tabs | [offline](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/offline) |
| event streams read as they come, and a list that follows changes | [live](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/live) |
| a chat page with `stream`, in each framework | the `/chat` page of [sveltekit](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/sveltekit), [react](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/react), [next](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/next), [vue](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/vue), [nuxt](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/nuxt), [angular](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/angular) and [vanilla](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/vanilla) |
| routes of a server that call a model: streamed, kept for all, kept for each user | [ai/server](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/ai/server) |
| SvelteKit with server rendering | [sveltekit](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/sveltekit) |
| Hino's typed client over torioki, and a typed call in a query | [hino](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/hino) |
| a client that knows its API from an OpenAPI document, its paths in one object, and openapi-fetch over torioki | [openapi](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/openapi) |
| a client shared between requests on Cloudflare Workers | [workers](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/workers) |
| a model call kept by its body, rate limits, counting tokens | [ai/node](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/ai/node) |
| the SDKs of OpenAI, Anthropic and the AI SDK over torioki | [ai/sdk](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/ai/sdk) |
| the tools of an agent, and an MCP client | [ai/tools](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/ai/tools) |
| the API that the apps call | [api](https://github.com/pavlovt/torioki/tree/v0.31.1/examples/api) |

## Larger apps

One task tracker with sign-in, projects, a board and live changes, in the repository of [Hino](https://pavlovt.github.io/projects/hino/). Its API runs inside the server of each framework, and the pages call it through torioki. [How to run them](https://github.com/pavlovt/hino/tree/53ea7ab/integrations).

| To see | App |
|---|---|
| Next.js with Server Components, Server Actions and `useQuery` | [nextjs](https://github.com/pavlovt/hino/tree/53ea7ab/integrations/nextjs) |
| Nuxt with the `torioki/nuxt` module and Hino's typed calls in `query` | [nuxt](https://github.com/pavlovt/hino/tree/53ea7ab/integrations/nuxt) |
| Angular with server rendering and sign-in by a cookie | [angular](https://github.com/pavlovt/hino/tree/53ea7ab/integrations/angular) |
| React in the browser, with re-runes: every read a `query` in a rune file, with React Compiler | [react](https://github.com/pavlovt/hino/tree/main/integrations/react) |
| One set of rune files for React, Vue and Angular, through `torioki/re-runes` | [tracker-client](https://github.com/pavlovt/hino/tree/main/integrations/tracker-client) |
| The same rune files in Vue and in Angular without zone.js | [tracker-vue](https://github.com/pavlovt/hino/tree/main/integrations/tracker-vue), [tracker-angular](https://github.com/pavlovt/hino/tree/main/integrations/tracker-angular) |

The guide for the last three is [React, Vue and Angular with re-runes and torioki](https://pavlovt.github.io/projects/hino/docs/re-runes/).
