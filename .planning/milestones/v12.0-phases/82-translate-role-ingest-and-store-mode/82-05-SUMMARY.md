---
phase: 82-translate-role-ingest-and-store-mode
plan: "05"
status: executed
completed: 2026-12-29
requirements-completed: [TRN-001, TRN-003, TRN-005, TRN-007]
---

# Ticket 252 (meeting language detection)

Commit `958c775` implements the ingest correction and offline tests. Commit `ff4cc32` records the [cached measurements](../../../docs/audit/translation.md). Commit `cca9927` updates the design, requirements and README. Revert these commits in reverse order to roll back.

The Spanish tracer reproduced an untranslated row before the fix. The focused suite passed all 122 checks. The 70-file runs stayed within both transcript limits. The restart sent 70 remaining utterances and printed `Translated 100 utterances, 20 left, 0 files left`.

The largest 40-piece error rates were 1.28% missed non-English and 1.27% English sent. The 12-piece Spanish minority case missed 14.21%. The cached model preserved all six tokens. Batches took 2.899 seconds versus 32.866 seconds for single sentences. All 200 replies matched. The four unrounded reference scores matched exactly.

- `HF_HUB_OFFLINE=1 uv run --offline pytest` passed with 4014 passed, five deselected and one expected failure.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 26 items.
