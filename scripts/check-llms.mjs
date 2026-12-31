// Checks that every link of every llms.txt of the site resolves.
//
//   node scripts/check-llms.mjs          checks /llms.txt and each llms.txt it links to
//   node scripts/check-llms.mjs --local  reads this repository's own files from disk, not from the site
//
// The root llms.txt links to one llms.txt for each project. A project's llms.txt links to a Markdown
// copy of each page of its documentation. A link that answers with anything but 200, or a Markdown
// link that answers with an HTML page, is an error. So is a folder in projects/ that the root
// llms.txt does not mention, and a project that has no llms.txt of its own linked from the root.
//
// With --local, a URL of the site that this repository has a file for is read from disk, so a push
// is checked as it is, not as the site was before it. The project sites (/braceml/, /kvesto/ and the
// others) are deployed from their own repositories and are always read from the site.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const ORIGIN = 'https://pavlovt.github.io'
const repo = fileURLToPath(new URL('../', import.meta.url))
const local = process.argv.includes('--local')

// The projects that have no documentation of their own: a page about the books.
const NO_DOCS = new Set(['ccdv-f-handbook', 'compiled-books'])

/** The file of this repository that the site serves at a URL, if there is one. */
function fileOf(url) {
  if (!local || !url.startsWith(`${ORIGIN}/`)) return undefined
  const path = decodeURIComponent(new URL(url).pathname)
  const file = join(repo, path.endsWith('/') ? `${path}index.html` : path)
  return existsSync(file) && statSync(file).isFile() ? file : undefined
}

/** What a URL answers with: its status, whether it is an HTML page, and its text when asked for. */
async function get(url, wantText = false) {
  const file = fileOf(url)
  if (file) return { status: 200, html: file.endsWith('.html'), text: wantText ? readFileSync(file, 'utf8') : '' }
  for (let attempt = 1; ; attempt++) {
    try {
      const response = await fetch(url, { redirect: 'follow', headers: { 'user-agent': 'check-llms' } })
      const html = (response.headers.get('content-type') ?? '').includes('text/html')
      const text = wantText ? await response.text() : (await response.body?.cancel(), '')
      if (response.status >= 500 && attempt < 3) continue
      return { status: response.status, html, text }
    } catch (error) {
      if (attempt >= 3) return { status: 0, html: false, text: '', error: error.cause?.code ?? error.message }
    }
  }
}

/** The Markdown links of a text: [name](url). Relative ones are resolved against the file's URL. */
function linksOf(whole, base) {
  const found = new Map()
  // A link inside code is an example of a link, not one to follow.
  const text = whole.replace(/^ *(`{3,}|~{3,})[\s\S]*?^ *\1/gm, '').replace(/(`+)(?:(?!\1)[^\n])+\1/g, '')
  for (const [, name, href] of text.matchAll(/\[([^\]]+)\]\((\S+?)\)/g)) {
    if (/^(mailto:|#)/.test(href)) continue
    const url = new URL(href, base)
    url.hash = ''
    found.set(url.href, name)
  }
  return found
}

/** Runs a function over a list, a few at a time. */
async function each(items, limit, run) {
  const queue = [...items]
  await Promise.all(Array.from({ length: limit }, async () => {
    while (queue.length) await run(queue.shift())
  }))
}

const errors = []
let checked = 0

/** Checks the links of one llms.txt. Returns the links, or undefined if the file is not there. */
async function check(url) {
  const file = await get(url, true)
  if (file.status !== 200 || file.html) {
    errors.push(`${url}: ${file.html && file.status === 200 ? 'an HTML page, not a text file' : file.error ?? file.status}`)
    return undefined
  }
  if (!file.text.startsWith('# ')) errors.push(`${url}: does not start with a "# Name" title`)
  const links = linksOf(file.text, url)
  await each([...links.keys()], 8, async (link) => {
    if (link.endsWith('/llms.txt') && link !== url) return // checked as a file of its own
    const answer = await get(link)
    checked++
    if (answer.status !== 200) errors.push(`${url}: ${link} answers ${answer.error ?? answer.status}`)
    else if (link.endsWith('.md') && answer.html) errors.push(`${url}: ${link} is an HTML page, not Markdown`)
  })
  return links
}

const root = `${ORIGIN}/llms.txt`
const rootLinks = await check(root)
const projects = [...(rootLinks?.keys() ?? [])].filter((link) => link.endsWith('/llms.txt'))

for (const name of readdirSync(join(repo, 'projects'))) {
  const mentioned = [...(rootLinks?.keys() ?? [])].some((link) => link.includes(`/${name}/`))
  if (!mentioned) errors.push(`${root}: no link for projects/${name}`)
  else if (!NO_DOCS.has(name) && !projects.some((link) => link.includes(`/${name}/`)))
    errors.push(`${root}: projects/${name} has no llms.txt linked`)
}

for (const project of projects) {
  const links = await check(project)
  if (links && ![...links.keys()].some((link) => link.endsWith('.md')))
    errors.push(`${project}: no link to a Markdown page`)
}

console.log(`${projects.length + 1} llms.txt files, ${checked} links checked${local ? ', this repository read from disk' : ''}`)
if (errors.length) {
  console.error(`\n${errors.length} problem${errors.length === 1 ? '' : 's'}:\n${errors.map((e) => `  ${e}`).join('\n')}`)
  process.exit(1)
}
