---
phase: 80-translator-choice
plan: "02"
status: complete
subsystem: translation
requires: [80-01]
provides: [local translator pin, measured results, comparison audit]
requirements-completed: [TRN-002]
completed: 2026-12-28
plan_head_before: 266acc3
plan_head_after: f76161f
commits: 4
---

# Phase 80 Plan 02 — Local translator choice

The [audit](../../../docs/audit/translation.md) records the measurements, source licenses and repeat. The local pin points to the only eligible model. Its mean chrF was 63.5265 and it preserved 26 of 27 tokens. The translation role remains in phase 82.

## Execution

- `915c627` recorded three model runs.
- `4e0e906` added the pin, audit and configuration table.
- `15bd86b` checked the decision and token counts independently.
- `f76161f` recorded repeat evidence. All stable fields matched.

## Verification

- `uv run python bench/translation.py` and the isolated repeat both succeeded.
- `uv run --offline pytest tests/test_translation_choice.py tests/test_config_docs.py` passed all 19 tests.
- `uv run ruff check .` passed.
- `openspec validate --all --strict` passed all 26 items.
- `git diff --check d0f23ae` passed. The package manifest, lockfile and OpenSpec files have no changes.
- Offline `uv run pytest` passed 3,772 tests with one expected failure and five deselected model tests.
