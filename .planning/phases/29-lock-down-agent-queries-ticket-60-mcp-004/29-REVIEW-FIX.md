---
phase: "29"
fixed_at: 2026-12-09T15:36:43.355871+00:00
review_path: .planning/phases/29-lock-down-agent-queries-ticket-60-mcp-004/29-REVIEW.md
iteration: 2
findings_in_scope: 5
fixed: 5
skipped: 0
status: all_fixed
---

# Phase 29 code review fixes

## Fixed Issues

### WR-01: A second reader keeps locked settings and the callback alive

Commit `d9c25fe` locks configuration when opening the database and uses a child connection with progress printing disabled. Cleanup discards the unread cursor tail before removing the callback. The overlapping-reader regression checks the catalog after successful and failed requests. The bounded-fetch and subprocess tests check the fetch limit and clean stdout.

### WR-02: The public deadline excludes worker queue time

Commit `a072635` starts the deadline in the tool handler. The worker uses the remaining time for both its lock and interrupt. A test occupies the only executor slot and checks that the queued request times out while that slot is still occupied. The real DuckDB interrupt and follow-up query have separate coverage. A Python embedding callback already in progress can finish after the client receives its timeout.

### WR-03: DuckDB diagnostics can exceed the response cap

Commit `3480e33` reserves space for the SDK prefix when returning a diagnostic. A client test checks that an oversized identifier still produces a recognizable binder error within the character budget.

### WR-04: Some result cells prevent a valid JSON response

Commit `098417c` rejects unrepresentable cell values with a categorized diagnostic. Client tests cover a non-finite double and a map keyed by dates.

### WR-05: Some statement extraction failures are labeled execution errors

Commit `2b2b8a9` handles DuckDB exceptions and invalid UTF-8 at the parser boundary. Regression cases check mixed parameter styles and malformed Unicode, including the store digest after rejection.
