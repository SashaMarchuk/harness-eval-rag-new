# Phase 30 pattern map

Mapped 2026-12-09 against four tracked files. Scope comes from [MCP-005 and MCP-006](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-005-semantic-search-tool).

## File classification

| Implementation file | Role | Data flow | Closest tracked analog | Match |
|---|---|---|---|---|
| `src/mnv/semantic.py` | service | transform | same file, lines 12–51 | exact |
| `src/mnv/mcp_retrieval.py` (suggested) | controller | request-response | `src/mnv/cli.py`, lines 128–154 | partial, adapter logic |
| `src/mnv/mcp_server.py` (phase 27) | provider | request-response | see dependency below | none locally |
| `tests/test_mcp_retrieval.py` | test | request-response | `tests/test_cli_semantic.py`, lines 18–23 and 86–97 | role match |

## Pattern assignments

- **Ranking.** In `src/mnv/semantic.py` lines 44–51, retain `score = float(np.dot(vector, query_vector))`, `hits.sort(key=lambda hit: (-hit.score, hit.item_id))` and the final slice. Extend the existing projections with native speaker and relationship fields. Bind the optional meeting filter in the projection before ranking.
- **Tool adapter.** The four-argument call in `src/mnv/cli.py` line 136 remains the compatibility reference. Lines 149–153 separate presentation from ranking and call `format_time(hit.start_seconds)`. Build the MCP response from the original hit and use that time helper directly. Preserve the CLI's meeting title and segment speaker display.
- **Fetch.** Use explicit projections from the schema in `src/mnv/store.py` lines 33–65. Follow its bound lookup in lines 208–210, `"SELECT source_sha256 FROM meetings WHERE meeting_id = ?", [meeting_id]`. Follow stored foreign keys for parents and iterate the stored child ID array when assembling child rows.
- **Tests.** Reuse the hash-ingested sample corpus from `tests/test_cli_semantic.py` lines 18–23. Its CLI parity oracle in line 97 is `[line.split("\t")[2] for line in capsys.readouterr().out.splitlines()]`. Compare that list directly with SDK result IDs on the same store. The tied query in lines 95–97 also exercises the meeting filter at limit one.

## Shared patterns

`src/mnv/semantic.py` lines 33–43 use `with duckdb.connect(str(path), read_only=True) as conn:` and translate model loading failures with `raise StoreError(str(exc)) from exc`. Keep each fetch and expansion on one scoped connection. Translate expected failures at the MCP boundary using the error contract linked above.

## No analog found

The current worktree has no tracked MCP factory or SDK client test. At integration, extend phase 27's factory and reuse its in-process client lifetime. The [phase research](30-RESEARCH.md#code-examples) records the reference snapshot and example.
