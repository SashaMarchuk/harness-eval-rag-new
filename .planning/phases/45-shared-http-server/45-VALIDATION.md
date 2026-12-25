---
phase: "45"
slug: shared-http-server
status: draft
nyquist_compliant: false
wave_0_complete: true
created: "2026-12-25"
---

# Phase 45 validation strategy

Use pytest with pyproject.toml and the existing offline hash fixtures. Exercise the ASGI app in process with lifespan active. Use temporary catalogs, indexes and audit files. Keep generated credentials out of test output. Use a controlled clock for timing cases.

Run each task's automated command before committing. At each wave boundary and before verification run `UV_OFFLINE=1 uv run pytest && UV_OFFLINE=1 uv run ruff check .`. Use the configured 600-second test gate. Record measured durations during execution.

## Verification map

| Source | Evidence | Focused command |
| --- | --- | --- |
| API-001 | CLI exit, stderr, runner calls and sample response | `uv run pytest tests/test_cli_serve.py tests/test_api.py` |
| MCP-010, ACC-004, ACC-005 | Protocol exchanges, catalog and audit records | `uv run pytest -k http` |
| ACC-002, ACC-003, MCP-007, MCP-009, MCP-011 | Store-open trace, response comparisons, live CLI changes and DuckDB exception | `uv run pytest -k http` |
| ACC-006 | Boundary cases, encoded lengths and bootstrap transcript | `uv run pytest -k http` |
| CFG-001, MCP-011, task group 4 | Compare loader defaults with README and inspect examples against CLI parsers | `uv run pytest tests/test_config_docs.py` |

## Wave 0 and sign-off

Use the existing pytest infrastructure. Add each new test module in the task that first runs it. Review the README manually against tasks.md group 4 for technical accuracy and completeness. Record task results in execution summaries. The execution summaries record focused runs and the combined gate. Independent verification remains pending.

## Task checks

| Task | Wave | Threat references | Automated check | Status |
|---|---|---|---|---|
| 45-01-01 | 1 | T-45-01, T-45-02 | `UV_OFFLINE=1 uv run pytest tests/test_http_server.py tests/test_mcp_server.py` | Passed in offline suite |
| 45-01-02 | 1 | T-45-01, T-45-02 | `UV_OFFLINE=1 uv run pytest tests/test_http_server.py` | Passed in offline suite |
| 45-02-01 | 1 | T-45-03, T-45-04 | `UV_OFFLINE=1 uv run pytest tests/test_cli_serve.py tests/test_api.py tests/test_web.py` | Passed in offline suite |
| 45-02-02 | 1 | T-45-03, T-45-04 | `UV_OFFLINE=1 uv run pytest tests/test_config.py tests/test_config_docs.py` | Passed in offline suite |
| 45-03-01 | 2 | T-45-05, T-45-06, T-45-07 | `UV_OFFLINE=1 uv run pytest tests/test_cli_serve.py tests/test_http_server.py` | Passed in offline suite |
| 45-03-02 | 2 | T-45-05, T-45-06, T-45-07 | `UV_OFFLINE=1 uv run pytest tests/test_http_access.py tests/test_mcp_retrieval.py tests/test_mcp_server.py` | Passed in offline suite |
| 45-03-03 | 2 | T-45-05, T-45-06, T-45-07 | `UV_OFFLINE=1 uv run pytest tests/test_http_access.py tests/test_http_server.py tests/test_catalog_admin.py` | Passed in offline suite |
| 45-04-01 | 3 | T-45-08, T-45-09, T-45-10 | `UV_OFFLINE=1 uv run pytest tests/test_http_limits.py tests/test_http_access.py` | Passed in offline suite |
| 45-04-02 | 3 | T-45-08, T-45-09, T-45-10 | `UV_OFFLINE=1 uv run pytest tests/test_http_audit.py tests/test_catalog_admin.py tests/test_http_server.py` | Passed in offline suite |
| 45-05-01 | 4 | T-45-11 | `UV_OFFLINE=1 uv run pytest tests/test_config_docs.py tests/test_http_server.py` | Passed in offline suite |
| 45-05-02 | 4 | T-45-11 | `UV_OFFLINE=1 uv run pytest && UV_OFFLINE=1 uv run ruff check .` | Passed in offline suite |
