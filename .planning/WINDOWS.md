---
schema_version: 1
open_count: 0
waived_count: 0
fixed_count: 1
total_count: 1
last_updated: 2026-12-08T22:36:15.040Z
---

# Broken Windows Ledger

> Cross-phase defect register. With `workflow.windows_enforce` enabled, `/gsd-ship` blocks while `open_count > 0`.
> Waive with `gsd-tools windows waive <id> "<reason>"` (reason required).
> Mark fixed with `gsd-tools windows fixed <id>`.

| id | phase | kind | file | line | description | status | reason | recorded_at | resolved_at |
|----|-------|------|------|------|-------------|--------|--------|-------------|-------------|
| 1 | 24 | deviation | src/mnv/store.py |  | Existing-store append checks backend identity and vector dimension before inserting. | fixed |  | 2026-12-08T22:35:55.180Z | 2026-12-08T22:36:15.040Z |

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
  }
]
````
