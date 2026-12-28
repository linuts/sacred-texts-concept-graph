# TODO: Database-Backed Web App Migration

Move the 3D Sacred Texts Concept Graph out of the single-file 950 KB static Page (`ui/SacredTextsConceptGraph.canvas.tsx`) into a full web app backed directly by `sacred_graph.db` so every passage, surrounding chapter, bridge, and organic pair is live and untruncated while keeping the browser fast and memory-light.

## 1. Read-Only API over `sacred_graph.db`
- [ ] Add a lightweight read-only backend (FastAPI + SQLite in read-only mode) querying `sacred_graph.db` (189,052 passages, FTS5 index, 10,362 `organic_pairs`, 1,326+ book bridges).
- [ ] Keep `aliases.json` (64 KB) as the editable per-tradition source file in Git, and load it at server startup (or sync into an `aliases` table during the pipeline build) for fast server-side lookups.
- [ ] `GET /api/graph` — Serve only the lightweight 3D graph skeleton (~150 KB: 42 traditions, 227 books, 89 themes, book coordinates, and bridge/score-distribution data) with zero passage text so initial load is faster than the 950 KB static Page.
- [ ] `GET /api/search?q=...&traditions=...&aliases=true|false&offset=0&limit=30` — Run live SQLite FTS5 full-corpus search across all 189,052 passages, optionally expanding queries through `aliases.json`. Return all matching book IDs + hit counts (for instant 3D graph highlighting) plus only the requested page of passage results.
- [ ] `GET /api/context?passage_id=...&window=10&full_section=false` — Return the full, untruncated passage plus configurable surrounding verses, with a `full_section=true` option to load the entire chapter/section on demand.
- [ ] `GET /api/pair?a=...&b=...&offset=0&limit=30` — Return computed parallel/diverging matches (`organic_pairs`) and full quotes for any two selected books (paginated).
- [ ] `GET /api/book/:id` — Return full untruncated sample/theme passages, chapter index, and related book rankings for the selected book.
- [ ] `GET /api/passage/:id/similar` — On-demand "find similar passages" lookup for any of the 189,052 verses across all other traditions.
- [ ] `GET /api/export?...` — Stream filtered search results, book passages, or pair comparisons as CSV or JSON.

## 2. Standalone React Frontend
- [ ] Scaffold a Vite + React + TypeScript frontend in the repo (`web/`) reusing `ui/SacredTextsConceptGraph.canvas.tsx`.
- [ ] Preserve all existing UI features:
  - 3D force/similarity canvas, golden parallel/diverging connectors, and `Arrange by` modes
  - Auto score-distribution curve and single-tradition automatic defaults
  - Floating corner PiP mini-graph on scroll with locked container height
  - Tradition hover/long-press highlight and clamped in-graph tooltips
  - Alias crossover popovers, collapsible search results list, and responsive mobile/tablet/desktop layout
- [ ] Add full book/chapter reader navigation from any passage plus shareable deep-link URLs (`?book=...&ref=...`, `?pair=...`, `?q=...`).

## 3. On-Demand Loading & Unloading (Memory & Speed Discipline)
- [ ] **Graph-only boot:** Never bundle passage text in the initial JS payload; fetch only what the active view needs.
- [ ] **Selection-scoped fetching:** Fetch passages, chapters, and pair matches only for the currently selected book, pair, or expanded context drawer.
- [ ] **Search pagination & cancellation:** Debounce search input, cancel in-flight requests with `AbortController` when the query changes, fetch only one page (~25–30 snippets) at a time while highlighting all matching books on the 3D graph, and replace/clear previous results immediately.
- [ ] **Unload unselected data:** Drop old passage, chapter, pair, and search payloads from React state when switching selections, closing context, or clearing search (keep at most a small bounded LRU cache of recent views so back-clicks stay instant without memory growth).
- [ ] **Full-section reading:** Upgrade **Show context** to load full untruncated surrounding verses by default with **Load more verses** and **Read full chapter** controls.

## 4. Verification & Deployment
- [ ] Verify desktop and mobile layouts, FTS5 search latency, alias-expanded search, pagination/unloading, full-chapter expansion, and mini-graph scroll behavior against the live database.
- [ ] Deploy the frontend + API + `sacred_graph.db` (e.g., on Grok Build or a host with persistent SQLite storage).
- [ ] Update `README.md` with local run instructions (`api/` + `web/`) and the live deployed app URL.
