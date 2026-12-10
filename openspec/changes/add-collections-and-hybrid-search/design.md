# Design: collections, windows and hybrid search

## Context
One CPU server, a small team, a corpus of thousands of meetings, not millions. Everything stays testable offline with the `hash` embedder, fake `classify` commands and synthetic fixtures.

## D1. One store per collection
Isolation is structural when each collection is its own DuckDB file: a query can read only files that were opened, while a shared store leaks as soon as one query forgets a `collection_id` filter (and per-request temporary views do not isolate, because base tables stay reachable by name). Backup or deletion is a file operation. Cost: a search over several collections fans out and merges by rank (reciprocal rank fusion), never by raw score. Duplicate links stay inside one collection, so no answer can reveal a meeting in another collection.

## D2. Concurrency: atomic swap, SQLite for shared state
DuckDB allows one read-write process or many read-only processes per file, never both (checked with duckdb 2.0.1: a second process cannot open a file that another process holds read-write, in either mode). A server that reads stores and a build that writes them would block each other. So a build writes `layers.duckdb.tmp` and moves it over the store with `os.replace`; readers open the store per request and keep reading the old file until they reopen. One build runs at a time, guarded by a lock file. Small shared state written while the server runs (the manifest, and the catalog of milestone 8) lives in SQLite with WAL mode, which allows one writer beside many readers.

## D3. Routing before any model
Ordered rules decide first (cheap, explainable, testable). Only files no rule decides are scored by the optional `classify` role, with a high threshold and a margin; everything else waits for a person. Held and excluded files are never embedded and never sent to any provider except that pre-score, which a team can leave off. Person decisions win over rules on every later build.

## D4. Duplicates
Two tools often transcribe the same meeting. Exact copies are found by a hash of normalized text; second transcriptions by the Jaccard similarity of word 3-shingles with a date and duration guard. Measured on synthetic text: replacing every 10th word gives about 0.54, every 7th about 0.40, 15 percent at random about 0.44. The link threshold 0.5 and the review band from 0.3 follow from that. Links never merge text; the primary is chosen by source priority.

## D5. Windows and segments
- Windows of 200 tokens from whole speaker turns: Chroma's chunking study (trychroma.com/research/evaluating-chunking) found about 200-token chunks best for precision; NVIDIA's study found 256-512 tokens best for factoid queries. Counting by turns and words makes text without punctuation work; CJK characters count one each so the budget holds for those scripts.
- A segment's vector is the mean of its window vectors, so no segment text longer than the embedder's input limit is ever sent.
- Segmentation keeps the existing similarity-dip rule but runs on windows, with limits in windows, so a three-hour meeting gets topic segments of minutes, not of a dozen lines.
- Context headers: Anthropic's Contextual Retrieval reports that adding a chunk-level context to the embedded and the BM25 text cut top-20 retrieval failures by 35% (embeddings) and 49% (with BM25). Without an LLM the header is built from metadata: meeting title, date and speakers. Milestone 8 adds generated segment titles.

## D6. Keyword search without an extension
DuckDB's full-text extension is not bundled with the Python package (`install_mode` is `REPOSITORY` in duckdb 2.0.1), so it needs a download, which fails offline and on the locked read-only connections of milestone 5. The project already has a BM25 implementation (`mnv.index`), so the store keeps a term table and scores BM25 at query time. Lower case and accent folding apply to index and query alike; no stemmer is used, and dense vectors cover inflection. Hybrid ranking is reciprocal rank fusion with k=60 (Cormack et al., 2009), no score weighting.
