# Notes: search, AI-readable docs (started 2026-12-31)

Goal: the plan "Search, AI-readable docs and chatbot plan for pavlovt.github.io". Phase 1 (llms.txt and
Markdown docs) and Phase 2 (Pagefind site-wide search) are being built. Phase 3 (chatbot) is gated: decide
about April 2027, and recheck the model price then.

## Decisions

- Pages: pavlovt.github.io, brace-auth and novel-review move from the legacy branch build to an Actions
  workflow (Todor agreed, 2026-12-31). The search index is built there, never committed.
- Generated pages (Hino, re-runes, torioki) are changed in each project's `scripts/website.mjs`, not here.
- Every docs page has `<link rel="alternate" type="text/markdown">` to its `.md` copy and
  `<link rel="describedby">` to its project's llms.txt. The copy of `/x/page/` is `/x/page.md`.
- brace-cms and braceml keep their reference sheet in llms.txt and get the page index appended.
- The search button is added by a shared script loaded from `theme.js`, not by editing every header.
- The CCDV-F Handbook's chapters are pages of the site since 0.5.0, written by `website.py` in its repository
  (`python website.py <this folder>`); each of its five books is a site of its own in `SITES` of search.js.
  Compiled Books still has a landing page only.
- This file must not be published: leave it out of the Pages artifact.

## Next step

Phases 1 and 2 are live and checked (2026-12-31). Compared on 20 queries in Hino's docs: the same first
page for 14; Pagefind ranks better for plain words (`inject()`, `websocket`, `queue retry`), search.js is
exact for code (`$state`: 5 results against 23 pages that only have "state"; `onError`: 3 against 8).
Recommendation, for Todor to decide: keep search.js inside a project and Pagefind for all projects.
The pages of braceml, brace-cms and qa-gard outside their documentation have their own search button, marked
data-site-search, which search.js opens (0.4.1). Phase 3 waits for its gate.
