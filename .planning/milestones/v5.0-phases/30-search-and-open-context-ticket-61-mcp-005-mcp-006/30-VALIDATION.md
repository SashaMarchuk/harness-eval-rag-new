---
phase: "30"
slug: search-and-open-context-ticket-61-mcp-005-mcp-006
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-09"
---

# Phase 30 validation strategy

Use the offline hash fixture from tests/conftest.py, a temporary DuckDB store, and the production ingest, CLI and MCP client entry points. The [MCP delta](../../../openspec/changes/add-mcp-retrieval/specs/mcp/spec.md#requirement-mcp-005-semantic-search-tool) supplies the scenario inputs and expected outputs.

| Coverage | Automated evidence during execution |
|---|---|
| MCP-005 ranking and metadata | Run the existing CLI tests together with new hash-store tests covering tied scores, stored backend selection, layer projections and meeting filtering before the limit. |
| MCP-006 store traversal | Compare related IDs to the stored arrays, including a case where source order differs from time order. Check the projection at every level. |
| MCP-005 and MCP-006 client contract | Connect an in-process SDK client to the phase 27 production factory. Compare returned IDs with the actual CLI, pass a returned ID to fetch, exercise all named delta scenarios and inspect the SDK error flag and text. |

Run each task's focused pytest command after its changes. Run `uv run pytest` and `uv run ruff check .` after each wave. Test setup belongs to the first task that uses it. Keep the SDK checks mandatory once the phase 27 factory and dependency are integrated. Record their status as pending until exercised.
