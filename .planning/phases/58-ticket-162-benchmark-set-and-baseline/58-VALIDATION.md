---
phase: "58"
slug: ticket-162-benchmark-set-and-baseline
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-26"
---

# Phase 58 — Validation Strategy

## Test Infrastructure

Use pytest via uv with pyproject.toml and tests/conftest.py. Run the task's focused pytest command after each task, then `uv run pytest` after each wave and before verification. Use the existing 600-second test gate.

## Per-Task Verification Map

Run `uv run pytest tests/test_benchmark.py -x` for every task. Task 1 traces the first meeting through both validators and live retrieval. Task 2 covers BEN-001. Task 3 covers BEN-002 and repeats the whole set check.

| Requirement | Scenario | Evidence | Status |
|---|---|---|---|
| BEN-001 | Size and spread | Parsed inventory and README parity | Pending |
| BEN-001 | Hard questions | Tag and token checks | Pending |
| BEN-001 | Answer rows | Answer JSONL checks | Pending |
| BEN-001 | Valid gold | Both files against stored utterances | Pending |
| BEN-002 | Headroom | Recorded baseline checks and manual CLI run | Pending |
| BEN-002 | CI floors | Live hash run and independent boundary tests | Pending |

## Wave 0 Requirements

Use the existing offline fixture and retrieval gate pattern. Add the benchmark tests with their data in the first wave. Keep the new tests in the ordinary pytest collection.

## Manual-Only Verifications

For BEN-002 follow the plan's manual cached model2vec commands. Compare the report with the final JSON and confirm the measurement environment. Keep model weights outside pytest.

## Validation Sign-Off

- [ ] All tasks have automated checks.
- [ ] All six scenarios have evidence.
- [ ] Full offline suite, Ruff and strict OpenSpec validation pass.
- [ ] Manual measurement verified.

**Approval:** pending
