---
phase: 29-lock-down-agent-queries-ticket-60-mcp-004
reviewed: 2026-12-09T15:33:35.004249+00:00
depth: standard
files_reviewed: 8
files_reviewed_list:
  - pyproject.toml
  - uv.lock
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_server.py
  - src/mnv/semantic.py
  - tests/test_console_script.py
  - tests/test_mcp_query_safety.py
  - tests/test_mcp_query_safety_core.py
findings:
  critical: 0
  warning: 4
  info: 0
  total: 4
  necessity: 0
status: issues_found
---

# Phase 29 code review

### WR-01 — A second reader keeps locked settings and the callback alive

In `execute_query`, each connection issues SET before locking configuration. With another compatible read-only connection held open, the second guarded read fails at SET because the database instance is already locked. The Python function registration also outlives its connection on that shared instance. Configure the guarded instance on open and remove the request-owned function on every exit after registration. Verify consecutive calls with an overlapping reader.

### WR-02 — The public deadline excludes worker queue time

The deadline starts inside the worker. An MCP request can spend its entire budget in the default executor queue and still start fresh. A slow Python embedding callback can also delay the client response after DuckDB receives the interrupt. Start the deadline in the public handler, use it for lock acquisition and the interrupt, and enforce it while awaiting the worker.

### WR-03 — DuckDB diagnostics can exceed the response cap

`run_query` sends the complete exception, including any long identifier cited in a diagnostic. Bound the client-visible error text, accounting for the SDK prefix and preserving the error category and start of the diagnostic.

### WR-04 — Some result cells prevent a valid JSON response

The serializer permits non-finite float tokens, which strict JSON readers reject. Some DuckDB maps also have keys the JSON encoder cannot encode. Return a bounded, categorized tool error for values that cannot be represented in JSON. Verify at the client boundary.
