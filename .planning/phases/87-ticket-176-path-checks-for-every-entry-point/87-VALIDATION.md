---
phase: 87
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 87 validation

Run offline with the hash embedder. Task 1 creates the table and hook. Each task adds rows to the same suite.

| Task | Requirement | Test selection | Status |
|---|---|---|---|
| 87-01-01 | SEC-003 | tests/test_path_checks.py -k local | Pending |
| 87-01-02 | SEC-003 | tests/test_path_checks.py -k derived | Pending |
| 87-01-03 | SEC-003 | tests/test_path_checks.py | Pending |

Run `uv run pytest` after the focused suite. Record row counts, hook control results and any gaps before sign-off.
