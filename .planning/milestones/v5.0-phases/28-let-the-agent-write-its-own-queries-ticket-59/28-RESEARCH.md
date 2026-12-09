# Phase 28 research · Let the agent write its own queries

## User Constraints

Ticket #59 covers MCP-002 and MCP-003. The phase has no open product decisions. Ticket #58 owns the server and ticket #60 owns bounded execution. [CITED: phase assignment] [VERIFIED: .planning/ROADMAP.md:78-82, “MCP-002, MCP-003”]

<canonical_refs>

- openspec/changes/add-mcp-retrieval/proposal.md
- openspec/changes/add-mcp-retrieval/design.md
- openspec/changes/add-mcp-retrieval/specs/mcp/spec.md
- openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md (milestone context)

</canonical_refs>

## Summary

Use a DuckDB connection for schema discovery and query ranking. The existing CLI offers a reusable pattern for selecting the query embedder from the store. Its Python scoring loop serves a different entry point. [VERIFIED: src/mnv/semantic.py:31-51, `get_embedder(_BACKENDS[row[0]]).embed([query])[0]`]

## Architectural Responsibility Map

| Capability | Owner | Integration point |
|---|---|---|
| MCP tool registration and call lifecycle | #58 | Integrate through the supplied server factory. [CITED: MCP delta §MCP-001] |
| Schema discovery, examples, SQL embedding and result-cell formatting | #59 | Implement against a caller-owned connection. Read the persisted metadata per call. [CITED: design §D2–D3] |
| Statement checks, database restrictions and execution budgets | #60 | Share the execution boundary and limits with schema reporting. Keep public query execution fail-closed until the boundary is available. [CITED: phase assignment, design §D2–D3] |

<phase_requirements>

| ID | Canonical scenarios | Validation |
|---|---|---|
| MCP-002 | [Schema tool](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-002-schema-tool) | Test live schema, execute every published example, identify the semantic example. |
| MCP-003 | [Agent-written queries](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-003-agent-written-queries) | Check ranking, grouped join and vector formatting through the public tool. |

</phase_requirements>

## Project Constraints (from AGENTS.md)

- Use `uv sync`, `uv run pytest` and `uv run ruff check .`. Preserve deterministic, local execution, use the pinned local model for real use and the hash backend for offline default tests. Add tests for every change and preserve existing test coverage. [VERIFIED: AGENTS.md:7-15, “Every change comes with tests.”]
- Keep changes within the ticket. Use English in PRs and code comments. Changes to a user-visible page require PR media. [VERIFIED: AGENTS.md:15-17, “PRs and code comments in English.”]
- Keep requirement prose in OpenSpec, retain its IDs and read the linked delta before planning, execution or verification. Use proposal, design and delta specs as canonical refs. Scope milestone intake to the active delta or current specs, build through GSD and archive after milestone PR merge. [VERIFIED: AGENTS.md:19-24, “Implement only through GSD”]

## Standard Stack

Use the existing dependencies. The project declares `"duckdb==2.0.1"` and `"model2vec==0.12.1"`. The lockfile records pytest `version = "9.2.0"`. The MCP SDK and transport belong to the server ticket. [VERIFIED: pyproject.toml:5-11] [VERIFIED: uv.lock:792-793] [CITED: phase assignment]

## Architecture Patterns and Code Examples

1. **Discover actual schema.** Follow the existing store test's `SHOW TABLES` and `DESCRIBE {table}` pattern for the four product tables. Combine database column names, types and live counts with a small description map keyed by table and column. Read the persisted metadata and convert the dimension to an integer. Check description coverage against every discovered column. [VERIFIED: tests/test_store.py:69-85, `("dimension", "256")`, `("embedder", "hash-256-v1")`]
2. **Embed in the same vector space.** Resolve the stored backend through the mapping shared with semantic search. Defer backend loading until the SQL function is used. Return a Python sequence from the backend result and declare a fixed-length float array compatible with the stored column. Use the native similarity function in the example query. [VERIFIED: src/mnv/semantic.py:18-43, `_BACKENDS = {HashEmbedder.name: "hash", Model2VecEmbedder.name: "model2vec"}`] [CITED: design §D2]
3. **Format before serialization.** Handle both tuples and lists when deciding which float sequences to abbreviate. DuckDB fixed arrays are compared with `tuple(meeting.embedding.tolist())` in the store test. Preserve ordinary arrays and SQL projection order. Pass the formatted rows to the shared output-budget logic. [VERIFIED: tests/test_store.py:86-98] [CITED: MCP delta §MCP-003, design §D3]

## Don't Hand-Roll

Reuse DuckDB's parser and native array similarity, the existing embedding backends, and the #58 client/server fixture when available. Keep one source of limit values across the schema and execution paths. [CITED: design §D1–D3] [VERIFIED: src/mnv/embeddings.py:77-95, `get_embedder`]

## Common Pitfalls

- A blanket sequence-length rule can corrupt participant names or child IDs. Cover long string lists and float sequences on both sides of the cutoff. [VERIFIED: src/mnv/store.py:34-43, `participants VARCHAR[] NOT NULL`, `segment_ids VARCHAR[] NOT NULL`] [CITED: MCP delta §MCP-003]
- Resolving the embedder from the process environment can select a different backend from the store. Use the existing regression pattern that sets `"MNV_EMBEDDER", "model2vec"` against a hash store and makes accidental model initialization fail. [VERIFIED: tests/test_cli_semantic.py:38-44]

## Security Domain

The service boundary is local stdio. Treat caller SQL and returned transcript text as untrusted. Use only server-controlled table identifiers for schema introspection and route caller input through the single guarded execution path. Ticket #60 implements the enforcement tests. Ticket #58 supplies the public tool descriptions. [CITED: proposal §Non-goals, design §A and §D2, MCP delta §MCP-001 and §MCP-004]

## Validation Architecture

Use a temporary store ingested from the sample corpus with the hash backend, following `main(["ingest", str(DATA), "--embedder", "hash"])`. Exercise the tools via the in-process MCP client and parse the first content item's JSON. Record six separately identifiable cases corresponding to the two linked sections above, taking expected values directly from the delta. [VERIFIED: tests/test_cli_semantic.py:12-23] [CITED: design §D1, MCP delta §MCP-002 and §MCP-003]

| Stage | Proposed check |
|---|---|
| Per task | Add the six cases under a focused module, e.g. `tests/test_mcp_query.py`. Run `uv run pytest -q tests/test_mcp_query.py`. |
| Integration | Use #58's real factory and #60's guarded executor for the public-path tests. While composing helpers, use an ingested fixture and only fixed test SQL. Keep the end-to-end cases active. |
| Phase gate | Run `uv run pytest` and `uv run ruff check .`. The default pytest configuration uses `addopts = "-m 'not model'"`. [VERIFIED: pyproject.toml:31-34] |

The server and execution-boundary implementations are pending in this checkout. Their concrete registration and call signatures must be read when the dependencies integrate. No test or product execution was performed for this research. [CITED: phase assignment]
