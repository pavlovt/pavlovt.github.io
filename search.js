// Search for the documentation of every project, and for the site as a whole.
//
// Inside one project's documentation it runs in the browser with no index: the pages are those the
// documentation's own navigation links to, fetched when the search is first opened. That search
// looks in titles, headings, text or code, for whole words and with the case matched.
//
// A search over all projects reads an index instead, which Pagefind builds when a site is deployed:
// this site's, in /pagefind/ (scripts/build-site.mjs), and one in each project site that is deployed
// from its own repository. Only the parts of an index that a query needs are downloaded. A project
// whose index cannot be read is left out, and without this site's index the pages are fetched as
// they are inside one project.
//
// The user site's pages load it from theme.js; a project site loads it with
// <script src="/search.js" defer></script>. A page outside every documentation, such as the home
// page, gets a button in the header, and searches all projects.
(() => {
  if (window.docsSearch) return;
  window.docsSearch = true;

  // Where each project's documentation starts. A project site that is deployed from its own
  // repository has its own search index, in the folder that "index" names.
  const SITES = [
    { name: 'brace-auth', base: '/brace-auth/', start: '/brace-auth/', index: '/brace-auth/pagefind/' },
    { name: 'brace-cms', base: '/brace-cms/', start: '/brace-cms/docs/getting-started/', index: '/brace-cms/pagefind/' },
    { name: 'braceml', base: '/braceml/', start: '/braceml/docs/', index: '/braceml/pagefind/' },
    // The books of the CCDV-F Handbook: each book is searched by itself, as its chapters are long.
    { name: 'CCDV-F Handbook, Volume I', base: '/projects/ccdv-f-handbook/handbook/', start: '/projects/ccdv-f-handbook/handbook/' },
    { name: 'CCDV-F Handbook, Volume II', base: '/projects/ccdv-f-handbook/volume-2/', start: '/projects/ccdv-f-handbook/volume-2/' },
    { name: 'CCDV-F Mock Exams', base: '/projects/ccdv-f-handbook/mock-exams/', start: '/projects/ccdv-f-handbook/mock-exams/' },
    { name: 'CCDV-F Listening Edition', base: '/projects/ccdv-f-handbook/listening-edition/', start: '/projects/ccdv-f-handbook/listening-edition/' },
    { name: 'Engineering with Models and Agents', base: '/projects/ccdv-f-handbook/engineering-with-models-and-agents/', start: '/projects/ccdv-f-handbook/engineering-with-models-and-agents/' },
    { name: 'Hino', base: '/projects/hino/docs/', start: '/projects/hino/docs/' },
    { name: 'Kvesto', base: '/kvesto/', start: '/kvesto/', index: '/kvesto/pagefind/' },
    { name: 'novel-review', base: '/novel-review/', start: '/novel-review/', index: '/novel-review/pagefind/' },
    { name: 'qa-gard', base: '/qa-gard/', start: '/qa-gard/docs/getting-started/', index: '/qa-gard/pagefind/' },
    { name: 're-runes', base: '/projects/re-runes/docs/', start: '/projects/re-runes/docs/' },
    { name: 'torioki', base: '/projects/torioki/docs/', start: '/projects/torioki/docs/' },
  ];
  // This site's own index: its pages, and the documentation of the projects that have no "index".
  const INDEX = '/pagefind/';

  // Every documentation has its navigation in .docs-side, as Hino's does.
  const findNav = (doc) => doc.querySelector('.docs-side');

  // Which documentation this is. A project site may also serve its pages in another language, under
  // /bg/ for example; those are searched as the English ones, which hold the text of the documentation.
  // A page outside every documentation has none, and searches all of them.
  const here = SITES.find((site) => location.pathname.startsWith(site.base));

  // A page of a documentation also gets the list of its subtitles, from contents.js.
  if (here || findNav(document)) {
    const contents = document.createElement('script');
    contents.src = new URL('contents.js', document.currentScript.src).href;
    document.head.append(contents);
  }

  const DEFAULTS = {
    scope: 'project',
    match: 'all',
    title: true,
    heading: true,
    text: true,
    code: true,
    whole: false,
    cased: false,
  };
  let options = { ...DEFAULTS };
  try {
    Object.assign(options, JSON.parse(localStorage.getItem('docs-search') ?? '{}'));
  } catch {}
  const save = () => {
    try {
      localStorage.setItem('docs-search', JSON.stringify(options));
    } catch {}
  };

  const el = (tag, props = {}, ...children) => {
    const node = Object.assign(document.createElement(tag), props);
    node.append(...children);
    return node;
  };

  // ---------------------------------------------------------------- the index

  const tidy = (text) => text.replace(/\s+/g, ' ').trim();
  const BLOCKS = new Set(['P', 'LI', 'TD', 'TH', 'TR', 'PRE', 'DIV', 'BR', 'UL', 'OL', 'TABLE', 'BLOCKQUOTE', 'FIGCAPTION']);

  /** A page as its parts, one per heading, with the prose and the code of each apart. */
  function parts(doc) {
    const root = doc.querySelector('article') ?? doc.querySelector('main') ?? doc.body;
    const copy = root.cloneNode(true);
    for (const extra of copy.querySelectorAll('nav, aside, script, style, button, .turns, .docs-search-open')) extra.remove();
    const found = [{ id: '', heading: '', text: '', code: '' }];
    const walk = (node, inCode) => {
      for (const child of node.childNodes) {
        const part = found.at(-1);
        if (child.nodeType === 3) {
          part[inCode ? 'code' : 'text'] += child.data;
        } else if (child.nodeType === 1) {
          if (/^H[1-4]$/.test(child.tagName)) {
            const heading = tidy(child.textContent).replace(/\s*#$/, '');
            // The h1 is the page's title: what follows it is the top of the page, not a part of its own.
            if (child.tagName !== 'H1') found.push({ id: child.id, heading, text: '', code: '' });
            continue;
          }
          walk(child, inCode || child.tagName === 'PRE');
          if (BLOCKS.has(child.tagName)) {
            found.at(-1).text += ' ';
            if (inCode) found.at(-1).code += ' ';
          }
        }
      }
    };
    walk(copy, false);
    return found.map((part) => ({ ...part, text: tidy(part.text), code: tidy(part.code) }));
  }

  /** The pages a navigation links to, each with the group of the navigation it is under. */
  function links(doc, url, site) {
    const found = new Map([[new URL(site.start, location.origin).pathname, '']]);
    let group = '';
    // a list of links that are not documentation, such as a playground, is left out
    for (const node of findNav(doc)?.querySelectorAll(':scope > p, .docs-group > summary, .docs-group > p, a[href]') ?? []) {
        if (node.tagName !== 'A') {
          group = tidy(node.textContent);
          continue;
        }
        if (node.closest('[data-search="off"]')) continue;
        const target = new URL(node.getAttribute('href'), url);
        const path = target.pathname.replace(/index\.html$/, '');
        const file = /\.[a-z0-9]+$/i.exec(path)?.[0];
        if (target.origin !== location.origin || !path.startsWith(site.base) || (file && file !== '.html')) continue;
        if (!found.get(path)) found.set(path, group);
    }
    return found;
  }

  async function load(path) {
    const response = await fetch(path);
    if (!response.ok) throw new Error(`${response.status} ${path}`);
    return new DOMParser().parseFromString(await response.text(), 'text/html');
  }

  const indexes = new Map();
  /** The parts of every page of a project's documentation. Fetched once. */
  function index(site) {
    if (!indexes.has(site.name)) {
      const built = (async () => {
        const first = await load(site.start);
        const pages = [...links(first, new URL(site.start, location.origin), site)];
        const out = [];
        let missed = 0;
        const next = async () => {
          for (let page = pages.shift(); page; page = pages.shift()) {
            const [path, group] = page;
            try {
              const doc = path === site.start ? first : await load(path);
              const title = tidy(doc.querySelector('h1')?.textContent ?? doc.title);
              for (const part of parts(doc)) out.push({ ...part, site: site.name, path, group, title });
            } catch {
              missed++;
            }
          }
        };
        await Promise.all(Array.from({ length: 6 }, next));
        return { parts: out, missed };
      })();
      // A failed fetch is tried again the next time.
      built.catch(() => indexes.delete(site.name));
      indexes.set(site.name, built);
    }
    return indexes.get(site.name);
  }

  // ---------------------------------------------------------------- matching

  const literal = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  function pattern(term) {
    const word = '[\\p{L}\\p{N}_]';
    const body = options.whole ? `(?<!${word})${literal(term)}(?!${word})` : literal(term);
    return new RegExp(body, options.cased ? 'gu' : 'giu');
  }

  /** `word "a phrase" -without` into what must be there and what must not. */
  function parse(query) {
    const wanted = [];
    const unwanted = [];
    if (options.match === 'phrase') {
      const phrase = tidy(query.replaceAll('"', ''));
      if (phrase) wanted.push(phrase);
    } else {
      for (const [, minus, phrase, word] of query.matchAll(/(-?)(?:"([^"]*)"?|(\S+))/g)) {
        const term = tidy(phrase ?? word);
        if (term) (minus ? unwanted : wanted).push(term);
      }
    }
    return { wanted, unwanted };
  }

  const WEIGHT = { title: 12, heading: 8, text: 1, code: 1 };

  function search(all, query, group) {
    const { wanted, unwanted } = parse(query);
    if (!wanted.length) return { found: [], terms: [] };
    const fields = Object.keys(WEIGHT).filter((field) => options[field]);
    const terms = wanted.map(pattern);
    const without = unwanted.map(pattern);
    const found = [];
    for (const part of all) {
      if (group && part.group !== group) continue;
      if (without.some((re) => fields.some((field) => part[field].search(re) >= 0))) continue;
      let score = 0;
      let matched = 0;
      // A title is shared by all parts of its page, so it alone does not list the parts under it.
      let own = !part.heading;
      for (const re of terms) {
        let hit = false;
        for (const field of fields) {
          const count = part[field].match(re)?.length ?? 0;
          if (!count) continue;
          hit = true;
          if (field !== 'title') own = true;
          score += WEIGHT[field] * Math.min(count, 5) * (field === 'title' && part.heading ? 0.25 : 1);
        }
        if (hit) matched++;
      }
      const enough = options.match === 'any' ? matched > 0 : matched === terms.length;
      if (enough && own) found.push({ part, score: score + matched * 20 });
    }
    found.sort((a, b) => b.score - a.score);
    // A few parts of each page, so that one page does not fill the list; all of them where there is one page.
    const most = new Set(all.map((part) => part.path)).size > 1 ? 4 : Infinity;
    const perPage = new Map();
    return {
      terms,
      found: found.filter(({ part }) => {
        const key = part.path;
        perPage.set(key, (perPage.get(key) ?? 0) + 1);
        return perPage.get(key) <= most;
      }),
    };
  }

  /** Text with what matched marked, built as nodes: nothing from a page is read as HTML. */
  function marked(text, terms) {
    const spans = terms
      .flatMap((re) => [...text.matchAll(re)].map((m) => [m.index, m.index + m[0].length]))
      .sort((a, b) => a[0] - b[0]);
    const out = document.createDocumentFragment();
    let at = 0;
    for (const [from, to] of spans) {
      if (to <= at) continue;
      out.append(text.slice(at, Math.max(at, from)), el('mark', {}, text.slice(Math.max(at, from), to)));
      at = to;
    }
    out.append(text.slice(at));
    return out;
  }

  function snippet(part, terms) {
    for (const field of ['text', 'code']) {
      if (!options[field]) continue;
      for (const re of terms) {
        const at = part[field].search(re);
        if (at < 0) continue;
        const from = Math.max(0, at - 60);
        const cut = part[field].slice(from, at + 140);
        return { field, text: `${from ? '…' : ''}${cut}${at + 140 < part[field].length ? '…' : ''}` };
      }
    }
    return { field: 'text', text: part.text.slice(0, 160) };
  }

  /** The part of the page, and the first match in it for browsers that mark text from the address. */
  function address(part, terms) {
    const words = terms.map((re) => part.text.match(re)?.[0]).find(Boolean);
    const fragment = words ? `:~:text=${encodeURIComponent(words).replaceAll('-', '%2D')}` : '';
    return part.id || fragment ? `${part.path}#${part.id}${fragment}` : part.path;
  }

  // ---------------------------------------------------------------- all projects

  /** Whether the search is over all projects: asked for, or the page is in no documentation. */
  const everywhere = () => !here || options.scope === 'all';

  let engine;
  // The project indexes that broke the search when they were added: left out from then on.
  const unreadable = new Set();
  /** Pagefind with the index of this site and of every project site that has one. Loaded once. */
  function pagefind() {
    engine ??= (async () => {
      const { createInstance } = await import(`${INDEX}pagefind.js`);
      const others = SITES.filter((site) => site.index);
      // Asked for first: Pagefind does not say when an index it is given is not there.
      const there = await Promise.all(
        others.map((site) => fetch(`${site.index}pagefind-entry.json`).then((entry) => entry.ok, () => false)),
      );
      // An index that is there and cannot be read whole leaves the search broken, so the search is
      // made again without it.
      for (;;) {
        const found = createInstance({ excerptLength: 24 });
        await found.init();
        let broken = false;
        for (const site of others.filter((site, i) => there[i] && !unreadable.has(site.name))) {
          try {
            await found.mergeIndex(site.index.replace(/\/$/, ''), { mergeFilter: { project: site.name } });
            await found.filters();
          } catch {
            unreadable.add(site.name);
            broken = true;
            break;
          }
        }
        if (broken) continue;
        const names = Object.keys((await found.filters()).project ?? {});
        return { found, names, missed: there.filter((ok) => !ok).length + unreadable.size };
      }
    })();
    // A failed load is tried again the next time.
    engine.catch(() => (engine = undefined));
    return engine;
  }

  /** An excerpt of Pagefind's, which marks what matched with <mark>, as nodes: nothing of it is read as HTML. */
  function excerpt(html) {
    const out = document.createDocumentFragment();
    for (const node of new DOMParser().parseFromString(html, 'text/html').body.childNodes) {
      out.append(node.nodeName === 'MARK' ? el('mark', {}, node.textContent) : node.textContent);
    }
    return out;
  }

  /** The project of a page that was found. A page of a project site's own index does not carry its name. */
  const projectOf = (page) =>
    page.filters?.project?.[0] ?? SITES.find((site) => site.index && page.url.startsWith(site.base))?.name ?? '';

  /** The results of a search over all projects: a few parts of each of the first pages. */
  async function searchAll(query, project) {
    const { found, names, missed } = await pagefind();
    if (!query.trim()) return { names, missed, total: 0, shown: [] };
    // The index has words without the $ of a rune, and finds nothing for a word with one.
    const answer = await found.search(query.replaceAll('$', ' '), project ? { filters: { project } } : {});
    const pages = await Promise.all(answer.results.slice(0, 12).map((result) => result.data()));
    const shown = pages.flatMap((page) => {
      const title = page.meta?.title ?? page.url;
      const subs = page.sub_results?.length ? page.sub_results : [{ title, url: page.url, excerpt: page.excerpt }];
      return subs.slice(0, 3).map((sub) => ({
        url: sub.url,
        where: [projectOf(page), sub.title !== title ? title : ''].filter(Boolean).join(' › '),
        title: sub.title || title,
        excerpt: sub.excerpt,
      }));
    });
    return { names, missed, total: answer.results.length, pages: pages.length, shown };
  }

  // ---------------------------------------------------------------- the window

  const STYLE = `
.docs-search-open { display: flex; align-items: center; gap: .5rem; width: 100%; margin: 0 0 1rem; padding: .45rem .6rem;
  font: inherit; font-size: .9rem; line-height: 1.3; color: inherit; background: transparent; cursor: pointer; text-align: left;
  border: 1px solid color-mix(in srgb, currentColor 25%, transparent); border-radius: 8px; }
.docs-search-open:hover, .docs-search-open:focus-visible { border-color: color-mix(in srgb, currentColor 60%, transparent); }
.docs-search-narrow { display: none; margin-top: 1rem; }
.docs-search-narrow .docs-search-open { margin: 0; }
@media (width < 52rem) { .docs-search-narrow { display: block; } }
.docs-search-open svg { width: 1rem; height: 1rem; flex: none; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; }
.docs-search-open span { flex: 1; opacity: .75; }
.docs-search-open kbd { font: .72rem/1.4 ui-monospace, Consolas, monospace; opacity: .7; white-space: nowrap; }
.docs-search { box-sizing: border-box; width: min(46rem, calc(100vw - 2rem)); max-height: min(40rem, calc(100dvh - 4rem)); margin: 2rem auto auto;
  padding: 0; overflow: hidden; background: var(--ds-bg); color: var(--ds-text); text-align: left; font-size: .95rem; line-height: 1.45;
  border: 1px solid color-mix(in srgb, var(--ds-text) 22%, transparent); border-radius: 12px; box-shadow: 0 20px 60px rgb(0 0 0 / .4); }
.docs-search[open] { display: flex; flex-direction: column; }
.docs-search::backdrop { background: rgb(0 0 0 / .55); }
.docs-search * { box-sizing: border-box; }
.docs-search input[type=search], .docs-search select, .docs-search button { font: inherit; color: inherit; background: var(--ds-bg);
  border: 1px solid color-mix(in srgb, var(--ds-text) 25%, transparent); border-radius: 8px; }
.docs-search button { cursor: pointer; padding: .4rem .7rem; font-size: .85rem; }
.docs-search-top { display: flex; gap: .5rem; padding: .8rem .8rem .5rem; }
.docs-search-top input { flex: 1; min-width: 0; padding: .5rem .7rem; font-size: 1.05rem; }
.docs-search details { padding: 0 .8rem; flex: none; }
.docs-search summary { cursor: pointer; font-size: .88rem; opacity: .85; }
.docs-search-options { display: flex; flex-wrap: wrap; align-items: center; gap: .5rem 1.25rem; padding: .6rem 0 .2rem; font-size: .88rem; }
.docs-search-options label { display: inline-flex; align-items: center; gap: .35rem; margin: 0; }
.docs-search-options fieldset { display: flex; flex-wrap: wrap; gap: .75rem; margin: 0; padding: 0; border: 0; }
.docs-search-options legend { float: left; margin-right: .75rem; padding: 0; opacity: .7; }
.docs-search-options select { padding: .2rem .4rem; }
.docs-search-options p { flex-basis: 100%; margin: 0; opacity: .7; }
.docs-search-status { margin: 0; padding: .5rem .8rem; font-size: .82rem; opacity: .7;
  border-bottom: 1px solid color-mix(in srgb, var(--ds-text) 15%, transparent); }
.docs-search ul.docs-search-results { list-style: none; margin: 0; padding: .4rem; overflow: auto; flex: 1; min-height: 6rem; }
.docs-search-results li { margin: 0; }
.docs-search-results a { display: block; padding: .55rem .6rem; border-radius: 8px; color: inherit; text-decoration: none; }
.docs-search-results a.chosen, .docs-search-results a:hover { background: color-mix(in srgb, var(--ds-text) 10%, transparent); }
.docs-search-results strong { display: block; }
.docs-search-results small { display: block; font-size: .8rem; opacity: .65; }
.docs-search-results span { display: block; font-size: .85rem; opacity: .85; overflow-wrap: anywhere; }
.docs-search-results span.code { font-family: ui-monospace, Consolas, monospace; font-size: .8rem; }
.docs-search mark { background: color-mix(in srgb, #f5b400 45%, transparent); color: inherit; border-radius: 2px; padding: 0; }
`;
  document.head.append(el('style', {}, STYLE));

  const input = el('input', { type: 'search', placeholder: 'Search the documentation', autocomplete: 'off', spellcheck: false });
  input.setAttribute('aria-label', 'Search the documentation');
  const close = el('button', { type: 'button' }, 'Esc');
  close.setAttribute('aria-label', 'Close the search');
  const status = el('p', { className: 'docs-search-status' });
  status.setAttribute('role', 'status');
  const results = el('ul', { className: 'docs-search-results' });

  const radio = (name, value, label) => {
    const box = el('input', { type: 'radio', name: `docs-search-${name}`, value, checked: options[name] === value });
    box.addEventListener('change', () => {
      options[name] = value;
      // The scope decides which choices there are. The others stay as they are, with the focus.
      if (name === 'scope') {
        fillOptions();
        panel.querySelector('input[name="docs-search-scope"]:checked')?.focus();
      }
      changed();
    });
    return el('label', {}, box, label);
  };
  const check = (name, label) => {
    const box = el('input', { type: 'checkbox', checked: options[name] });
    box.addEventListener('change', () => {
      options[name] = box.checked;
      changed();
    });
    return el('label', {}, box, label);
  };
  const set = (label, ...boxes) => el('fieldset', {}, el('legend', {}, label), ...boxes);
  const section = el('select');
  section.addEventListener('change', () => run());
  const sectionLabel = el('label', {}, 'Section', section);
  const project = el('select', {}, el('option', { value: '' }, 'All projects'));
  project.addEventListener('change', () => run());
  const projectLabel = el('label', {}, 'Project', project);
  const reset = el('button', { type: 'button' }, 'Reset');
  const panel = el('div', { className: 'docs-search-options' });
  const advanced = el('details', {}, el('summary', {}, 'Advanced search'), panel);

  // A search over all projects reads an index, which knows words and not where on a page they are:
  // what to look in, whole words and the case are choices of the search inside one project.
  function fillOptions() {
    const scope = here ? [set('Search in', radio('scope', 'project', 'This project'), radio('scope', 'all', 'All projects'))] : [];
    if (everywhere()) {
      panel.replaceChildren(...scope, projectLabel, el('p', {}, 'Put a phrase in "quotes".'));
      return;
    }
    panel.replaceChildren(
      ...scope,
      set('Match', radio('match', 'all', 'All words'), radio('match', 'any', 'Any word'), radio('match', 'phrase', 'Exact phrase')),
      set('Look in', check('title', 'Titles'), check('heading', 'Headings'), check('text', 'Text'), check('code', 'Code')),
      check('whole', 'Whole words'),
      check('cased', 'Match case'),
      sectionLabel,
      reset,
      el('p', {}, 'Put a phrase in "quotes". Put a minus before a word to leave out what has it: guard -role.'),
    );
  }
  reset.addEventListener('click', () => {
    options = { ...DEFAULTS };
    section.value = '';
    project.value = '';
    fillOptions();
    changed();
  });
  fillOptions();

  const dialog = el('dialog', { className: 'docs-search' }, el('div', { className: 'docs-search-top' }, input, close), advanced, status, results);
  dialog.setAttribute('aria-label', 'Search the documentation');
  document.body.append(dialog);

  function changed() {
    save();
    run();
  }

  const WHAT = here ? 'Search the documentation' : 'Search all projects';
  input.placeholder = WHAT;
  input.setAttribute('aria-label', WHAT);
  dialog.setAttribute('aria-label', WHAT);

  /** Shows a search over all projects. False if the index could not be read. */
  async function runAll(mine) {
    if (!engine) status.textContent = 'Reading the index…';
    const query = input.value;
    let answer;
    try {
      answer = await searchAll(query, project.value);
    } catch {
      return false;
    }
    if (mine !== latest) return true;
    const was = project.value;
    project.replaceChildren(el('option', { value: '' }, 'All projects'), ...answer.names.map((name) => el('option', { value: name }, name)));
    project.value = answer.names.includes(was) ? was : '';
    results.replaceChildren(
      ...answer.shown.map((one) => {
        const link = el(
          'a',
          { href: one.url },
          el('small', {}, one.where),
          el('strong', {}, one.title),
          el('span', { className: 'text' }, excerpt(one.excerpt)),
        );
        link.addEventListener('click', () => dialog.close());
        return el('li', {}, link);
      }),
    );
    results.scrollTop = 0;
    choose(0);
    const count = !query.trim()
      ? 'Type to search all projects.'
      : answer.total > answer.pages
        ? `The first ${answer.pages} of ${answer.total} pages`
        : `${answer.total} ${answer.total === 1 ? 'page' : 'pages'}`;
    status.textContent = answer.missed ? `${count} · ${answer.missed} ${answer.missed === 1 ? 'project' : 'projects'} could not be read` : count;
    return true;
  }

  let latest = 0;
  let chosen = 0;
  function choose(to) {
    const all = results.querySelectorAll('a');
    if (!all.length) return;
    chosen = (to + all.length) % all.length;
    all.forEach((a, i) => a.classList.toggle('chosen', i === chosen));
    all[chosen].scrollIntoView({ block: 'nearest' });
  }

  async function run() {
    const mine = ++latest;
    // Without the index, all projects are read as one is: page by page.
    if (everywhere() && (await runAll(mine))) return;
    if (mine !== latest) return;
    const sites = everywhere() ? SITES : [here];
    sectionLabel.hidden = everywhere();
    if (!sites.every((site) => indexes.has(site.name))) status.textContent = 'Reading the documentation…';
    const built = await Promise.allSettled(sites.map(index));
    if (mine !== latest) return;
    const read = built.filter((b) => b.status === 'fulfilled').map((b) => b.value);
    const unread = built.length - read.length + read.reduce((sum, b) => sum + b.missed, 0);
    const all = read.flatMap((b) => b.parts);

    if (!everywhere()) {
      const groups = [...new Set(all.map((part) => part.group).filter(Boolean))];
      const was = section.value;
      section.replaceChildren(el('option', { value: '' }, 'All sections'), ...groups.map((g) => el('option', { value: g }, g)));
      section.value = groups.includes(was) ? was : '';
      sectionLabel.hidden = !groups.length;
    }

    // Over all projects the choices of one project's search are not shown, so they do not count.
    const chosenOptions = options;
    if (everywhere()) options = { ...DEFAULTS, scope: options.scope };
    try {
      show(all, unread);
    } finally {
      options = chosenOptions;
    }
  }

  function show(all, unread) {
    const query = input.value;
    const { found, terms } = search(all, query, everywhere() ? '' : section.value);
    const shown = found.slice(0, 40);
    results.replaceChildren(
      ...shown.map(({ part }) => {
        const where = [everywhere() ? part.site : '', part.group, part.heading ? part.title : '']
          .filter(Boolean)
          .join(' › ');
        const { field, text } = snippet(part, terms);
        const link = el(
          'a',
          { href: address(part, terms) },
          el('small', {}, where),
          el('strong', {}, marked(part.heading || part.title, terms)),
          el('span', { className: field }, marked(text, terms)),
        );
        link.addEventListener('click', () => dialog.close());
        return el('li', {}, link);
      }),
    );
    results.scrollTop = 0;
    choose(0);
    const count = !query.trim()
      ? everywhere()
        ? 'Type to search the documentation of all projects.'
        : `Type to search the ${here.name} documentation.`
      : found.length > shown.length
        ? `The first ${shown.length} of ${found.length} results`
        : `${found.length} ${found.length === 1 ? 'result' : 'results'}`;
    status.textContent = unread ? `${count} · ${unread} could not be read` : count;
  }

  let waiting;
  input.addEventListener('input', () => {
    clearTimeout(waiting);
    waiting = setTimeout(run, 120);
  });
  input.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowDown') choose(chosen + 1);
    else if (event.key === 'ArrowUp') choose(chosen - 1);
    else if (event.key === 'Enter') results.querySelectorAll('a')[chosen]?.click();
    else return;
    event.preventDefault();
  });
  close.addEventListener('click', () => dialog.close());
  // A click on the backdrop lands on the dialog itself.
  dialog.addEventListener('click', (event) => {
    if (event.target !== dialog) return;
    const box = dialog.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) dialog.close();
  });

  /** The colours the page shows, whatever its stylesheet calls them. */
  function colours() {
    let node = document.querySelector('main') ?? document.body;
    let background = 'Canvas';
    for (; node; node = node.parentElement) {
      const colour = getComputedStyle(node).backgroundColor;
      if (colour !== 'transparent' && colour !== 'rgba(0, 0, 0, 0)') {
        background = colour;
        break;
      }
    }
    dialog.style.setProperty('--ds-bg', background);
    dialog.style.setProperty('--ds-text', getComputedStyle(document.body).color);
    dialog.style.colorScheme = getComputedStyle(document.documentElement).colorScheme;
  }

  function open() {
    if (dialog.open) return;
    colours();
    dialog.showModal();
    input.focus();
    input.select();
    run();
  }

  const mac = /Mac|iP(hone|ad)/.test(navigator.platform);
  function opener() {
    const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    icon.setAttribute('viewBox', '0 0 24 24');
    icon.setAttribute('aria-hidden', 'true');
    icon.innerHTML = '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>';
    const button = el('button', { type: 'button', className: 'docs-search-open' }, icon, el('span', {}, 'Search'), el('kbd', {}, mac ? '⌘ K' : 'Ctrl K'));
    button.setAttribute('aria-label', 'Search the documentation');
    button.addEventListener('click', open);
    return button;
  }

  /** The button of a page that has no documentation navigation: in the header, before the theme's. */
  function headerOpener() {
    const icon = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    icon.setAttribute('viewBox', '0 0 24 24');
    icon.setAttribute('aria-hidden', 'true');
    icon.innerHTML = '<circle cx="11" cy="11" r="7"/><path d="m20 20-4-4"/>';
    const button = el('button', { type: 'button', className: 'theme-toggle site-search-open', title: `Search (${mac ? '⌘ K' : 'Ctrl K'})` }, icon);
    button.setAttribute('aria-label', 'Search all projects');
    button.addEventListener('click', open);
    return button;
  }

  // Above the navigation's first title. Where the navigation is hidden, on a narrow window, a second
  // button stands in. Project sites change pages without reloading and make their pages themselves,
  // so they keep empty places for the two buttons, and the buttons are put back when gone.
  function attach() {
    if (!dialog.isConnected) document.body.append(dialog);
    const current = findNav(document);
    const toggle = document.querySelector('.site-header .theme-toggle:not(.site-search-open)');
    const inHeader = document.querySelector('.site-search-open');
    if (!current) {
      if (toggle && !inHeader) toggle.before(headerOpener());
      return;
    }
    inHeader?.remove();
    let narrow = current.parentElement.querySelector(':scope > .docs-search-narrow');
    if (!narrow) {
      narrow = el('div', { className: 'docs-search-narrow' });
      current.parentElement.prepend(narrow);
    }
    for (const place of [current.querySelector(':scope > .docs-search-slot') ?? current, narrow]) {
      if (!place.querySelector('.docs-search-open')) place.prepend(opener());
    }
  }
  let pending;
  new MutationObserver(() => {
    pending ??= requestAnimationFrame(() => {
      pending = undefined;
      attach();
    });
  }).observe(document.body, { childList: true, subtree: true });
  // After the framework has taken over the page, so that it does not see nodes it did not make.
  if (document.readyState === 'complete') attach();
  else addEventListener('load', attach);

  // A project site's own pages, outside its documentation, have their own header and their own button
  // in it, which they mark with data-site-search: the page makes the button, and a click on it opens this.
  const ownButton = () => document.querySelector('[data-site-search]');
  addEventListener('click', (event) => {
    if (event.target.closest?.('[data-site-search]')) open();
  });

  addEventListener('keydown', (event) => {
    const typing = event.target.closest?.('input, textarea, select, [contenteditable]');
    if (((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') || (event.key === '/' && !typing)) {
      // A page of a project site outside its documentation has a search only if it has a button for it.
      if (here && !findNav(document) && !ownButton()) return;
      event.preventDefault();
      open();
    }
  });
})();
