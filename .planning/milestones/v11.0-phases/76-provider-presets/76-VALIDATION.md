---
phase: 76
slug: provider-presets
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-27
---

# Phase 76 validation

## Test infrastructure

Use pytest with pyproject.toml. Run the mapped command after each task and the full offline suite after wave 1 and before verification. Budget 60 seconds for targeted feedback and 600 seconds for the full gate. Confirm timings during execution.

## Per-task verification map

| Task | Wave | Requirement | Threat | Check | Command | Status |
|---|---|---|---|---|---|---|
| 76-01-01 | 1 | CFG-010 | T-76-02 | Loopback dispatch | `uv run --offline pytest tests/test_provider_presets.py -k ollama -q` | Pending |
| 76-01-02 | 1 | CFG-010 | T-76-01 | Credential redaction | `uv run --offline pytest tests/test_provider_presets.py tests/test_config.py tests/test_cli_config.py tests/test_config_docs.py -q` | Pending |
| 76-01-03 | 1 | CFG-010 | T-76-03 | Reply validation | `uv run --offline pytest tests/test_provider_presets.py -vv` | Pending |

## Wave 0 requirements

Create tests/test_provider_presets.py and tests/fixtures/provider_presets.json at the start of task 1. Reuse the existing test infrastructure.

## Manual-only verifications

All four scenarios have automated checks.

## Validation sign-off

Pending execution. Record actual timings and results before approval.
