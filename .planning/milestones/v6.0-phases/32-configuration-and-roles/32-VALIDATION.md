---
phase: "32"
slug: configuration-and-roles
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-10"
---

# Phase 32 validation strategy

Use the repository pytest setup in pyproject.toml. Create the relevant test module alongside each implementation task. Use a temporary working directory, explicit environment and synthetic data. Keep real providers and model downloads outside the test process.

| Work | Scenario source | Feedback during implementation |
|---|---|---|
| File selection, override parsing and error paths | CFG-001 | Run loader tests with each candidate path and a deliberately invalid field. |
| Role check and ingest | CFG-002 | Run CLI tests with the legacy test environment override cleared, then with it set. |
| Secret handling | CFG-003 | Capture both streams, logs and filesystem effects in the temporary directory using a generated sentinel. |
| Reference and project context | Group 1, CFG-001 | Compare the README table to supported fields and defaults. Inspect the two context documents against group 1. |

Run targeted pytest modules after each task. Run `uv run pytest` and `uv run ruff check .` after each wave. Execution records outcomes.
