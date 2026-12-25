// Colours the code blocks of the hand-written pages, the same way the Hino docs are coloured.
// Write a block as <pre><code class="language-ts">…</code></pre> and run `pnpm highlight`: the script replaces it
// with highlighted HTML, so the browser gets no script. To edit a block later, edit the text inside its spans, or
// put it back into the plain form and run the script again. Pages that are generated (they are already highlighted)
// have no such block and are left alone.
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync } from 'node:fs';
import { createHighlighter } from 'shiki';

const braceml = JSON.parse(readFileSync(new URL('grammars/braceml.tmLanguage.json', import.meta.url), 'utf8'));
const highlighter = await createHighlighter({
  themes: ['github-light', 'github-dark'],
  langs: ['css', 'html', 'json', 'shellscript', 'ts', 'yaml', { ...braceml, name: 'braceml' }],
});

const ENTITIES = { '&lt;': '<', '&gt;': '>', '&quot;': '"', '&#39;': "'", '&amp;': '&' };
const decode = (html) => html.replace(/&(?:lt|gt|quot|#39|amp);/g, (entity) => ENTITIES[entity]);

const pages = execFileSync('git', ['ls-files', '*.html'], { encoding: 'utf8' }).split('\n').filter(Boolean);
for (const page of pages) {
  const html = readFileSync(page, 'utf8');
  let blocks = 0;
  const out = html.replace(/<pre><code class="language-([\w-]+)">([\s\S]*?)<\/code><\/pre>/g, (_, lang, code) => {
    blocks++;
    return highlighter.codeToHtml(decode(code), {
      lang,
      themes: { light: 'github-light', dark: 'github-dark' },
      defaultColor: 'light-dark()',
    });
  });
  if (blocks) {
    writeFileSync(page, out);
    console.log(`${page}: ${blocks}`);
  }
}
