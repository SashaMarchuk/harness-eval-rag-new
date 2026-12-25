---
phase: 43-mcp-tools-on-stdio
plan: "04"
status: complete
subsystem: mcp
requires: ["43-02", "43-03"]
provides: [stdio-client-migration]
requirements-completed: [MCP-001, MCP-002, MCP-005, MCP-006, MCP-007, MCP-008, MCP-009, MCP-011]
completed: 2026-12-25
---

# Phase 43 Plan 04 — Stdio integration

The server registers retrieval handlers against the same store selection used by discovery. The README gives connection and migration examples. The installed CLI and SDK tests exercise the public interface. Legacy vector-only semantics are tested at the helper and CLI boundaries.

| Check | Result |
|---|---|
| Factory and stdio integration, retrieval and SQL | 92 tests passed |
| Enrichment through search and get | Recorded provider replies produced a commitment with the expected person, action and 17-second citation |
| Pagination | Three pages returned all 25 fixture IDs exactly once |
| Collection index subprocess | Both configured collections were found, filtering selected finance, and get returned the window's parent |
| Full offline suite | 2,271 passed and 5 opt-in model tests were deselected |
| Ruff | All checks passed |

The integration commit is `08b12fc`. The documentation commit is `a6a6b95`. The discovery plan also migrated the tests in the two modules it already owned.
