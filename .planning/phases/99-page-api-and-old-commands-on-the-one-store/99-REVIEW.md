---
phase: 99-page-api-and-old-commands-on-the-one-store
reviewed: 2026-12-29T18:20:46Z
depth: standard
files_reviewed: 15
files_reviewed_list:
  - src/mnv/api.py
  - src/mnv/cli.py
  - src/mnv/doctor.py
  - src/mnv/find.py
  - src/mnv/http_server.py
  - src/mnv/index.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_server.py
  - src/mnv/retrieval_eval.py
  - src/mnv/search.py
  - src/mnv/web.py
  - tests/test_api.py
  - tests/test_cli_search.py
  - tests/test_path_local.py
  - tests/test_store_selection.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 99 Code Review Report

## Summary

I reviewed the changes since the previous review against D1, API-001, IDX-001, SRCH-001 and ticket 230 comments 5, 10 and 21. Both web routes check length before dispatch. The shared limit leaves CLI queries unrestricted. The second review found no open issues.

## Narrative Findings (AI reviewer)

- WR-01 (collection notice) fixed. Both writers use the quoted directory in `src/mnv/cli.py:761-763`. The command ends at the directory argument. The four cases in `tests/test_store_selection.py:92-104` failed before the fix and passed afterward.
- WR-02 (store selection coverage) fixed. The test table now covers all four evaluation stages in `tests/test_store_selection.py:29-33`. Both server cases query the populated collection through authenticated discovery in `tests/test_store_selection.py:118-147`.

The worker reported 59 passing store selection tests after the fixes.

_Reviewer: gsd-code-reviewer_
