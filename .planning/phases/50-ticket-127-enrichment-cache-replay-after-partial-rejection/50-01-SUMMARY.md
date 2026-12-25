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
