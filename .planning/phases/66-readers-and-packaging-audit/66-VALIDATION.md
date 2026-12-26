---
phase: "66"
slug: readers-and-packaging-audit
status: planned
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-26"
---

# Phase 66 — Validation strategy

Use the offline hash configuration. Each tracer creates its focused tests before implementation. Run the focused checks before each task commit. Keep external installs, platform runs and parser comparisons outside pytest.

| Plan | Task | Source | Evidence |
|---|---|---|---|
| 66-01 | 1 | BEN-004 Readers | Fixture oracle, mismatch and failure cases |
| 66-01 | 2 | BEN-001, BEN-003, BEN-004 | Format coverage, adapter execution and raw reports |
| 66-01 | 3 | BEN-004 Readers | Committed replay and table reconciliation |
| 66-02 | 1 | BEN-004 Packaging | Cold trace and ranked result validation |
| 66-02 | 2 | BEN-001, BEN-003, BEN-004 | Platform matrix, installed runtime and raw reports |
| 66-02 | 3 | BEN-004 Packaging | Table reconciliation and Windows status |

## Phase gate

After both plans finish, replay the exact pinned command from docs/audit/readers.md against the committed comparison. Confirm that the stable output matches byte for byte. Inspect both tables against the committed result files. Check the required platform and method pairs independently. Verify each candidate's source, version, license, aggregate and per-tag numbers, costs and missing-value explanations. Record the outcome in the summaries.

Run these commands from the repository root.

- `uv run pytest bench/test_readers.py bench/test_packaging.py -x`
- `uv run pytest tests bench`
- `uv run ruff check .`
- `openspec validate --all --strict`

Compare src/mnv, pyproject.toml and uv.lock against the starting revision. Verify that both reports and all referenced files are tracked. Any failed check or missing required platform blocks completion.

## Sign-off

- [ ] Focused checks and phase gate passed.
- [ ] Manual evidence recorded for both areas.
