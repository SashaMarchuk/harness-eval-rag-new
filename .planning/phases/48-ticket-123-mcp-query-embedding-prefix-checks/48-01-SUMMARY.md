---
phase: 48-ticket-123-mcp-query-embedding-prefix-checks
plan: "01"
status: complete
subsystem: mcp
tags: [duckdb, mcp, embeddings, pytest]
requires: []
provides: [Stored prefix metadata in both MCP embedding paths]
affects: [MCP query embedding, semantic search]
actuals:
  tokens: 2112
  tasks: 2
  commits: 3
commits: 3
plan_head_before: 10fd11882b69c9893ab69723e8abe2944018cf28
plan_head_after: e19b2960717b0c2ed234d453d2dd2c5e1761fa8e
tech-stack:
  added: []
  patterns: [Stored metadata snapshots, existing semantic loader, offline provider transport]
key-files:
  created: []
  modified:
    - tests/test_mcp_query.py
    - src/mnv/semantic.py
    - src/mnv/mcp_query_safety.py
    - src/mnv/mcp_embed_worker.py
    - src/mnv/mcp_query.py
key-decisions: []
patterns-established: [Read stored metadata before executing the SQL UDF]
requirements-completed: [STO-002]
coverage:
  - id: D1
    description: Guarded worker integration for ticket 123 (task 1)
    requirement: STO-002
    verification:
      - kind: integration
        ref: "UV_OFFLINE=1 uv run pytest tests/test_mcp_query.py -k 'prefix and guarded' -v"
        status: pass
    human_judgment: false
  - id: D2
    description: Direct callback integration for ticket 123 (task 2)
    requirement: STO-002
    verification:
      - kind: integration
        ref: "UV_OFFLINE=1 uv run pytest tests/test_mcp_query.py -k prefix -v"
        status: pass
      - kind: other
        ref: "UV_OFFLINE=1 uv run pytest"
        status: pass
      - kind: other
        ref: "UV_OFFLINE=1 uv run ruff check ."
        status: pass
    human_judgment: false
duration: 5min 38s
completed: 2026-12-20
---

# Phase 48 Plan 01: MCP query embedding prefix checks Summary

Both MCP paths now pass the persisted prefix snapshot to the existing semantic loader. The guarded worker transports the snapshot alongside the separately allowlisted role options over its existing stdin pipe. The direct callback captures the snapshot during construction and uses it at invocation.

## Task commits

| Task | Commit | Outcome |
|---|---|---|
| 1 RED | `a4ec0d6` | Six regression cases using the persisted synthetic store and real embedding loader. |
| 1 GREEN | `74404ec` | Shared reader, guarded-query snapshot and worker integration. |
| 2 GREEN | `e19b296` | Direct callback snapshot integration. |

## Evidence for ticket 123 and STO-002

Source: [STO-002](../../../openspec/specs/store/spec.md#requirement-sto-002-re-ingest-is-idempotent).

The baseline command was run before production edits:

`UV_OFFLINE=1 uv run pytest tests/test_mcp_query.py -k prefix -v --junitxml=.gsd/tdd-evidence/48-01/baseline.xml`

| Path | Case | RED | GREEN |
|---|---|---|---|
| Direct | Matching | Passed | Passed |
| Direct | document_prefix | Failed: DID NOT RAISE StoreError | Passed |
| Direct | query_prefix | Failed: DID NOT RAISE StoreError | Passed |
| Guarded | Matching | Passed | Passed |
| Guarded | document_prefix | Failed: is_error=False, rows=[[1024]] | Passed |
| Guarded | query_prefix | Failed: is_error=False, rows=[[1024]] | Passed |

The baseline selected six cases and finished with four failures, two passes and 24 deselections in 4.28 seconds (exit 1). Each mismatch test executed and failed at its intended refusal assertion. The two controls and the lazy factory/ordinary SELECT assertions had succeeded. GSD's JUnit RED evidence checker returned `RED_EVIDENCE_OK` for each of the four target tests. The initial test run exposed a duplicate transport keyword in the parent-process fixture adapter. The adapter was corrected and the baseline rerun before production edits or the RED commit.

| Command | Result |
|---|---|
| `UV_OFFLINE=1 uv run pytest tests/test_mcp_query.py -k 'prefix and guarded' -v` | 3 passed, 27 deselected. Repeated successfully at the tracer gate. |
| `UV_OFFLINE=1 uv run pytest tests/test_mcp_query.py -k prefix -v` | 6 passed, 24 deselected in 4.36 seconds. |
| `UV_OFFLINE=1 uv run pytest` | 2,135 passed, 5 model tests deselected in 185.90 seconds. |
| `UV_OFFLINE=1 uv run ruff check .` | All checks passed. |

The passing regressions include the provider request sequences, error diagnostics, direct factory laziness and plain guarded SELECT behavior. The same offline provider fixtures were used for RED and GREEN. The full suite exercises the existing identity checks, worker timeout and slot handling, local embedding and semantic search. The shared reader preserves missing rows and empty strings separately and consumes semantic search's existing metadata read.

## Decisions and deviations

No phase context decisions or plan deviations. The initial mock fixture adjustment resolved the test setup issue before the validated baseline. No additional dependency or external model setup was needed.

## Self-Check: PASSED

All five modified files exist, all three task commits are ancestors of the plan head, and the task diff includes no tracked file deletions.
