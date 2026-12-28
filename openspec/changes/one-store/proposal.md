# One store, one way in (milestone 15)

## Why
The tool keeps two stores. `mnv index` and `mnv search` use a keyword file; `mnv ingest` and `mnv find` use the DuckDB store. The web page and its API read only the keyword file, so people who use the page get neither hybrid ranking, nor other formats than text and WebVTT, nor translation. The store sits in the current folder, so the same question finds nothing from another folder. A user cannot delete one meeting, and changing the embedder means deleting the store and keeping every source file.

## What changes
- The page, the API, `mnv index` and `mnv search` use the one DuckDB store (API-001, IDX-001, SRCH-001 modified).
- `mnv ingest` reads several paths and subfolders (STO-001 modified), into a per-user data folder unless a project store or a configuration says otherwise (STO-003).
- `mnv remove` deletes a meeting so that no text of it is left in the tool's files (STO-004).
- `mnv rebuild` changes the embedder or format in place (STO-005, STO-002 modified).
- A result cites the utterance that matches, not the first one of its window (SEM-006).
- CI proves a clean install on Linux, macOS and Windows (CI-002).

## Impact
- `cli.py`, `api.py`, `demo.py`, the store modules, CI workflows, README.
- Existing `index/layers.duckdb` stores keep working where they are. Existing `index.json` files are ignored; the user runs `mnv ingest` once.

## Non-goals
- No external database, no sync between machines, no change to the order of results.
