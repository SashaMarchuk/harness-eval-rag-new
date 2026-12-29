---
phase: 99-page-api-and-old-commands-on-the-one-store
reviewed: 2026-12-29T19:13:39Z
depth: standard
files_reviewed: 19
files_reviewed_list:
  - src/mnv/sources.py
  - src/mnv/store.py
  - tests/test_cli_index.py
  - tests/test_path_local.py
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

I reviewed the changes since the previous review against D1, API-001, IDX-001, SRCH-001 and ticket 230 comments 5, 10 and 21. Both web routes check length before dispatch. The shared limit leaves CLI queries unrestricted. The latest review covered the folder discovery change and its fix. No findings remain open.

## Narrative Findings (AI reviewer)

- WR-01 (collection notice) fixed. Both writers use the quoted directory in `src/mnv/cli.py:761-763`. The command ends at the directory argument. The four cases in `tests/test_store_selection.py:92-104` failed before the fix and passed afterward.
- WR-02 (store selection coverage) fixed. The test table now covers all four evaluation stages in `tests/test_store_selection.py:29-33`. Both server cases query the populated collection through authenticated discovery in `tests/test_store_selection.py:118-147`.

- WR-03 (legacy file through a link) fixed under IDX-001. A link named alias.json bypassed the filename check. The read guard failed for both writers in both directories. Store discovery now checks the target after containment validation. Direct file ingestion uses the same check. Sync already skips links.

The focused run passed 100 tests across test_cli_index.py, test_path_local.py and test_store_selection.py. The path tests confirm the skip labels and their order under D1.

_Reviewer: gsd-code-reviewer_
