# Phase 28 pattern map

Mapped on 2026-12-09 for MCP-002 and MCP-003. The two new filenames below are planning suggestions. The server module is an integration point owned by #58.

<canonical_refs>

- `openspec/changes/add-mcp-retrieval/proposal.md`
- `openspec/changes/add-mcp-retrieval/design.md` (§D1–D3)
- `openspec/changes/add-mcp-retrieval/specs/mcp/spec.md` (MCP-002, MCP-003 and the adjacent MCP-004 interface)

</canonical_refs>

## File Classification

| File | Role | Data flow | Closest tracked analog | Match |
|---|---|---|---|---|
| `src/mnv/mcp_query.py` | service | request-response, transform | `src/mnv/semantic.py` | Partial, store-backed query embedding |
| `src/mnv/mcp_server.py` (#58 integration) | controller | request-response | Await #58 registration | No current MCP analog |
| `tests/test_mcp_query.py` | test | request-response | `tests/test_cli_semantic.py`, `tests/test_store.py` | Role match, sample corpus and database assertions |

## Pattern Assignments

### Schema discovery and formatting

`tests/test_store.py:55–97`, `test_reopened_store_has_exact_schema_and_layer_records`, demonstrates live table enumeration (line 70), column introspection (line 74) and the Python representation of a fixed array (line 97).

```python
columns = conn.execute(f"DESCRIBE {table}").fetchall()
```

Use the four product table names from `src/mnv/store.py:30–65`, `_create_schema`, as trusted identifiers for internal introspection and counts. Key the column descriptions by table and column. Obtain the types from DuckDB. For result formatting, the DDL distinguishes string lists such as `segment_ids` from fixed float arrays such as `embedding`. Apply vector abbreviation to the individual cell before #60 measures the serialized response.

### Query embedding

`src/mnv/semantic.py:18,36–43`, `_BACKENDS` and `semantic_search`, resolve the backend from persisted metadata, guard an unknown name and preserve the cause of model-loading errors.

```python
row = conn.execute("SELECT value FROM store_info WHERE key = 'embedder'").fetchone()
if not row or row[0] not in _BACKENDS:
    raise StoreError("unknown embedder in store")
```

Share the stored-name lookup with the existing CLI. The expression `get_embedder(_BACKENDS[row[0]]).embed([query])[0]` on line 41 supplies one vector. For the SQL function, adapt that value to a Python sequence and use the persisted dimension for its DuckDB return type. The module's Python scoring loop and unrestricted reads of fixed application SQL have a different purpose.

### Public-path tests

`tests/test_cli_semantic.py:18–23`, fixture `store`, builds an isolated corpus with `main(["ingest", str(DATA), "--embedder", "hash"])`. Lines 38–44 exercise stored backend selection by setting a conflicting environment value and making unexpected model construction fail. Use that corpus with #58's in-process client to check the serialized tool response. Run the examples obtained from the actual schema response through the same public query tool.

## Shared Patterns

`src/mnv/store.py:187–197` reads metadata with `dict(conn.execute("SELECT key, value FROM store_info").fetchall())`. Reuse this approach for the name and integer dimension on the caller-owned connection. Source the schema's limit values from the same boundary used by #60.

## No Analog Found

The tracked source currently has no MCP registration, bounded client-SQL executor or SQL UDF registration. Use #58's server and #60's guarded execution interface when integrated. Keep caller SQL behind that interface, including calls made by the example tests. The research and canonical design identify these dependencies without specifying their eventual Python signatures.

## Metadata

Search scope was tracked Python source and tests under `src/mnv/` and `tests/`. Four tracked files supplied the excerpts and symbol references.
