---
phase: 50-ticket-127-enrichment-cache-replay-after-partial-rejection
fixed_at: 2026-12-25T10:23:48Z
review_path: .planning/phases/50-ticket-127-enrichment-cache-replay-after-partial-rejection/50-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 50 code review fix report

Both findings affected cache replay after a transcript edit that preserved the rendered prompt.

## Fixed issues

### CR-01 — Nonpositive utterance positions prevent cache reuse

**Status:** fixed and independently reviewed
**Commit:** `e57d3df`
**Files modified:** `src/mnv/enrich_items.py`, `tests/test_enrich_cache.py`

The validator permanently rejects ranges starting below position one. The regression uses a range from zero through one and verifies replay of the valid sibling decision.

### CR-02 — Transcript checks can conceal permanently missing fields

**Status:** fixed and independently reviewed
**Commit:** `9e223f7`
**Files modified:** `src/mnv/enrich_items.py`, `tests/test_enrich_cache.py`

The validator checks required and optional fields before consulting the transcript. When both checks would fail, it reports the invalid field first. Regressions cover a decision missing text at position 999 and a commitment with an absent person and an invalid due phrase.

## Verification

Tests ran offline in the isolated review worktree with its source on `PYTHONPATH` and the ticket checkout's Python environment. Before the fixes, all three new cases reported two planned calls and 256 input tokens. After the fixes, all four replay cases reported zero calls and zero input tokens, then published the original decision under the zero-call budget.

`python -m pytest -q tests/test_enrich_cache.py tests/test_enrich_items.py` passed all 37 tests. Python compilation and Ruff passed for both changed files.
