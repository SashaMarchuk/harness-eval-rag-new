---
phase: 52-ticket-137-short-segment-phrase-validation-and-replay
plan: "01"
status: complete
subsystem: enrichment
tags: [language, cache, replay]
requires: [phase-42, phase-50]
provides: [short-phrase-validation]
affects: [enrichment]
key-files:
  modified: [src/mnv/enrich.py, tests/test_enrich_publication.py, tests/test_enrich_cache.py]
requirements-completed: [ENR-002]
completed: 2026-12-25
---

# Phase 52 plan 01 — Segment language validation

The recorded provider reproduced seven failures on the ticket 121 candidate. Both live cases skipped correction. The failed retry returned success. All four seeded cache cases exhausted the recorded replies. Commit 78a7947 added the regression parameters.

The French dictionary gave the shared word “de” about 282 times the English frequency. The least frequent word masked that signal. Commit 258ba9e added a word comparison for short phrases when the detector favors another language and the competing dictionary covers every word.

The first focused run showed 17 current-key failures. The collision path retained the rejected prompt reply. A validated replacement now updates that key for a standalone segment when language alone caused rejection. The multi-segment and item-evidence paths retain shared entries.

## Execution evidence

All checks used UV_OFFLINE=1 and HF_HUB_OFFLINE=1. The recorded CLI provider and hash embedder ran locally.

- Task 1 passed all 18 cases in test_segment_language_correction.
- Task 2 passed 78 focused cases. The expanded selection with identical prompts passed 82. The assertions covered correction prompts, exact call counts, notes, cache contents and replay.
- Task 3 passed 173 enrichment tests and Ruff. The full offline suite passed 2,374 tests with five model cases deselected by default.
- The integration comparison against dc7898d included the ticket 121 candidate. The ticket delta from bc1de80 touched three files. The candidate test delta only added lines. Drive tests and stdio tools had no diff.

## Coordination

The execution used the assigned harness branch. Later sessions must follow the planning slot procedure in 52-01-PLAN.md and relay it to their successors. Keep implementation and tests outside the slot.

