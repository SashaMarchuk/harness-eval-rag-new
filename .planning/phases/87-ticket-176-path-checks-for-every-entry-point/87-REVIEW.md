---
phase: 87-ticket-176-path-checks-for-every-entry-point
reviewed: 2026-12-28T02:39:00Z
depth: standard
files_reviewed: 32
files_reviewed_list:
  - src/mnv/api.py
  - src/mnv/audit.py
  - src/mnv/build.py
  - src/mnv/catalog.py
  - src/mnv/cli.py
  - src/mnv/command_provider.py
  - src/mnv/doctor.py
  - src/mnv/enrich.py
  - src/mnv/enrich_cache.py
  - src/mnv/eval.py
  - src/mnv/find.py
  - src/mnv/http_server.py
  - src/mnv/index.py
  - src/mnv/ingest.py
  - src/mnv/manifest.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_server.py
  - src/mnv/path_checks.py
  - src/mnv/retrieval_eval.py
  - src/mnv/role_chat.py
  - src/mnv/routing.py
  - src/mnv/search.py
  - src/mnv/semantic.py
  - src/mnv/sources.py
  - src/mnv/store.py
  - src/mnv/upload.py
  - tests/test_cli_add.py
  - tests/test_cli_sync.py
  - tests/test_path_checks.py
  - tests/test_path_local.py
  - tests/test_path_requests.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found
---

# Phase 87: Code Review Report

## Narrative Findings (AI reviewer)

Reviewed the changes for SEC-003 against ticket 176, comment 3. Traced file discovery, cache access, store selection, HTTP routes and MCP calls through the checks and their tests.

## Warnings

### WR-01: Database links can hide an external sidecar

**File:** `src/mnv/manifest.py:109`, `src/mnv/catalog.py:56`, `src/mnv/store.py:38`

**Issue:** The checks covered sidecars next to the requested file only. An internal link to a nested database leaves the target's journal or write-ahead log unchecked. The manifest snapshot opens the resolved target directly. The new database test reproduced the missing refusal before the fix.

**Fix:** Check both sets of names before returning the original database path. Exercise the manifest, catalog and store with an internal link and an external sidecar under the audit hook.
