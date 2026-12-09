---
phase: "27"
slug: "mcp-server-ticket-58-mcp-001"
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-09"
---

# Phase 27 validation strategy

Use pytest through uv and the existing offline environment in tests/conftest.py. During execution, add tests/test_mcp_server.py with a temporary hash store built from the repository samples. Pass the hash and offline settings explicitly to the stdio child. Run each new test through the public SDK or the installed CLI.

| MCP-001 scenario | Plan and task | Automated pytest selector | Threat |
|---|---|---|---|
| The tool list | 27-02.2 | `tests/test_mcp_server.py::test_tool_list` | T-27-03 |
| Over stdio | 27-02.1 | `tests/test_mcp_server.py::test_stdio_search` | T-27-02 |
| Tool results are JSON | 27-02.2 | `tests/test_mcp_server.py::test_tool_results_are_json` (four tools) | T-27-06 |
| Transcript text is marked untrusted | 27-02.2 | `tests/test_mcp_server.py::test_transcript_descriptions` | T-27-05 |
| No store | 27-01.2 | `tests/test_mcp_server.py::test_missing_store` | T-27-01 |
| New meetings are seen without a restart | 27-02.3 | `tests/test_mcp_server.py::test_live_ingest` | T-27-04 |

The assertions and expected values come from [MCP-001](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-001-local-mcp-server). Run each selector with `uv run pytest -q`. Task 27-01.1 creates the integration module and hash fixture before later tasks use them and exercises `test_factory_initializes` plus the existing exact manifest assertion. In task 27-01.2, `tests/test_mcp_server.py::test_stdio_initializes` exercises an explicit populated custom store. `tests/test_mcp_server.py::test_stdio_default_store` starts `mnv mcp` from the temporary directory containing the populated `index/` and requests SDK discovery. These and the missing-store test can run before the handlers arrive. Task 27-02.1 uses the real ticket 61 handlers. Task 27-02.2 adds the ticket 59 handlers and ticket 60’s SQL restrictions. Task 27-02.3 exercises the same-client writer and error boundaries with `test_failed_call_releases_store` and `test_tool_error_prefix`.

After integration run `uv run pytest -q tests/test_mcp_server.py tests/test_console_script.py`, `uv run pytest`, and `uv run ruff check .`. All six scenario selectors passed on b5b6155. See [the execution summary](27-02-SUMMARY.md) for the gate results.

## Planning coverage

| Source | Reference | Planned coverage |
|---|---|---|
| Goal | ROADMAP phase 27 | 27-01 and 27-02, with the integrated checks above |
| Requirement | MCP-001 | Six rows above |
| Research | 27-RESEARCH.md | 27-01 covers SDK provenance, dependency equality, both transports and diagnostics. 27-02 covers real handlers, guarded SQL, typed adapters, response/error transport, connection lifetime, descriptions and client guidance. Both plans exercise the hash/offline environment. |
| Context | Phase decisions | No phase CONTEXT.md is present. Both plans reference the OpenSpec proposal, design and delta specs. |
