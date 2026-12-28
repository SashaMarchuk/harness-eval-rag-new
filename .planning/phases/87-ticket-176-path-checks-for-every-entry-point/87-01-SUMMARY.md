---
phase: 87-ticket-176-path-checks-for-every-entry-point
plan: "01"
status: complete
requirements-completed: [SEC-003]
---

# Ticket 176 path checks

Commit b58ab83 implements the three tasks in the path checks plan. The local tests cover discovery and explicit paths. The derived path tests cover the cache, manifest, collections, database files, staging and archive readers. The request tests exercise both HTTP services and the MCP tools.

The implementation follows ticket 176, comment 3. Two regression tests now cover the changed behavior for direct file links and links to external caches. Drive display titles retain their existing handling. The existing configuration validators cover source and collection names. The HTML and JSON meeting routes share one check. Neither service exposes file uploads or a static mount.

The audit hook detected the deliberate outside reads. The refusal tests checked the log and verified the sentinel contents. The native SQL test checked the database refusal. The README documents the local and request boundaries.

- The three path test modules passed all 17 tests.
- The offline suite passed 3,770 tests with one expected failure and five deselected model tests.
- Ruff passed. Strict OpenSpec validation passed all 26 items.
- The assigned branch stayed in use. Shared milestone state remains with the parallel lanes.
