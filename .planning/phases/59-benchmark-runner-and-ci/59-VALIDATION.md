---
phase: "59"
slug: benchmark-runner-and-ci
status: local_checks_passed
nyquist_compliant: false
wave_0_complete: true
created: "2026-12-26"
---

# Phase 59 — Validation strategy

Use the offline pytest configuration in pyproject.toml. Explicitly include the bench tests outside the default tests directory. Run each task's focused check before its commit. Run the full offline suite after each wave and before verification.

| Requirement | Scenario | Evidence to collect |
|---|---|---|
| BEN-003 | Current pipeline as a candidate | Compare CLI reports on both sets by question and aggregate |
| BEN-003 | Reported numbers | Check tagged and untagged fixtures, controlled timings and byte counts |
| BEN-003 | Missing package | Capture status and both output streams with a missing module |
| BEN-003 | Paired comparison | Check known paired differences and compare two fresh process outputs byte for byte |
| BEN-002 | CI floors | Run tests/test_benchmark.py including both independent regression cases |
| BEN-006 | Job time | Check workflow coverage locally and collect hosted job timing evidence after publication |

Run Ruff and strict OpenSpec validation. Check both dependency files against the starting revision. Record the run link, job name, elapsed time, timeout and difference for each of the three runs. Mark missing hosted evidence pending.

## Sign-off

- [x] Focused and full checks pass. See 59-01-SUMMARY.md.
- [ ] All scenarios have evidence.
