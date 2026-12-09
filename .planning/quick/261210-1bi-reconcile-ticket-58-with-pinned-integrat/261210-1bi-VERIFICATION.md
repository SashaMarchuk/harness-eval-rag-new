---
status: passed
---
# Worker verification

- Offline locked sync resolved 55 packages and checked 51 installed packages. The isolated interpreter imported this checkout's installed module with MCP SDK 2.3.0. Ruff passed.
- Focused pytest selection passed 22 cases with 50 deselected. It exercised installed stdio, four read-only tools, JSON, live ingest, active guarded reads, executor diagnostics, queue timeout, invalid dimensions, ambiguous IDs and literal meeting IDs. A separate hash-store probe verified the invalid UTF-8 rejection and TypeError cause.
- Default pytest collected 694 cases. All 692 selected tests passed in 109.21 seconds, with two opt-in model cases deselected. The harness granted the heavy full-test-suite slot with a 120-second wait and confirmed release after pytest.
- Compared overlapping tests by assertion and parameter value. Integration includes the mixed-parameter checksum case inside its wider rejection matrix. Both tips' prior phase and quick records match their tree objects. Shared source, package and lock files, README, .github, .harness, .codex and OpenSpec match c288393. Both parent diffs passed the whitespace check.
