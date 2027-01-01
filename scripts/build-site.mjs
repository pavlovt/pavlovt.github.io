// Builds the site as it is deployed: the files of this repository, and the search index over them.
//
//   node scripts/build-site.mjs <folder>           writes the site into the folder, which is emptied first
//   node scripts/build-site.mjs <folder> --ask     only says whether the folder would be taken
//
// The folder is emptied only if an earlier build made it: it must be missing, empty, or hold the
// file that a build leaves in it. Inside the repository only _site is taken.
//
// The Pages workflow runs it and deploys the folder. The site is the committed files as they are,
// without those that only the repository needs. The index is Pagefind's, in <folder>/pagefind:
// search.js reads it for a search over all projects, together with the index that each project site
// (/braceml/, /kvesto/ and the others) builds for itself.
//
// No page is marked for the index by hand or by its generator. What is searched on a page is its
// <main>, and the project a page belongs to is known from its path: it becomes the page's "project"
// filter, by which a search is narrowed to one project.
import { execFileSync } from 'node:child_process'
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { dirname, isAbsolute, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import * as pagefind from 'pagefind'

const repo = fileURLToPath(new URL('../', import.meta.url))
const out = process.argv[2] && resolve(process.argv[2])
if (!out) {
  console.error('usage: node scripts/build-site.mjs <folder>')
  process.exit(1)
}
// The file a build leaves in its folder, by which the next build knows the folder is its own.
const MARK = '.site-build'
const refuse = (why) => {
  console.error(`${out}: ${why}`)
  process.exit(1)
}
// Windows does not tell D:\work from d:\WORK, so neither does the comparison.
const same = process.platform === 'win32' ? (path) => path.toLowerCase() : (path) => path
const inside = (folder, of) => {
  const path = relative(same(of), same(folder))
  return path === '' || (!path.startsWith('..') && !isAbsolute(path))
}
if (inside(resolve(repo), out)) refuse('holds the repository. Give a folder of its own')
if (inside(out, resolve(repo)) && same(relative(resolve(repo), out)) !== '_site') refuse('inside the repository, only _site is written')
if (existsSync(out) && readdirSync(out).length && !existsSync(join(out, MARK)))
  refuse(`not empty, and not made by an earlier build (no ${MARK} in it). Remove it yourself if it is the right one`)
if (process.argv.includes('--ask')) {
  console.log(`${out}: would be taken`)
  process.exit(0)
}

// What the repository needs and the site does not.
const NOT_SITE = [/^\.github\//, /^scripts\//, /^NOTES\.md$/, /^package\.json$/, /^pnpm-[\w-]+\.yaml$/, /^\.gitignore$/]

// The project of the pages in a folder of projects/, as the search names it. A project that has its
// documentation on this site has the name that SITES in search.js gives it.
const PROJECTS = {
  'brace-auth': 'brace-auth',
  'brace-cms': 'brace-cms',
  braceml: 'braceml',
  'ccdv-f-handbook': 'CCDV-F Handbook',
  'claude-plugins': 'claude-plugins',
  'compiled-books': 'Compiled Books',
  hino: 'Hino',
  kvesto: 'Kvesto',
  'novel-review': 'novel-review',
  'qa-gard': 'qa-gard',
  're-runes': 're-runes',
  torioki: 'torioki',
}

// Parts of <main> that are not the page's own text: the links to the previous and the next page.
const NOT_TEXT = ['.turns', '.docs-search-open']

const files = execFileSync('git', ['ls-files', '-z'], { cwd: repo, encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 })
  .split('\0')
  .filter((file) => file && !NOT_SITE.some((not) => not.test(file)))

rmSync(out, { recursive: true, force: true })
mkdirSync(out, { recursive: true })
writeFileSync(join(out, MARK), 'Made by scripts/build-site.mjs, which empties this folder before each build.\n')
for (const file of files) {
  mkdirSync(dirname(join(out, file)), { recursive: true })
  cpSync(join(repo, file), join(out, file))
}

const { index, errors: startErrors } = await pagefind.createIndex({ rootSelector: 'main', excludeSelectors: NOT_TEXT })
if (!index) throw new Error(`Pagefind did not start: ${startErrors.join('; ')}`)

const problems = []
let pages = 0
for (const file of files.filter((file) => file.endsWith('.html'))) {
  let content = readFileSync(join(repo, file), 'utf8')
  if (!/<main[\s>]/.test(content)) {
    problems.push(`${file}: no <main>, so nothing of it is searched`)
    continue
  }
  const folder = /^projects\/([^/]+)\//.exec(file)?.[1]
  if (folder) {
    if (!Object.hasOwn(PROJECTS, folder)) {
      problems.push(`${file}: projects/${folder} has no name in PROJECTS of scripts/build-site.mjs`)
      continue
    }
    content = content.replace(/<main(?=[\s>])/, `<main data-pagefind-filter="project:${PROJECTS[folder]}"`)
  }
  const { errors } = await index.addHTMLFile({ sourcePath: file, content })
  if (errors.length) problems.push(`${file}: ${errors.join('; ')}`)
  else pages++
}

const { errors: writeErrors } = await index.writeFiles({ outputPath: join(out, 'pagefind') })
problems.push(...writeErrors)
await pagefind.close()

console.log(`${files.length} files, ${pages} pages in the search index, in ${out}`)
if (problems.length) {
  console.error(`\n${problems.length} problem${problems.length === 1 ? '' : 's'}:\n${problems.map((p) => `  ${p}`).join('\n')}`)
  process.exit(1)
}
