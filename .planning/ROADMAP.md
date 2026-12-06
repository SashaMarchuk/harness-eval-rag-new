# Roadmap: Mini MN Vectorization

## Overview

Milestone v1.0 builds the search core: CI, transcript ingestion and chunking, a BM25 index and a command-line search with citations. Phases are added per ticket.

## Milestones

- 🚧 **v1.0 Search core** (in progress)

## Phases

### 🚧 v1.0 Search core

### Phase 1: CI: ruff and pytest in GitHub Actions (ticket 1, CI-001)

**Goal:** CI-001 (Lint and tests on every push and pull request) holds in GitHub Actions — see openspec/changes/add-search-core/specs/ci/spec.md
**Requirements**: CI-001
**Depends on:** Nothing
**Plans:** 1/1 plans executed

Plans:
- [x] 01-01-PLAN.md — GitHub Actions workflow `CI` (ruff + pytest) with standard-library workflow-shape tests, local negative proofs and live-check hand-off

### Phase 2: Read .txt transcripts (ticket 2, ING-001)

**Goal:** Read the plain-text transcripts in data/ into utterances with speaker, start seconds and text (ING-001)
**Requirements**: ING-001
**Depends on:** Nothing
**Plans:** 1/1 plans executed

Plans:
- [x] 02-01-PLAN.md — Parse data/*.txt into utterances in src/mnv/ingest.py (tracer read_txt_dir → read_txt → parse_txt, then line rules, then directory and encoding rules), with 18 tests after the code-review fixes

### Phase 3: Chunking (ticket #4, ING-003)

**Goal:** Group utterances of one meeting into chunks that keep meeting id, speakers and start time (ticket #4)
**Requirements**: ING-003
**Depends on:** Nothing
**Plans:** 1/1 plans executed

Plans:
- [x] 03-01-PLAN.md — Chunker `src/mnv/chunking.py` with ING-003 tests: tracer, grouping/metadata rules (A1-A6), weekly-sync check if the .txt reader is already on this branch (A7)

### Phase 7: Read .vtt transcripts (ticket 3, ING-002)

**Goal:** ING-002 (Read WebVTT transcripts) holds — see openspec/changes/add-search-core/specs/ingest/spec.md
**Requirements**: ING-002
**Depends on:** Phase 2 (ING-001 .txt reader and the Utterance/Transcript types in src/mnv/ingest.py)
**Plans:** 1/1 plans executed

Plans:
- [x] 07-01-PLAN.md — WebVTT reader `parse_vtt` / `read_vtt` in src/mnv/ingest.py with tests/test_ingest_vtt.py: tracer on the real sample (ticket checks 1, 2, 3, 5 and the spec scenario), then WebVTT rules A1-A6 and edge cases, then crafted-input timing, encoding and the phase gate (check 4)

### Phase 8: BM25 index and mnv index command (ticket #5, IDX-001)

**Goal:** IDX-001 (Build and save a BM25 index) holds — see openspec/changes/add-search-core/specs/index/spec.md
**Requirements**: IDX-001
**Depends on:** Phase 2 (ING-001), Phase 3 (ING-003), Phase 7 (ING-002 WebVTT reader, ticket #3, merged to main in PR #13)
**Plans:** 3/3 plans executed

Plans:
**Wave 1**
- [x] 08-01-PLAN.md — D-01 gate (ING-002 reader on this branch, else blocked), then tracer: `src/mnv/index.py` + `src/mnv/cli.py`, `main(["index", "data"])` saves index/index.json with 3 meetings / 4 chunks

**Wave 2** *(blocked on Wave 1 completion)*
- [x] 08-02-PLAN.md — Hand-computed BM25 statistics, tokenizer and file selection (checks 2, 6), then byte-identical, hash-seed, rebuild and listing-order determinism (checks 3, 4, 5)

**Wave 3** *(blocked on Wave 2 completion)*
- [x] 08-03-PLAN.md — Clear errors and safe overwrite (discretion), then the human-gated `pyproject.toml` `[project.scripts] mnv` entry with console-script tests (D-09)

**Cross-cutting constraints:** <!-- gsd:generated -->
- uv run pytest and uv run ruff check . exit 0, and `test ! -e index` succeeds at the repository root afterwards

### Phase 9: Chunking: skip utterances with empty text (ticket 7, ING-003)

**Goal:** Chunking skips utterances whose text is empty or only whitespace, and the ING-003 scenario test runs on data/2026-11-03-weekly-sync.txt with the real .txt reader (ticket 7) — see openspec/changes/add-search-core/specs/ingest/spec.md
**Requirements**: ING-003
**Depends on:** Phase 3
**Plans:** 1/1 plans executed

Plans:
- [x] 09-01-PLAN.md — Skip empty/whitespace-only utterances in `chunk_utterances` (tracer, then blank-position/whitespace/boundary tests) and add `test_weekly_sync_is_chunked` on the real .txt reader (ticket 7 AC1-AC3)

### Phase 10: Command-line search with citations (ticket 6, SRCH-001)

**Goal:** SRCH-001 (Command-line search with citations) holds — see openspec/changes/add-search-core/specs/search/spec.md
**Requirements**: SRCH-001
**Depends on:** Phase 8 (IDX-001 BM25 index and `mnv index`, ticket #5), which needs Phases 2, 3, 7 and 9
**Plans:** 1/1 plans executed

Plans:
- [x] 10-01-PLAN.md — Tracer: `mnv search "database connections outage"` cites 2026-11-17-incident-retro first (in process and through the console script), with one `mnv: error:` line and exit 1 for a missing, unreadable or not-JSON index; then hand-computed BM25 ranking (Lucene idf, chunk-index tie-break, at most 5 results), citation layout, the `no matches found` message with exit 0, and the phase gate (156 tests, ruff, no repo-root index/). Extra index and output hardening is listed for a follow-up ticket

### Phase 11: Search output: strip terminal control characters (ticket 16, SRCH-001)

**Goal:** `mnv search` prints no C0/C1 control characters from transcripts in the snippet, speaker and meeting id; nothing else in SRCH-001 changes (ticket 16, follow-up from ticket 6 review IN-02) — see openspec/changes/add-search-core/specs/search/spec.md
**Requirements**: SRCH-001
**Depends on:** Phase 10 (SRCH-001 `mnv search`, ticket 6, branch harness/20261205-234912-2136b5/t6, not yet on main)
**Plans:** 1/1 plans executed

Plans:
- [x] 11-01-PLAN.md — Gate (ticket 6 search code on this branch, else blocked; no merge or copy), then tracer: one new test `test_search_output_has_no_control_characters` (ESC/BEL/DEL/C1 in file name, speaker and text) and `strip_control_chars` (each C0/DEL/C1 character becomes one space) used only in `format_hit`; then full-suite regression check (N + 1 passed, ruff clean, no repo-root index/)
