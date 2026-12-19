# Phase 48 research — MCP query embedding prefixes

## User Constraints

Use the current store spec as the canonical reference for [STO-002](../../../openspec/specs/store/spec.md#requirement-sto-002-re-ingest-is-idempotent). The roadmap links this phase directly to that spec. [VERIFIED: .planning/ROADMAP.md:128-132]

## Summary

The direct callback calls `load_openai_store_embedder(name, str(dimension), role)`. The isolated worker calls the same loader with only the corresponding three arguments. The loader performs its prefix check only when supplied stored metadata. The guarded executor builds its own callback independently of the direct factory. Fix both data paths. [VERIFIED: src/mnv/mcp_query.py:165-185] [VERIFIED: src/mnv/mcp_query_safety.py:105-110] [VERIFIED: src/mnv/mcp_embed_worker.py:19-27] [VERIFIED: src/mnv/semantic.py:78-94]

## Architectural Responsibility Map

| Owner | Recommended task |
|---|---|
| Store reader | Snapshot the two stored values while the connection is available, before DuckDB executes the UDF. Filter to the remote alias. |
| Direct embedding callback | Capture the snapshot and pass it to the loader when embedding is actually requested. Preserve backend cleanup. |
| Guarded executor | Capture the same snapshot and pass it along with the existing setup over the worker pipe. Keep the parent model/dimension check, slot accounting, timeout and lazy worker startup. |
| Worker | Pass stored prefixes separately from role options into the existing loader. |

The current setup transports `"name"`, `"dimension"` and `"options"` over stdin before query text. The worker reconstructs the effective role from options. [VERIFIED: src/mnv/mcp_query_safety.py:185-224] [VERIFIED: src/mnv/mcp_embed_worker.py:19-28]

## Standard Stack

Use the existing Python, DuckDB, pytest and mocked HTTP transport. No package installation is necessary for the change. The established cross-process fixture installs `httpx.MockTransport(handler)` in the subprocess bootstrap and clears the ingest request log. [VERIFIED: tests/conftest.py:94-108,140-171]

## Architecture Patterns

Use a small shared stored-prefix reader in the semantic module. Reuse it in semantic search and both MCP callers. Preserve the distinction between a missing row and an empty configured prefix. Current comparison uses `stored = prefixes.get(key)` and `configured = role.options.get(key, "")` for `("document_prefix", "query_prefix")`. [VERIFIED: src/mnv/semantic.py:62-75,103-105,123-137]

## Don't Hand-Roll

Reuse the semantic loader for validation, diagnostics, and ordering. It checks identity and prefixes before `get_embedder("openai", role=role, quiet=quiet)`, which performs the dimension probe. [VERIFIED: src/mnv/semantic.py:78-100]

## Common Pitfalls

- Reading DuckDB inside the UDF introduces a second query on the connection that is already executing the original statement. Capture metadata before registering the callback. The existing callback runs during `connection.execute(statement)`. [VERIFIED: src/mnv/mcp_query_safety.py:133-165]
- A mismatch test that stubs out the entire loader skips the comparison under test. Patch transport or provider construction beneath it for the direct callback. The subprocess fixture installs its mock in a child interpreter, so it does not instrument an in-process direct callback. [VERIFIED: tests/conftest.py:94-108,140-146]
- Eager validation at query construction changes plain SQL behavior. The existing model-mismatch test first runs `SELECT 1 AS ok` successfully, then calls embedding and asserts `settings.requests() == []`. [VERIFIED: tests/test_mcp_query.py:417-425]

## Code Examples

Use the existing semantic call as the implementation reference. Its keyword argument is `prefixes={key: info.get(key) for key in ("document_prefix", "query_prefix")}`. Construct this from stored metadata independently of the configured role. [VERIFIED: src/mnv/semantic.py:123-137]

## Validation Architecture

| STO-002 test seam | Evidence to collect |
|---|---|
| Direct factory and returned callback | Parameterize the changed key. Change just one stored or configured value while the other key, model and dimension match. Assert the error names that key and that the in-process mock records zero requests, including probes. Add a matched control that exercises the callback and records the prefixed query. |
| Public guarded query through stdio | Exercise both keys independently through the real worker path. Include changes on the stored and configured sides across the regression matrix. Assert a successful ordinary SELECT, an embedding error naming the changed key and an empty request log. Use the existing guarded success case as the positive control. |
| Existing behavior | Run local lazy loading, shared slots, timeout cleanup, model mismatch and matched remote query tests. |

The guarded positive control checks reply width and similarity as well as `[["dimension probe"], ["query: billing"]]`. The direct local positive control registers the returned callback with DuckDB and checks the resulting vector. [VERIFIED: tests/test_mcp_query.py:263-285,362-388]

Suggested quick command: `uv run pytest tests/test_mcp_query.py -k 'prefix or uses_store_dimension or loads_the_stored_backend_lazily'`. Run `uv run pytest` and `uv run ruff check .` for the phase gate. Write the regression cases first and observe their failures against the original paths. [VERIFIED: AGENTS.md:7-16]

## Security Domain

Treat the outbound provider call as the disclosure boundary. Retain the existing MCP error wrapper and credential-redaction assertion, role-option allowlist, process isolation and worker cleanup. [VERIFIED: tests/test_mcp_query.py:347-359] [VERIFIED: src/mnv/mcp_query_safety.py:185-218]

## Project Constraints (from AGENTS.md)

- Use the repository's uv commands. Preserve offline defaults, the pinned production model and cached-only model tests. Add tests for every change and retain all existing coverage. [VERIFIED: AGENTS.md:7-16]
- Keep changes ticket-specific, use portable paths, and write English PRs and code comments. Supply PR media for changes to user-visible pages. [VERIFIED: AGENTS.md:15-19]
- Keep requirement text in OpenSpec. Read the spec, preserve its IDs, follow the milestone lookup and canonical-reference rules, and implement through GSD. Archive only after merge. [VERIFIED: AGENTS.md:21-26]
