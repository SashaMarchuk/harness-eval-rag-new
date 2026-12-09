# Phase 29 research · Lock down agent queries

## User Constraints

Planning scope is ticket 60, MCP-004. Use the linked OpenSpec scenarios as the acceptance criteria. [VERIFIED: .planning/ROADMAP.md:78-82, “**Requirements**: MCP-004”]

<canonical_refs>

- openspec/changes/add-mcp-retrieval/proposal.md
- openspec/changes/add-mcp-retrieval/design.md
- openspec/changes/add-mcp-retrieval/specs/mcp/spec.md
- openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md (milestone context)

</canonical_refs>

<phase_requirements>

| ID | Canonical title | Research support |
|---|---|---|
| MCP-004 | [Query safety limits](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-004-query-safety-limits) | Connection lifetime, query execution, result sizing and client-observable tests below. [VERIFIED: .planning/REQUIREMENTS.md:6-6, “Query safety limits”] |

</phase_requirements>

## Summary

At the inspected checkout, the store and semantic CLI provide a real offline fixture. The tracked source and tests contain no implementation of `create_server` or `run_query`. The project declares DuckDB and omits the MCP SDK from its runtime dependency list. [VERIFIED: tracked source inventory and symbol search at 977fab1; pyproject.toml:6-12, “duckdb==2.0.1”]

Wave 1 starts on the shipped layer store, and Wave 2 uses ticket 58's real factory and SDK to wire the guard to run_query, reusing ticket 59's query components and happy-path tests as they become available. Apply this phase's changes inside that execution path. Server bootstrap, SDK selection, schema discovery and vector result formatting belong to earlier tickets. [CITED: openspec/changes/add-mcp-retrieval/tasks.md lines 3–7 and specs/mcp/spec.md lines 3–4, 35–36, 52–68]

## Architectural Responsibility Map

| Owner | Implementation guidance |
|---|---|
| MCP tool adapter | Translate expected failures into the upstream SDK's tool-error mechanism. Preserve DuckDB diagnostics for ordinary query errors. Assert the actual client response. [CITED: design.md D1 and D3] |
| Per-call DuckDB connection | Configure the connection before admitting client SQL. Use the native statement classifier, then execute and fetch under the same deadline. Keep the interrupt timer and its fired flag local to this call. Cancel and join it before closing the connection. [CITED: design.md D2] |
| Embedding UDF | Validate text length before embedding. Look up repeated input in the per-call cache, check capacity before computing a new vector, then cache the result. [CITED: design.md D2] |
| Result formatting | Apply upstream vector formatting and fetch one overflow row. Remove complete trailing rows until the serialized envelope fits. Recompute the returned row count and truncation flag and measure the client-visible text. [CITED: design.md D1 and D3] |

## Standard Stack

Use the existing DuckDB pin and pytest infrastructure. The lock records `name = "duckdb"` / `version = "2.0.1"` and `name = "pytest"` / `version = "9.2.0"`. [VERIFIED: uv.lock:59-61 and uv.lock:791-793] Use the upstream MCP SDK integration when available. This phase needs no additional package. [CITED: openspec/changes/add-mcp-retrieval/tasks.md lines 3–6]

## Architecture Patterns and Common Pitfalls

- Cover parser errors separately from execution errors. Permit a valid read query whose first word differs from SELECT. Decide admission with DuckDB's returned statement types. [CITED: design.md D2]
- Keep timeout classification tied to the deadline flag. A subsequent quick request should succeed after a timed-out request. Separate timer cleanup from query success so an exception follows the same cleanup path. [CITED: design.md D2]
- Check the exact row boundary and the first overflow row. Include escaped text and a single oversized cell when testing serialized character counts. If column metadata alone exceeds the budget, return a bounded tool error without emitting part of a JSON object. [CITED: design.md D3; last sentence is a proposed edge-case policy]
- Repeated copies of one short text should reuse one embedding. A fresh request should start with an empty budget. Exercise both equality and first-overflow cases for distinct input count and text length. [CITED: design.md D2]

## Don't Hand-Roll

Reuse DuckDB parsing and interruption, the existing ingest path, and the upstream MCP client fixture and result serializer when available. Keep ingest's write connection independent of query-only configuration. [CITED: design.md D1–D3] [VERIFIED: src/mnv/store.py:170-185, “with closing(duckdb.connect(str(database))) as conn:”]

## Validation Architecture

Use pytest against a temporary store built from the shipped transcripts. The existing fixture calls `main(["ingest", str(DATA), "--embedder", "hash"])`; non-model tests set `MNV_EMBEDDER` to `hash` and `HF_HUB_OFFLINE` to `1`. [VERIFIED: tests/test_cli_semantic.py:12-23; tests/conftest.py:4-8, `monkeypatch.setenv("MNV_EMBEDDER", "hash")` and `monkeypatch.setenv("HF_HUB_OFFLINE", "1")`]

| Spec scenario group | Offline test through the public MCP client |
|---|---|
| Statement admission and ordinary failure | Parameterize the canonical cases. Compare the database file's SHA-256 before and after rejection. Assert the appropriate error marker and check an ordinary binder error includes its diagnostic. [CITED: mcp/spec.md lines 70–80] |
| External access | Verify denial with a disposable fixture file and directory carrying distinctive markers. Check both the client error flag and absence of fixture contents or names in the response. [CITED: mcp/spec.md lines 82–84] |
| Row and output caps | Check returned row count, truncation, original column/row structure and the character length of the first MCP text item. Include a small result that fits. [CITED: mcp/spec.md lines 86–92] |
| Deadline | Time the canonical case with a monotonic clock and check the client-visible timeout marker and time bound. Reuse that client for a quick read to verify cleanup. [CITED: mcp/spec.md lines 94–96] |
| Embedding budget and compatibility | Exercise length, distinct inputs and repeated values using the hash embedder. Re-run the upstream ranking, join and vector-formatting tests. [CITED: mcp/spec.md lines 55–68, 98–100] |

Proposed quick command after adding the dedicated test module: `uv run --offline pytest -q tests/test_mcp_query_safety.py`. Follow with `uv run --offline pytest` and `uv run --offline ruff check .` from an environment provisioned for the integrated upstream revision. These commands are planning guidance. No test execution was performed in this research pass.

## Security Domain

Use statement admission and connection settings as independent controls for input validation and access control. Enforce consumption limits at the query, UDF and response boundaries. Limit fixture access to temporary test data. The change's local stdio design assigns no authentication or session work to this phase. [CITED: proposal.md lines 24–27; design.md D2–D3]

## Project Constraints (from AGENTS.md)

- Keep execution deterministic and local. Use the hash embedder for ordinary tests and CI, and reserve real model use for explicitly marked tests. Keep changes and tests within the ticket. Preserve existing coverage. [CITED: AGENTS.md lines 12–15]
- Use the documented uv install, test and lint commands. Write PRs and code comments in English. Include PR media for changes affecting a user-visible page. [CITED: AGENTS.md lines 7–17]
- Keep requirement text in OpenSpec. Follow linked delta specs, preserve IDs, include canonical references and use GSD for implementation. Archive the change after milestone PR merge. [CITED: AGENTS.md lines 19–24]

## Confidence and Open Integration Detail

Confidence is high in the checked-in dependency declarations, fixtures and acceptance sources. The upstream tool's module layout, serializer behavior and SDK exception handling still need confirmation in the integrated revision. The local design's probe reports are historical evidence. No MCP runtime outcome is claimed for this checkout. [CITED: design.md lines 6, 28–35 and 40–55]
