---
phase: "61"
slug: embedding-audit
status: passed
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-26"
---

# Phase 61 — Validation strategy

| Reference | Evidence |
|---|---|
| BEN-004, D3 | Run `uv run pytest tests/test_embedding_audit.py -x` after adding adapter fixtures. Check width, identity, span order and cleanup on failure. |
| BEN-003 | Run `uv run pytest bench/test_run.py bench/test_compare.py -x`. |
| BEN-001, BEN-002 | Check the gold question IDs, evidence languages and reference scores against the saved run. |
| BEN-004, D4, D-03, D-04 | Recompute each comparison against current. Check qualification and ordering against full precision. |
| D5, D-01 | Manually replay one cached candidate in a fresh process. Compare question scores, exclusions, overall and tag aggregates. Log fresh costs separately. |

Use the focused checks before each relevant commit. Run `uv run pytest`, `uv run ruff check .` and `openspec validate --all --strict` before sign-off. Compare the production tree and dependency files with the starting revision.

- [x] Offline checks passed.
- [x] Manual evidence reviewed.

See [verification results](61-VERIFICATION.md) for the checks and replay evidence.
