---
phase: 27-mcp-server-ticket-58-mcp-001
plan: "01"
subsystem: mcp
tags: [mcp, stdio, cli, duckdb]
requires:
  - phase: 25-search-by-meaning
    provides: Existing DuckDB store, hash ingest and local CLI
provides:
  - Shared SDK server factory
  - Installed MCP stdio command and store preflight
affects: [27-02]
actuals:
  tokens: 29111
  tasks: 2
  commits: 4
commits: 4
plan_head_before: d8b9e26d71e5c3afbe619c844529d598892a27b3
plan_head_after: ad56d9f1f26a56b369fd4ca68c7ff8248d6192b5
tech-stack:
  added: [mcp 2.3.0]
  patterns: [shared SDK factory, CLI preflight]
key-files:
  created: [src/mnv/mcp_server.py, tests/test_mcp_server.py]
  modified: [src/mnv/cli.py, pyproject.toml, uv.lock, tests/test_console_script.py]
key-decisions: []
patterns-established:
  - "Keep SDK transport startup at the CLI entry point and use the same factory in SDK integration tests."
requirements-completed: []
coverage:
  - id: D1
    description: "An offline SDK client reaches the shared factory."
    requirement: MCP-001
    verification:
      - kind: integration
        ref: "tests/test_mcp_server.py#test_factory_initializes"
        status: pass
    human_judgment: false
  - id: D2
    description: "The installed command starts stdio with explicit and default store directories."
    requirement: MCP-001
    verification:
      - kind: integration
        ref: "tests/test_mcp_server.py#test_stdio_initializes"
        status: pass
      - kind: integration
        ref: "tests/test_mcp_server.py#test_stdio_default_store"
        status: pass
    human_judgment: false
  - id: D3
    description: "The missing-store preflight exits before starting the protocol."
    requirement: MCP-001
    verification:
      - kind: integration
        ref: "tests/test_mcp_server.py#test_missing_store"
        status: pass
    human_judgment: false
duration: 3 min 19 sec
completed: 2026-12-09
status: complete
---

# Phase 27 Plan 01 — MCP SDK and stdio startup summary

The installed `mnv mcp` command and the in-process client both use the shared MCP SDK factory on stores built with the hash embedder.

## Performance

- Started at 2026-12-09T15:10:55Z and completed at 2026-12-09T15:14:14Z
- Completed 2 tasks with 6 files changed

## Task commits

| Task | RED | GREEN |
| --- | --- | --- |
| SDK factory and ordered dependency contract | `08c844f` | `5c47c52` |
| CLI stdio startup and missing-store preflight | `df413cb` | `ad56d9f` |

## TDD gate compliance

- Task 1 RED. Both named tests ran. The manifest assertion identified the missing range, and the factory assertion identified the missing module after the fixture successfully ran sample ingest. Pytest exited 1. The two JUnit records yielded `RED_EVIDENCE_OK`.
- Task 1 GREEN. The planned locked selectors passed twice, including the tracer feedback rerun. The SDK source archive and wheel hashes in the lock match the official release attestation. [PyPI release attestation](https://pypi.org/project/mcp/2.3.0/#provenance), [official SDK release](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.3.0)
- Task 2 RED. Argparse returned usage status 2 for both missing-store invocations before the subcommand existed. Both named cases failed on the expected exit-code assertion. Pytest exited 1, and both JUnit records yielded `RED_EVIDENCE_OK`.
- Task 2 GREEN. Both stdio discovery cases and both missing-store cases passed alongside the console contract tests.

## Verification

- `uv sync --locked` installed the resolved dependencies.
- `uv run --locked pytest -q tests/test_mcp_server.py tests/test_console_script.py` passed all 9 tests.
- `uv run --locked pytest -q` passed 550 tests. The project default deselected 2 real-model tests.
- `uv run ruff check .` and `git diff --check` passed.

## Deviations from plan

None.

## Next plan

MCP-001 is open for the production tool integration in 27-02. The canonical scenarios are recorded in the [MCP spec](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-001-local-mcp-server).

## Self-Check: PASSED

All six task files are present, all four task commits are ancestors of HEAD, and GSD's requirement gate reports MCP-001 as pending 27-02.
