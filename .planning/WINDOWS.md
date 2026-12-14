---
schema_version: 1
open_count: 0
waived_count: 0
fixed_count: 9
total_count: 9
last_updated: 2026-12-14T07:21:16.975Z
---

# Broken Windows Ledger

> Cross-phase defect register. With `workflow.windows_enforce` enabled, `/gsd-ship` blocks while `open_count > 0`.
> Waive with `gsd-tools windows waive <id> "<reason>"` (reason required).
> Mark fixed with `gsd-tools windows fixed <id>`.

| id | phase | kind | file | line | description | status | reason | recorded_at | resolved_at |
|----|-------|------|------|------|-------------|--------|--------|-------------|-------------|
| 1 | 24 | deviation | src/mnv/store.py |  | Existing-store append checks backend identity and vector dimension before inserting. | fixed |  | 2026-12-08T22:35:55.180Z | 2026-12-08T22:36:15.040Z |
| 2 | 29 | deviation | src/mnv/mcp_query_safety.py |  | Guarded calls serialize their connection lifetime and include lock wait in the deadline. | fixed |  | 2026-12-09T15:19:01.620Z | 2026-12-09T15:19:09.412Z |
| 3 | 29 | deviation | src/mnv/mcp_query_safety.py |  | The executor disables DuckDB progress output before locking configuration. | fixed |  | 2026-12-09T15:19:01.686Z | 2026-12-09T15:19:09.487Z |
| 4 | 29 | deviation | src/mnv/semantic.py |  | The shared store embedder lookup drains its one-row metadata result before the guarded read. | fixed |  | 2026-12-09T15:26:40.515Z | 2026-12-09T15:26:55.978Z |
| 5 | 29 | deviation | tests/test_console_script.py |  | The exact dependency assertion includes the adopted MCP SDK constraint. | fixed |  | 2026-12-09T15:26:40.672Z | 2026-12-09T15:26:56.074Z |
| 6 | 38 | stub | src/mnv/layers.py |  | utterances.source_line is always NULL until plan 38-05 fills it from the readers | fixed |  | 2026-12-14T06:01:01.795Z | 2026-12-14T06:57:55.793Z |
| 7 | 38 | stub | src/mnv/windows.py |  | a turn over window_max_tokens is one window over budget until plan 38-04 adds the LAY-004 long-turn split | fixed |  | 2026-12-14T06:01:01.846Z | 2026-12-14T06:42:17.873Z |
| 8 | 38 | stub | src/mnv/store.py |  | no openai prefix mismatch check (STO-002 A different prefix) until plan 38-07 | fixed |  | 2026-12-14T06:01:01.897Z | 2026-12-14T07:21:16.975Z |
| 9 | 38 | deviation | tests/test_terms.py |  | Locked-connection extension check uses duckdb_functions() providers, because duckdb_extensions() cannot list the extension folder when external access is disabled. | fixed |  | 2026-12-14T07:09:45.210Z | 2026-12-14T07:09:45.276Z |

````json
[
  {
    "id": 1,
    "kind": "deviation",
    "phase": "24",
    "file": "src/mnv/store.py",
    "line": null,
    "description": "Existing-store append checks backend identity and vector dimension before inserting.",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-08T22:35:55.180Z",
    "resolved_at": "2026-12-08T22:36:15.040Z",
    "milestone": "v4.0"
  },
  {
    "id": 2,
    "kind": "deviation",
    "phase": "29",
    "file": "src/mnv/mcp_query_safety.py",
    "line": null,
    "description": "Guarded calls serialize their connection lifetime and include lock wait in the deadline.",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-09T15:19:01.620Z",
    "resolved_at": "2026-12-09T15:19:09.412Z",
    "milestone": "v5.0"
  },
  {
    "id": 3,
    "kind": "deviation",
    "phase": "29",
    "file": "src/mnv/mcp_query_safety.py",
    "line": null,
    "description": "The executor disables DuckDB progress output before locking configuration.",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-09T15:19:01.686Z",
    "resolved_at": "2026-12-09T15:19:09.487Z",
    "milestone": "v5.0"
  },
  {
    "id": 4,
    "kind": "deviation",
    "phase": "29",
    "file": "src/mnv/semantic.py",
    "line": null,
    "description": "The shared store embedder lookup drains its one-row metadata result before the guarded read.",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-09T15:26:40.515Z",
    "resolved_at": "2026-12-09T15:26:55.978Z",
    "milestone": "v5.0"
  },
  {
    "id": 5,
    "kind": "deviation",
    "phase": "29",
    "file": "tests/test_console_script.py",
    "line": null,
    "description": "The exact dependency assertion includes the adopted MCP SDK constraint.",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-09T15:26:40.672Z",
    "resolved_at": "2026-12-09T15:26:56.074Z",
    "milestone": "v5.0"
  },
  {
    "id": 6,
    "kind": "stub",
    "phase": "38",
    "file": "src/mnv/layers.py",
    "line": null,
    "description": "utterances.source_line is always NULL until plan 38-05 fills it from the readers",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-14T06:01:01.795Z",
    "resolved_at": "2026-12-14T06:57:55.793Z",
    "milestone": "v7.0"
  },
  {
    "id": 7,
    "kind": "stub",
    "phase": "38",
    "file": "src/mnv/windows.py",
    "line": null,
    "description": "a turn over window_max_tokens is one window over budget until plan 38-04 adds the LAY-004 long-turn split",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-14T06:01:01.846Z",
    "resolved_at": "2026-12-14T06:42:17.873Z",
    "milestone": "v7.0"
  },
  {
    "id": 8,
    "kind": "stub",
    "phase": "38",
    "file": "src/mnv/store.py",
    "line": null,
    "description": "no openai prefix mismatch check (STO-002 A different prefix) until plan 38-07",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-14T06:01:01.897Z",
    "resolved_at": "2026-12-14T07:21:16.975Z",
    "milestone": "v7.0"
  },
  {
    "id": 9,
    "kind": "deviation",
    "phase": "38",
    "file": "tests/test_terms.py",
    "line": null,
    "description": "Locked-connection extension check uses duckdb_functions() providers, because duckdb_extensions() cannot list the extension folder when external access is disabled.",
    "status": "fixed",
    "reason": "",
    "recorded_at": "2026-12-14T07:09:45.210Z",
    "resolved_at": "2026-12-14T07:09:45.276Z",
    "milestone": "v7.0"
  }
]
````
