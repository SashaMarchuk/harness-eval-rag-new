---
phase: "46"
slug: ticket-82-uvicorn-access-log-credential-redaction
status: draft
nyquist_compliant: false
wave_0_complete: true
created: "2026-12-20"
---

# Phase 46 — Validation Strategy

## Test Infrastructure

| Property | Value |
|---|---|
| Framework | pytest 9.2.0 |
| Config file | `pyproject.toml` |
| Quick run | `uv run pytest tests/test_cli_serve.py` |
| Full suite | `uv run pytest` |
| Lint | `uv run ruff check .` |
| Estimated quick runtime | Under 60 seconds, to be measured during execution |

## Sampling Rate

- Run the task's automated command after each change and the quick run after each task commit.
- Run the full suite and lint after Wave 1. Both must pass before phase verification.
- The focused feedback target is 60 seconds.

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---|---|---|---|---|---|---|---|---|---|
| 46-01-01 | 01 | 1 | CFG-003 | T-46-01 | The schema request succeeds, the access stream contains the marker and both terminal streams exclude the synthetic configured value. | CLI integration | `uv run pytest tests/test_cli_serve.py::test_serve_redacts_configured_value_in_access_output` | Yes, task 1 adds the test | Pending |
| 46-01-02 | 01 | 1 | CFG-003 | T-46-01 | The paired ordinary request succeeds and produces the expected access line. Existing CLI and bind-error coverage passes. | CLI integration | `uv run pytest tests/test_cli_serve.py` | Yes | Pending |

## Wave 0 Requirements

Existing pytest configuration, serve test module, installed-command fixture pattern and standard library support both tasks. Task 1 adds its regression alongside the fix. No separate setup task is required.

## Manual-Only Verifications

All checks are automated.

## Validation Sign-Off

- [x] Every task includes an automated check.
- [x] Both consecutive tasks have focused feedback.
- [x] All test infrastructure is accounted for.
- [x] Commands run once without watch mode.
- [ ] Confirm the focused feedback latency during execution.
- [ ] Record task, suite and lint outcomes and complete the Nyquist audit.

**Approval pending.**
