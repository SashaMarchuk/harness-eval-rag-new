---
phase: 67-decision-report
plan: "01"
status: complete
completed: 2026-12-27
requirements-completed: [BEN-005]
---

# Decision report

Ticket 161 (decision report) produced the [report](../../../docs/audit/REPORT.md) in commit 51e281f. The audit inputs matched main, including the corrected embedding costs. The [source rule](../../../openspec/changes/audit-open-alternatives/design.md#d4-a-number-not-an-opinion) and [Rule applied scenario](../../../openspec/changes/audit-open-alternatives/specs/benchmark/spec.md#scenario-rule-applied) guided all eight decisions.

The report records three replacements and five keeps. Both fixed and semantic chunking qualified. The report follows the audit's selection of fixed and records the timing reversal on replay.

## Checks

- Replayed all 26 published commands against tracked inputs. The gains, intervals and costs matched. Checked full precision and both hosts' installed sizes separately.
- `HF_HUB_OFFLINE=1 MNV_EMBEDDER=hash uv run --offline pytest` passed 2,682 tests in 314.85 seconds. The default selection excluded five model tests.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 23 checks.
- `git diff --check HEAD -- docs/audit/REPORT.md` passed before commit.
