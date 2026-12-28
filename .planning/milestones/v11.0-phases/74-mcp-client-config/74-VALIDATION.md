---
phase: "74"
slug: mcp-client-config
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-27"
---

# Phase 74 validation

## Test Infrastructure

Use pytest with pyproject.toml and the local SDK. Task 1 creates the test module before implementation.

## Sampling Rate

Run the focused checks after each task. Run the full offline suite, Ruff and strict OpenSpec validation after wave 1.

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---|---|---|---|---|---|---|---|---|---|
| 74-01-01 | 01 | 1 | MCP-012, ONB-003 | T-74-02 | Diagnostic redaction | CLI and stdio | `uv run --offline pytest tests/test_mcp_config.py -q` | Task 1 | Pending |
| 74-01-02 | 01 | 1 | MCP-012 | T-74-01 | Argument boundaries | CLI and stdio | `uv run --offline pytest tests/test_mcp_config.py tests/test_mcp_server.py -q` | Task 1 | Pending |

## Wave 0 Requirements

Use the installed launcher and synthetic local fixtures. No new packages.

## Manual-Only Verifications

Compare README links with the official sources in 74-RESEARCH.md during task 2.

## Validation Sign-Off

Record results in the execution summary. Preserve the cross-language ranking marker.
