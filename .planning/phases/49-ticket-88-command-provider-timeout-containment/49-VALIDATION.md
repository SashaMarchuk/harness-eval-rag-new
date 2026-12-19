---
phase: "49"
slug: ticket-88-command-provider-timeout-containment
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-20"
---

# Phase 49 validation strategy

The existing offline pytest infrastructure in pyproject.toml and tests/test_command_provider.py supports this phase.

| Work | Verification during execution | Status |
| --- | --- | --- |
| README contract (CFG-007, ticket 88) | Compare operator-facing claims with CommandProvider._run and stop_command on each platform. | Pending |
| Replacement-environment cases | Run the new cases by pytest node or keyword, including worker exit, slot availability and unrelated-process assertions. | Pending |
| Final regression | Run `uv run pytest tests/test_command_provider.py` and `uv run ruff check .`. Record the host platform and distinguish native process checks from Windows doubles. | Pending |

Sample focused tests after each test change. Review the README against the observed assertions before sign-off.
