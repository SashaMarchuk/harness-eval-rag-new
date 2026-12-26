---
phase: "67"
slug: decision-report
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-27"
---

# Phase 67 — Validation strategy

## Test infrastructure

| Property | Value |
|---|---|
| Framework | Python comparator and pytest |
| Configuration | pyproject.toml |
| Quick command | `uv run --offline python bench/compare.py bench/results/store/current.json bench/results/store/usearch.json` |
| Full suite | `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run --offline pytest` |
| Runtime | Measure during execution |

## Sampling rate

Run the mapped comparison after each task. Run the full suite and repository checks at the end of the wave before verification. Record elapsed time for each check.

## Per-task verification map

| Task ID | Plan | Wave | Requirement | Threat ref | Secure behavior | Test type | Automated command | File exists | Status |
|---|---|---|---|---|---|---|---|---|---|
| 67-01-01 | 01 | 1 | BEN-005 | T-67-01 | Tracked store pair | Comparison | `uv run --offline python bench/compare.py bench/results/store/current.json bench/results/store/usearch.json` | Yes | Pending |
| 67-01-02 | 01 | 1 | BEN-005 | T-67-01 | Corrected inputs | Comparison | `uv run --offline python bench/compare.py bench/results/embeddings/current.json bench/results/embeddings/potion_base_32m.json` | Yes | Pending |
| 67-01-03 | 01 | 1 | BEN-005 | T-67-01 | Fixed arguments without a shell | Replay | [Task 3 replay command](67-01-PLAN.md) | Report created in task 1 | Pending |
| 67-01-03 | 01 | 1 | BEN-005 | — | Offline checks | Regression | Full suite above, `uv run --offline ruff check .`, `openspec validate --all --strict`, `git diff --check HEAD -- docs/audit/REPORT.md` | Yes | Pending |

## Wave 0 requirements

Existing infrastructure covers the checks.

## Manual-only verifications

| Behavior | Requirement | Why manual | Test instructions |
|---|---|---|---|
| Decision and evidence review | BEN-005 | The comparator prints measurements | Read [D4](../../../openspec/changes/audit-open-alternatives/design.md#d4-a-number-not-an-opinion) and check each row against the replay, including platform records, caveats and follow-up work. |

## Validation sign-off

- [x] Each task has an automated command.
- [x] No watch mode or new test infrastructure.
- [ ] Record feedback latency and outcomes.
- [ ] Confirm compliance after execution.

**Approval** Pending
