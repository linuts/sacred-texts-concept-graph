# TODO: Database-Backed Web App Migration

Move the 3D Sacred Texts Concept Graph out of the single-file 950 KB static Page (`ui/SacredTextsConceptGraph.canvas.tsx`) into a full web app backed directly by `sacred_graph.db` so every passage, surrounding chapter, bridge, and organic pair is live and untruncated.

## 1. Read-Only API over `sacred_graph.db`
- [ ] Add a lightweight read-only backend (FastAPI + SQLite in read-only mode) querying `sacred_graph.db` (189,052 passages, FTS5 index, 10,362 `organic_pairs`, 1,326+ book bridges).
- [ ] `GET /api/graph` — Serve the lightweight 3D graph payload (42 traditions, 227 books, 89 themes, book coordinates, and full bridge/score-distribution data) so initial load stays instant.
- [ ] `GET /api/search?q=...&traditions=...&limit=...` — Run live SQLite FTS5 full-corpus search across all 189,052 passages and return per-book hit counts + top matching passages.
- [ ] `GET /api/context?passage_id=...&window=10` — Return the full, untruncated passage plus configurable surrounding verses (and a `full_section=true` option to load the entire chapter/section).
- [ ] `GET /api/pair?a=...&b=...` — Return all computed parallel/diverging matches (`organic_pairs`) and full quotes for any two selected books.
- [ ] `GET /api/book/:id` — Return full untruncated sample/theme passages and related book rankings for the selected book.

## 2. Standalone React Frontend
- [ ] Scaffold a Vite + React + TypeScript frontend in the repo (e.g., `web/`) reusing `ui/SacredTextsConceptGraph.canvas.tsx`.
- [ ] Preserve all existing UI features:
  - 3D force/similarity canvas, golden parallel/diverging connectors, and `Arrange by` modes
  - Auto score-distribution curve and single-tradition automatic defaults
  - Floating corner PiP mini-graph on scroll with locked container height
  - Tradition hover/long-press highlight and clamped in-graph tooltips
  - Alias crossover popovers, collapsible search results list, and responsive mobile/tablet/desktop layout

## 3. Wire Live Data & Full-Section Reading
- [ ] Replace embedded `DATA.X` / `POOL` snippets with on-demand API fetches for search, book inspection, and **Bridges & passages**.
- [ ] Upgrade **Show context** to load full untruncated surrounding verses by default with a **Load more / Full chapter** control.
- [ ] Remove the 950 KB payload trimming constraints from the UI and expose all 10,362 organic pairs and complete book-to-book bridges.

## 4. Verification & Deployment
- [ ] Verify desktop and mobile layouts, FTS5 search latency, full-chapter context expansion, and mini-graph scroll behavior against the live database.
- [ ] Deploy the frontend + API + `sacred_graph.db` (e.g., on Grok Build or a host with persistent SQLite storage).
- [ ] Update `README.md` with local run instructions (`api/` + `web/`) and the live deployed app URL.
