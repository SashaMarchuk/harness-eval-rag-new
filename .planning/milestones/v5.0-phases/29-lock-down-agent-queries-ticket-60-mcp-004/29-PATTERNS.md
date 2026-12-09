# Phase 29 pattern map

Mapped 2026-12-09. [MCP-004 scenarios](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-004-query-safety-limits) define acceptance.

## File Classification

| Planned file | Role | Data flow | Closest tracked analog | Match |
|---|---|---|---|---|
| Existing upstream module owning `run_query` (path pending MCP-003 integration) | service | request-response | `src/mnv/semantic.py` | Partial, DuckDB connection and embedding |
| `tests/test_mcp_query_safety.py` (proposed) | test | request-response | `tests/test_cli_semantic.py` | Partial, public entry point and real offline store |

## Pattern Assignments

**Query service.** Use the store path, missing-store diagnostic and connection lifetime in `src/mnv/semantic.py:33–36`. Apply MCP-specific configuration at the upstream connection site.

```python
path = store_dir / STORE_FILE
if not path.exists():
    raise StoreError("semantic store missing; run mnv ingest first")
with duckdb.connect(str(path), read_only=True) as conn:
```

Lines 37–43 of the same file resolve the backend from stored metadata and preserve the cause of a model-load failure. The existing MCP-003 UDF and serializer should own the corresponding phase 29 changes. The semantic search function's `fetchall()` and final slice serve its ranking algorithm and provide no bounded-fetch pattern.

**Client tests.** Use the upstream MCP client fixture when integrated. For preparing its database, `tests/test_cli_semantic.py:12,18–23` shows how to use the shipped transcripts in a temporary working directory.

```python
monkeypatch.chdir(tmp_path)
assert main(["ingest", str(DATA), "--embedder", "hash"]) == 0
capsys.readouterr()
return tmp_path / "index"
```

## Shared Patterns

The autouse fixture in `tests/conftest.py:4–8` selects the hash embedder and enables Hugging Face offline mode for ordinary tests. The client fixture can inherit both environment settings.

## No Analog Found

This checkout has no tracked MCP Python module or MCP client test. Confirm the handler, UDF, serializer and client fixture locations in the integrated MCP-003 revision before assigning implementation paths. There is no verified local example for interrupt cleanup or SDK tool-error formatting.
