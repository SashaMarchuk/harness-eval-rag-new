---
phase: 01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001
fixed_at: 2026-12-05T18:36:00Z
review_path: .planning/phases/01-ci-ruff-and-pytest-in-github-actions-ticket-1-ci-001/01-REVIEW.md
iteration: 1
findings_in_scope: 2
fixed: 2
skipped: 0
status: all_fixed
---

# Phase 01 Code Review Fix Report

The initial findings are recorded in `82ded13839d26be75046e803afbfa52c556fe743`. Both were fixed in `17744efe6eacf9981cb84149cdf8b0dbdf283c1e`.

## Fixed Issues

### WR-01 Pytest is skipped after Ruff fails

Pytest now runs after successful dependency synchronization, even if Ruff fails. Cancellation still skips Pytest, and either check's failure still fails the job. The shape tests require the sync ID and Pytest condition and continue to reject failure suppression.

### WR-02 The pull request trigger test accepts inline filters

The trigger helper now requires a bare event key. An in-memory mutation to an inline PR branch filter was rejected.
