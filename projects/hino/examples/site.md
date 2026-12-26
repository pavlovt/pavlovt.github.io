# Example: site

Pages: server-rendered HTML with BraceML views (a layout, a form, error pages) beside a JSON API in the same app.

## examples/site/app.ts

```ts
/**
 * Pages: server-rendered HTML with BraceML views (a layout, a form, error pages) beside a JSON
 * API in the same app.
 *
 * Guide: docs/views.md
 *
 * Not like Nest: no `app.setViewEngine()` and no `app.setBaseViewsDir()`. The `braceml()`
 * plugin is the view engine, and `@Render('home')` is the decorator you know. An error on
 * a page is a page too (`errorViews`), with no exception filter, and every view is compiled
 * when the app boots, so a missing one stops the boot and not the first request.
 */
import { fileURLToPath } from 'node:url'
import {
  type AppOptions,
  Controller,
  createApp,
  Get,
  Injectable,
  type Input,
  inject,
  NotFoundException,
  Post,
  Render,
} from 'hinojs'
import { braceml } from 'hinojs/braceml'
import type { Context } from 'hono'
import { z } from 'zod'

interface Article {
  slug: string
  title: string
  body: string
  date: Date
}

@Injectable()
export class Articles {
  private list: Article[] = [
    { slug: 'hello', title: 'Hello', body: 'The first article.', date: new Date('2026-01-05') },
  ]

  all() {
    return this.list
  }

  find(slug: string) {
    const article = this.list.find((candidate) => candidate.slug === slug)
    if (!article) throw new NotFoundException(`There is no article "${slug}"`)
    return article
  }

  add(title: string, body: string) {
    const article = { slug: title.toLowerCase().replace(/[^a-z0-9]+/g, '-'), title, body, date: new Date() }
    this.list.push(article)
    return article
  }
}

const bySlug = { params: z.object({ slug: z.string() }) }
// A form is read as the body, like JSON. The schema is the same kind.
const newArticle = { body: z.object({ title: z.string().min(3), body: z.string().min(1) }) }

/** The pages. A handler returns the data of its view. */
@Controller()
export class PageController {
  private articles = inject(Articles)

  @Get()
  @Render('home')
  home() {
    return { articles: this.articles.all() }
  }

  @Get('articles/:slug', bySlug)
  @Render('article')
  article({ params }: Input<typeof bySlug>) {
    // The NotFoundException of the service becomes the `not-found` page.
    return { article: this.articles.find(params.slug) }
  }

  @Post('articles', newArticle)
  @Render('article')
  create({ body }: Input<typeof newArticle>, c: Context) {
    const article = this.articles.add(body.title, body.body)
    // A handler can answer with a Response. After a form, that is a redirect.
    return c.redirect(`/articles/${article.slug}`, 303)
  }
}

/** The same data as JSON. Its errors stay problem documents. */
@Controller('api/articles')
export class ArticleApiController {
  private articles = inject(Articles)

  @Get()
  list() {
    return this.articles.all().map(({ slug, title }) => ({ slug, title }))
  }

  @Get(':slug', bySlug)
  get({ params }: Input<typeof bySlug>) {
    return this.articles.find(params.slug)
  }
}

export const options = {
  controllers: [PageController, ArticleApiController],
  plugins: [
    braceml({
      views: fileURLToPath(new URL('./views', import.meta.url)),
      // What every view and component can read by name. A function gets the request.
      globals: (c) => ({
        site: 'Hino site',
        path: c.req.path,
        formatDate: (date: Date) => date.toISOString().slice(0, 10),
      }),
      errorViews: { 404: 'not-found', default: 'error' },
    }),
  ],
} satisfies AppOptions

export const buildApp = () => createApp(options)
```

## examples/site/main.ts

```ts
import { listen } from 'hinojs/node'
import { buildApp } from './app.js'

await listen(await buildApp(), { port: 3000 })
```

## examples/site/app.test.ts

```ts
import { createTestApp } from 'hinojs/testing'
import { expect, test } from 'vitest'
import { Articles, options } from './app.js'

const html = { accept: 'text/html' }
const form = (fields: Record<string, string>) => ({
  method: 'POST',
  headers: { 'content-type': 'application/x-www-form-urlencoded' },
  body: new URLSearchParams(fields).toString(),
})

test('a page is the view rendered with what the handler returns', async () => {
  const app = await createTestApp(options)

  const home = await app.request('/')
  expect(home.headers.get('content-type')).toBe('text/html; charset=UTF-8')
  const page = await home.text()
  expect(page).toContain('<title>Articles · Hino site</title>')
  expect(page).toContain('<a href="/articles/hello">Hello</a>')
  expect(page).toContain('<small>2026-01-05</small>') // a helper from the globals
  expect(page).toContain('You are at /') // a global from the request
})

test('a form is validated like JSON, and answered with a redirect', async () => {
  const app = await createTestApp(options)

  const created = await app.request('/articles', form({ title: 'Second one', body: 'More.' }))
  expect([created.status, created.headers.get('location')]).toEqual([303, '/articles/second-one'])
  expect(await (await app.request('/articles/second-one')).text()).toContain('<h1>Second one</h1>')

  // A title that is too short: the error page, with the issues.
  const refused = await app.request('/articles', form({ title: 'No', body: 'x' }))
  expect(refused.status).toBe(400)
  expect(await refused.text()).toMatch(/<h1>400 Bad Request<\/h1>[\s\S]*<li>title: /)
})

test('errors are pages on a page, and problem documents on the API', async () => {
  const app = await createTestApp(options)

  const page = await app.request('/articles/nope')
  expect(page.status).toBe(404)
  expect(await page.text()).toContain('<p>There is no article &quot;nope&quot;</p>')

  const api = await app.request('/api/articles/nope')
  expect(api.headers.get('content-type')).toBe('application/problem+json')
  expect(await api.json()).toMatchObject({ status: 404, detail: 'There is no article "nope"' })

  // No route at all: a page for a browser, the document for anything else.
  expect(await (await app.request('/nowhere', { headers: html })).text()).toContain('<h1>Not found</h1>')
  expect((await app.request('/nowhere')).headers.get('content-type')).toBe('application/problem+json')
})

test('a page can be tested with a fake for its service', async () => {
  const app = await createTestApp({
    ...options,
    overrides: [{ provide: Articles, useValue: { all: () => [] } }],
  })
  expect(await (await app.request('/')).text()).toContain('<p>Nothing yet.</p>')
})
```
