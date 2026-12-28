---
phase: "88"
slug: ticket-177-dependency-audit-in-ci
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-28"
---

# Phase 88 validation

Use pytest with pyproject.toml. Run `uv run pytest tests/test_dependency_audit.py` after each task. Run `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run pytest` after the wave and before verification.

| Task | Source | Check | Status |
|---|---|---|---|
| 88-01-01 | SEC-004 | Offline policy fixtures and CLI exit codes | Pending |
| 88-01-02 | SEC-004 | Ignore expires, scanner errors and export checks | Pending |
| 88-01-03 | SEC-004 | README, workflow review and repository checks | Pending |

Task one creates the test file. Use a fixed date and synthetic scanner output. Keep live advisory access separate from pytest. Record the local audit result and operator review in the execution summary.
