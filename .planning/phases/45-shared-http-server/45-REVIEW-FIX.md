---
phase: 45-shared-http-server
fixed_at: 2026-12-25T12:39:20Z
review_path: .planning/phases/45-shared-http-server/45-REVIEW.md
iteration: 1
findings_in_scope: 4
fixed: 4
skipped: 0
status: all_fixed
---

# Phase 45 Code Review Fix Report

**Fixed at:** 2026-12-25T12:39:20Z
**Source review:** .planning/phases/45-shared-http-server/45-REVIEW.md
**Iteration:** 1

All four findings from the first review were resolved.

## Fixed Issues

### CR-01: A valid multilingual response becomes HTTP 413

**Files modified:** `src/mnv/http_server.py`, `tests/test_http_limits.py`

The guard used byte length as a character count. The revised guard decodes the response when the byte length exceeds the limit. The regression covers a multilingual result within the cap and an oversized request ID.

### CR-02: A long title removes the search continuation

**Files modified:** `src/mnv/http_limits.py`, `tests/test_http_limits.py`

An oversized title forced the fallback to drop the page and cursor. The trimmer now shortens titles as well as transcript text. The regression follows the cursor to a distinct hit.

### WR-01: A worker deadline can produce a generic tool error

**Files modified:** `src/mnv/http_server.py`, `src/mnv/mcp_search.py`, `tests/test_http_limits.py`

The search handler caught timeouts as operating system errors. It now propagates the worker timeout. The shared handler recognizes the SDK wrapper and returns a retry hint. The regression raises a timeout in the worker.

### WR-02: Audit metadata can list collections the search did not use

**Files modified:** `src/mnv/http_server.py`, `src/mnv/mcp_search.py`, `tests/test_http_audit.py`

Raw argument inspection missed JSON-encoded lists. Search now records the validated list. The regression checks both collection fields in the audit entry.

## Declined SDK concern

The SDK indexes request streams by string ID in `mcp/server/streamable_http.py:642`. Duplicate IDs, numeric and string IDs with the same spelling, or the reserved `_GET_stream` key can collide within one session. The session belongs to one principal. Duplicate IDs violate MCP. Handling the remaining collisions requires transport changes outside this phase.

## Verification

The first re-review checked the implementation and regression cases in the ticket worktree. The step result records the repository checks.

---

_Iteration 1 reviewed 2026-12-25T12:39:20Z._
