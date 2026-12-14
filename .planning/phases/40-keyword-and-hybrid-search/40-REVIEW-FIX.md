---
phase: 40-keyword-and-hybrid-search
fixed_at: 2026-12-14T17:37:34Z
review_path: .planning/phases/40-keyword-and-hybrid-search/40-REVIEW.md
iteration: 3
findings_in_scope: 19
fixed: 13
skipped: 6
open: 0
status: all_fixed
---

# Phase 40: Code Review Fix Report

**Iteration:** 3 (`--fix --auto`). The first review (8 findings) is committed in 1adc3aa. The second review (4 findings) left WR-01 open for an operator decision. The operator chose option A (ticket 100, Decisions). The third review (7 findings) checks that fix and is the current `40-REVIEW.md`. This report covers all 19.

## First review (1adc3aa)

| ID | Disposition | Commit | Note |
|----|-------------|--------|------|
| CR-01 | fixed | b95deb9 | By default, a configured collection with no store is skipped. A named `--collection` with no store is still an error. This fix caused re-review WR-01. |
| WR-01 | fixed | 981ecdc, 53d2f95 | Every store is opened and checked first. Then every embedder is loaded and checked. Only then is the query embedded. |
| IN-01 | fixed | 25a1d4b | The hint is now "add collections to the configuration or pass --store DIR". |
| IN-02 | declined | — | The spec defines no behaviour for `--index-dir` together with `--store`. A new usage error is new behaviour, outside this ticket. |
| IN-03 | declined | — | Operator decision OQ-4 requires an exact name match. The value is not trimmed. |
| IN-04 | fixed | 25a1d4b | The label uses `os.path.abspath`, so a symlink keeps its own name (OQ-2). Test added. |
| IN-05 | declined | — | A harmless defensive guard with no effect on behaviour. |
| IN-06 | fixed | 25a1d4b | The README table test loops over `DUPLICATE_KEYS`. |

## Second review (committed before 14fd928)

| ID | Disposition | Commit | Note |
|----|-------------|--------|------|
| WR-01 | fixed | 14fd928 | Operator decision, option A. `mnv build` writes an empty store for a configured collection with no meetings. Default `mnv find` and `mnv show` no longer skip a missing store: one error line names the collection and says to run `mnv build`, exit 1. `mnv show` opens every store before it searches. Tests that pinned phase 39 "resolution 8" (no store for an empty collection) now pin the empty store. |
| IN-01 | fixed | 53d2f95 | Every embedder is loaded and checked before any store embeds the query. The new test fails without the fix. |
| IN-02 | fixed (by WR-01) | 14fd928 | Every collection now has a store after a full build, so `mnv find` with only empty collections exits 0 with no results. `test_empty_collection_store` pins a search over only the empty store. |
| IN-03 | fixed | 53d2f95 | The two long lines are wrapped. The stale "resolved path" comment and the extra blank lines are fixed. |

## Third review (current 40-REVIEW.md)

| ID | Disposition | Commit | Note |
|----|-------------|--------|------|
| WR-01 | fixed | 56c65e5 | The `no meetings` and `saved:` lines are added only after the empty store is written. `test_failed_empty_store_write_adds_no_line` fails without the fix. |
| WR-02 | fixed | 56c65e5 | `test_empty_store_loads_no_local_model` (model2vec constructor raises) and `test_empty_store_with_remote_embedder_probes_once` (one probe, none on the next build). A mutation back to `embedders.get(None)` makes the local test fail. |
| IN-01 | declined | — | Optional per the reviewer. A remote store needs its width, which only the probe gives, so option A requires the probe. A repeated failed probe and error lines without a collection name happen the same way for collections with meetings; that error wording is older than this change and outside this ticket. |
| IN-02 | fixed | 56c65e5 | The `resolve_stores` docstring now says "a full `mnv build`". The behaviour after `--collection` follows D-17 and the error hint is correct. |
| IN-03 | declined | — | Optional per the reviewer. Results are correct, and the embedder check before embedding (second-review WR-01) must stay, so the model loads anyway. Skipping only the query embed for an empty store is an optimisation outside this ticket. |
| IN-04 | declined | — | Optional per the reviewer. An empty store is a store, so the STO-002 identity check applies to it; that follows from option A. The mismatch message without a path is older than this change; naming the store is a separate improvement for a new ticket. |
| IN-05 | fixed | 56c65e5 | The `tests/test_build_lifecycle.py` docstring now says resolution 8 is replaced by option A. |

## Checks

- `uv run pytest`: 2074 passed, 5 deselected (the real-model tests).
- `uv run ruff check .`: all checks passed.
