---
phase: 30-search-and-open-context-ticket-61-mcp-005-mcp-006
plan: "02"
subsystem: retrieval
tags: [mcp, duckdb, fetch, pytest]
requires:
  - phase: "24"
    provides: "Persisted transcript layers and relationship fields"
provides:
  - "Python fetch callable for the MCP server factory"
  - "Real-store coverage of projected rows and stored relationship order"
affects: ["27-02", "30-03"]
tech-stack:
  added: []
  patterns: ["Fixed DuckDB projections", "Call-scoped read-only connection"]
key-files:
  created: [src/mnv/mcp_fetch.py, tests/test_mcp_fetch_payload.py]
  modified: []
key-decisions:
  - "Report a broken stored relationship as StoreError and reserve LookupError for a missing requested ID."
requirements-completed: [MCP-006]
actuals:
  tokens: 2954
  tasks: 2
  commits: 4
commits: 4
plan_head_before: d42f82a5c7b5e89a4d4f143d5637552ee61fac46
plan_head_after: 5106f34732914c4cad69799208a2cd30ae212a8e
duration: 3min 23sec
completed: 2026-12-09
status: complete
---

# Phase 30 Plan 02 — Fetch payload

**The fetch callable reads transcript rows and follows stored links through a single read-only DuckDB connection.**

Implementation ran from 2026-12-09T15:30:38Z to 2026-12-09T15:34:01Z and completed both tasks across two files.

## Implementation

- `src/mnv/mcp_fetch.py` exports `fetch_payload(store_dir: Path, id: str, expand: str = "none")`. Fixed, bound reads project source fields for the requested row and reuse that projection for every relative. Invalid expansion raises `ValueError` with `invalid:`. A missing requested row raises `LookupError` with `not found:`. DuckDB and store failures remain visible to the factory.
- `tests/test_mcp_fetch_payload.py` compares exact payload dictionaries with independent source rows. It covers the incident retro and weekly sync examples, reordered arrays, quoted IDs with a layer-like suffix, long and multiline text, and the ability to reopen the database for writing after success or failure. [MCP-006](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-006-fetch-and-expand)

## Task commits and TDD

| Task | RED | GREEN |
| --- | --- | --- |
| 30-02.1 | `c0499aa`. Both fixtures ingested successfully. The target's assertion that the public handler module was available failed. | `011c1ea`. Both plain lookup selectors passed, including a tracer re-run. |
| 30-02.2 | `1ad4d8f`. The target found the source segment and failed because the returned parent was empty. The child order and boundary selectors also executed and failed on missing expansions. | `5106f34`. The fetch module passed all six tests. |

Both pytest JUnit reports passed `gsd-tools check tdd-red-evidence` as `RED_EVIDENCE_OK`.

## Verification

| Check | Result |
| --- | --- |
| `uv run --locked --offline pytest -q tests/test_mcp_fetch_payload.py` | 6 passed |
| `uv run --locked --offline ruff check .` | Passed |
| Standalone import and signature inspection | Passed |

The phase orchestrator owns repository-wide pytest, SDK registration and verification, and shared planning updates.

## Deviations from plan

None. The tests also exercise a dangling stored link. The handler raises `StoreError` and releases the read-only connection on that path.

## Self-Check: PASSED

Both implementation files exist. All four task commits are ancestors of HEAD.
