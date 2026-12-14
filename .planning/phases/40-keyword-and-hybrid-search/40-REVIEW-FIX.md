---
phase: 40-keyword-and-hybrid-search
fixed_at: 2026-12-14T17:30:00Z
review_path: .planning/phases/40-keyword-and-hybrid-search/40-REVIEW.md
iteration: 2
findings_in_scope: 12
fixed: 7
skipped: 4
open: 1
status: partial
---

# Phase 40: Code Review Fix Report

**Iteration:** 2 (`--fix --auto`). The first review (8 findings) is committed in 1adc3aa. The re-review after the fixes (4 findings) is the current `40-REVIEW.md`. This report covers all 12.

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

## Re-review (current 40-REVIEW.md)

| ID | Disposition | Commit | Note |
|----|-------------|--------|------|
| WR-01 | **open** | — | The default skip cannot tell an empty collection from one that was never built or whose store was deleted. Either fix adds a contract that no source defines, so a person must decide (see below). |
| IN-01 | fixed | 53d2f95 | Every embedder is loaded and checked before any store embeds the query. The new test fails without the fix. |
| IN-02 | declined (tied to WR-01) | — | This is the same open question: what `mnv find` does when no configured collection has a store. It is settled by the WR-01 decision. |
| IN-03 | fixed | 53d2f95 | The two long lines are wrapped. The stale "resolved path" comment and the extra blank lines are fixed. |

## Open question (WR-01)

40-CONTEXT expects a collection whose store is not built to give one error line and exit 1. `mnv build` writes no store for a collection with no meetings, so that error broke default `mnv find` and `mnv show` after a successful build (CR-01). The manifest's routing table cannot tell the two cases apart, because a newly synced file has no routing row until it is routed.

- **Option A (reviewer's preference):** `mnv build` writes an empty store for a collection with no meetings, and a missing store is an error again. This changes `src/mnv/build.py` (ticket 99 code) and four tests that expect `<name>: no meetings`.
- **Option B:** keep the skip, print one standard-error line per skipped collection, and exit 0.

## Checks

- `uv run pytest`: 2068 passed, 5 deselected (the real-model tests).
- `uv run ruff check .`: all checks passed.
