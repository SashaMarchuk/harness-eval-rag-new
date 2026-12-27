---
phase: "70"
slug: demo
status: complete
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-27"
---

# Phase 70 — Validation Strategy

## Test Infrastructure

Use pytest via uv with pyproject.toml. Run `uv run --offline pytest tests/test_demo.py` after each task. Run `uv run --offline pytest` after the wave and before verification. Record timing during execution.

## Per-Task Verification Map

| Task | Requirement | Evidence | Status |
|---|---|---|---|
| 70-01-01 | ONB-001 | Package inspection and fresh CLI run | Passed |
| 70-01-02 | ONB-001 | Cache selection, network guard and ranking checks | Passed |
| 70-01-03 | ONB-001, design D3 | Bad argument, documentation and offline suite | Passed |

## Wave 0 Requirements

Use the existing test environment. Create tests/test_demo.py with the first task.

## Manual-Only Verifications

Follow the operator's model-cache.md before the real cached run. Compare both offline command outputs with the onboarding scenarios. Record exit status and filesystem observations.

## Validation Sign-Off

- [x] Run every task check without watch mode.
- [x] Record feedback time and resolve failures.
- [x] Update validation status after execution.

See [execution evidence](70-01-SUMMARY.md) for timings and results.
