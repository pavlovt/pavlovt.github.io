// "On this page" for the documentation of every project: the subtitles of the page in a column on its
// right, which stays in view while the page scrolls. The list is made in the browser from the page's own
// headings, so no page generator has to know about it. search.js loads it; docs.css has its looks and
// keeps its column free, and hides it where the window is too narrow for a third column.
(() => {
  if (window.docsToc) return;
  window.docsToc = true;

  const TITLES = { bg: 'На тази страница' };

  let toc; // the column
  let shown = ''; // what the list was made from
  let entries = []; // [{ heading, link }]
  let chosen; // { entry, since, at }: the entry that was clicked, when, and where the page was then

  const textOf = (heading) => heading.textContent.replace(/\s+/g, ' ').trim().replace(/\s*#$/, '');

  /** The page's h2, or its h3 when it has no h2. */
  function headings(main) {
    for (const tag of ['h2', 'h3']) {
      const found = [...main.querySelectorAll(tag)].filter((heading) => !heading.closest('nav, dialog') && textOf(heading));
      if (found.length) return found;
    }
    return [];
  }

  /** A link needs a target: a heading without an id gets one from its text. */
  function identify(found) {
    let named = false;
    for (const heading of found) {
      if (heading.id) continue;
      const base = textOf(heading).toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '') || 'part';
      let id = base;
      for (let n = 1; document.getElementById(id); n++) id = `${base}-${n}`;
      heading.id = id;
      if (hash() === id) named = heading;
    }
    // the browser looked for the address's target before it had its id
    if (named) named.scrollIntoView();
  }

  function hash() {
    try {
      return decodeURIComponent(location.hash.slice(1));
    } catch {
      return '';
    }
  }

  function build() {
    const wrap = document.querySelector('.wrap.docs');
    const main = wrap?.querySelector('main');
    const found = main ? headings(main) : [];
    if (!found.length) {
      toc?.remove();
      shown = '';
      entries = [];
      return;
    }
    identify(found);
    const now = JSON.stringify([document.documentElement.lang, location.pathname, found.map((heading) => [heading.id, textOf(heading)])]);
    if (now === shown && toc.parentElement === wrap && entries.every(({ heading }) => heading.isConnected)) return;
    shown = now;
    chosen = undefined;

    toc ??= document.createElement('nav');
    toc.className = 'docs-toc';
    toc.setAttribute('aria-labelledby', 'docs-toc-title');
    const title = document.createElement('p');
    title.id = 'docs-toc-title';
    title.textContent = TITLES[document.documentElement.lang] ?? 'On this page';
    const list = document.createElement('ul');
    entries = found.map((heading) => {
      const link = document.createElement('a');
      link.href = `#${encodeURIComponent(heading.id)}`;
      link.textContent = textOf(heading);
      const item = document.createElement('li');
      item.append(link);
      list.append(item);
      const entry = { heading, link };
      link.addEventListener('click', () => {
        chosen = { entry, since: performance.now(), at: scrollY };
        marking();
      });
      return entry;
    });
    toc.replaceChildren(title, list);
    toc.scrollTop = 0;
    if (toc.parentElement !== wrap) wrap.append(toc);
    mark();
  }

  /** Marks the part that is being read: the last one whose title is above the upper part of the window. */
  function mark() {
    if (!entries.length) return;
    // A clicked part stays marked until the page is scrolled away from it: a short part, or one near the
    // end that cannot reach the top, would otherwise lose the mark to its neighbour. The page needs a
    // moment to get there, as a framework may do the scrolling itself.
    if (chosen && performance.now() - chosen.since < 400) chosen.at = scrollY;
    if (chosen && Math.abs(scrollY - chosen.at) > 2) chosen = undefined;
    const line = Math.min(innerHeight * 0.25, 160);
    const end = document.documentElement.scrollHeight - innerHeight;
    const current =
      chosen?.entry ??
      (end > 0 && scrollY >= end - 2
        ? entries.at(-1)
        : entries.findLast(({ heading }) => heading.getBoundingClientRect().top <= line));
    for (const entry of entries) {
      if (entry !== current) entry.link.removeAttribute('aria-current');
      else if (!entry.link.hasAttribute('aria-current')) {
        entry.link.setAttribute('aria-current', 'location');
        reveal(entry.link);
      }
    }
  }

  /** Scrolls a list longer than the window, and only the list, to a link in it. */
  function reveal(link) {
    const box = toc.getBoundingClientRect();
    const at = link.getBoundingClientRect();
    if (at.top < box.top + 40 || at.bottom > box.bottom - 40) toc.scrollTop += at.top - box.top - box.height / 2;
  }

  const once = (run) => {
    let pending;
    return () => {
      pending ??= requestAnimationFrame(() => {
        pending = undefined;
        run();
      });
    };
  };
  const marking = once(mark);
  addEventListener('scroll', marking, { passive: true });
  addEventListener('resize', marking);

  // Project sites change pages without reloading, so the list is made again when the page has changed.
  // It starts after the framework has taken over the page, so that it does not see nodes it did not make.
  const start = () => {
    build();
    new MutationObserver(once(build)).observe(document.body, { childList: true, subtree: true });
  };
  if (document.readyState === 'complete') start();
  else addEventListener('load', start);
})();
