---
phase: 50-ticket-127-enrichment-cache-replay-after-partial-rejection
plan: "01"
status: complete
subsystem: enrichment
tags: [cache, validation, replay]
requires: [phase-42]
provides: [prompt-cache-reuse-after-permanent-rejection]
affects: [enrichment]
tech-stack:
  added: []
  patterns: [recorded-provider-cli-regression]
key-files:
  created: []
  modified: [src/mnv/enrich_items.py, src/mnv/enrich.py, tests/test_enrich_cache.py]
key-decisions:
  - Keep transcript-dependent rejections scoped to the meeting.
requirements-completed: [ENR-005]
duration: 6 min
completed: 2026-12-25
actuals:
  tokens: 2430
  tasks: 2
  commits: 2
  plan_head_before: b564fc6f615424e0c7b2aadc92b78aaa2feadf3f
  plan_head_after: b91d3e83e9b613b904a52a33acd6db70b946ce80
---

# Phase 50 plan 01 — Enrichment cache replay after partial rejection

The validator identifies failures caused by malformed reply fields. Enrichment caches the accepted items under the rendered prompt when all rejections are permanent. Cached items still pass through validation against the current meeting. Existing cache entries retain their original scope.

## Execution evidence

- Commit `586016b` added the recorded-provider CLI regression. On the original implementation, `uv run pytest tests/test_enrich_cache.py::test_boundary_replay_after_permanent_item_rejection` failed at the dry-run assertion. It reported two calls and 256 input tokens.
- Commit `b91d3e8` changed the validation result and cache write. The same regression passed. The rebuilt store published the original decision ID and text. The provider log contained only the two initial calls.
- Running the focused regression and `test_filtered_segment_rechecks_after_other_segment_names_person` together passed both tests.
- `uv run pytest tests/test_enrich_*.py` passed all 91 enrichment tests.
- `uv run pytest` passed 2,228 tests. The default offline configuration deselected five model tests.
- `uv run ruff check .` passed.

## Deviations

None.

## Self-Check: PASSED

Both commits are present on the ticket branch. The focused regression checks every published item row before and after replay.

## Corrective execution for ENR-005 (cache and limits)

The two-meeting regression reproduced the collision before the fix. Preview planned two calls and 255 input tokens. The shared write had replaced the first meeting's commitment. Enrichment now keeps the filtered note under the meeting key as well when all drops are permanent. Lookup and validation remain unchanged.

- The collision, boundary edit and cross-segment person tests passed all six cases. The collision fixture kept three initial calls and both speakers under a zero-call budget.
- `uv sync --locked` passed. `uv run pytest tests/test_enrich_*.py` passed 95 tests.
- `uv run pytest` passed 2,232 tests with five model tests deselected. `uv run ruff check .` passed.

## Corrective execution after revision replay failures

The recorded-provider tests in `24605f3` (revision restores) reproduced both failures. Restoring the middle revision planned two calls and 256 input tokens. Restoring the first revision published “Proceed” in place of “Check release”.

Commit `c36c1f0` (cache lookup and storage) keeps a transcript-specific copy of each new alternate reply. Lookup checks the transcript and original shared reply before the meeting fallback. All candidates still undergo current transcript validation. No migration is needed.

- `uv run pytest tests/test_enrich_cache.py -k restore_partial_reply --tb=short -q` failed both cases before the fix.
- `uv run pytest tests/test_enrich_cache.py::test_restore_partial_reply_after_boundary_edits tests/test_enrich_cache.py::test_boundary_replay_after_permanent_item_rejection` passed all six cases. Both restores preserved item IDs, speakers and text with zero planned calls and unchanged provider logs.
- `uv sync --locked` and `uv run ruff check .` passed.
- `uv run pytest tests/test_enrich_*.py` passed 100 tests.
- `uv run pytest` passed 2,237 tests with five model tests deselected.
