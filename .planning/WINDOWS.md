---
schema_version: 1
open_count: 0
waived_count: 0
fixed_count: 3
total_count: 3
last_updated: 2026-12-09T15:19:09.487Z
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
  }
]
````
