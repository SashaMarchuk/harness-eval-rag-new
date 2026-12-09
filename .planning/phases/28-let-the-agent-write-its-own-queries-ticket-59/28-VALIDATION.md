---
phase: 28
slug: let-the-agent-write-its-own-queries-ticket-59
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-09
---

# Phase 28 validation strategy

Use pytest with the project's pyproject.toml configuration and offline fixture in tests/conftest.py. During execution, ingest the three data/ transcripts into a temporary store with the hash embedder and query it through the real in-process MCP client.

| Check | Source | Observation |
|---|---|---|
| Schema catalogue | MCP-002, scenario 1 | Compare names, types and counts to DuckDB, inspect every description, check stored backend and limits. |
| Published SQL | MCP-002, scenarios 2–3 | Run every published example, check each response and identify a query using both ranking functions. |
| Caller SQL | MCP-003, scenarios 1–2 | Compare complete projections and ordered results with the ranking and aggregation examples in the delta. |
| Vector display | MCP-003, scenario 3 | Inspect the returned embedding cell and exercise the length and type boundaries. |

Run the focused client tests after each task and the full offline suite and lint after the phase. The execution plan names the test modules and commands. All six scenarios can be automated. The public client checks require the MCP-001 server and the MCP-004 guarded executor. Test execution and sign-off are pending.
