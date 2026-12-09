# Add collections, turn windows and hybrid search (milestone 7)

## Why
A team keeps unrelated meetings apart, records the same meeting twice, holds meetings of an hour or more, and speaks more than one language. Milestone 6 brings the transcripts in; this milestone decides where each one belongs and indexes it so both exact words and meaning find it.

## What changes
- Collections: ordered routing rules, an optional `classify` pre-score, a review queue that also acts as a privacy gate, duplicate recordings linked inside a collection, and one self-contained store per collection built by `mnv build` with an atomic swap (COL-001 to COL-006).
- Store format 2: windows, nullable times, metadata, a keyword table; the embedder check also covers prefixes and queries (STO-001, STO-002, LAY-001, LAY-003 modified).
- Turn windows of a fixed token budget with context headers, and topic segments over windows (LAY-004 to LAY-006; LAY-002 removed).
- Keyword search for any alphabetic script with the project's own BM25, hybrid ranking by reciprocal rank fusion, `mnv find` and `mnv show` (SEM-002 to SEM-005).

## Impact
- New modules under `src/mnv/` and new tests. No new runtime dependency.
- New commands `mnv build`, `mnv route`, `mnv review`, `mnv find`, `mnv show`. `mnv ingest <path> --store DIR` keeps working for one store; stores move to format 2 and must be rebuilt.
- The milestone 5 MCP server works on any one store built with `hash` or `model2vec`; its tools are revised in milestone 8.
- `mnv semantic` keeps its layers; windows are searched with `mnv find` (SEM-001 modified). Titles and dates come from the readers (LAY-003 modified).

## Non-goals
- No LLM summaries or extraction, users, keys or network server (milestone 8).
- No keyword segmentation for Chinese, Japanese or Korean: those scripts are searched by meaning, and counted one token per character for window budgets.
- No approximate vector index: exact dot products are fast enough for a small team's corpus.
