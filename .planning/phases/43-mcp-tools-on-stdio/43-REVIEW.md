---
phase: 43-mcp-tools-on-stdio
reviewed: 2026-12-25T10:31:14Z
depth: standard
files_reviewed: 18
files_reviewed_list:
  - README.md
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/find.py
  - src/mnv/mcp_describe.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_query.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_server.py
  - tests/conftest.py
  - tests/test_config.py
  - tests/test_find.py
  - tests/test_mcp_fetch_payload.py
  - tests/test_mcp_query.py
  - tests/test_mcp_retrieval.py
  - tests/test_mcp_search_payload.py
  - tests/test_mcp_server.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 43 stdio code review

## Summary

Re-review closed all five blockers and both warnings. The four fix commits end at `91791d7` (retrieval compatibility and citation fixes). Static inspection covered the changed implementation and regression tests. The full offline suite passed 2,276 tests with five opt-in model tests deselected. Ruff passed.

## Narrative Findings (AI reviewer)

No open findings in the reviewed fixes.

## Disposition of prior findings

| Finding | Disposition | Implementation and regression evidence |
| --- | --- | --- |
| CR-01 — Cross-segment citations | Fixed | The endpoint lookup at `src/mnv/mcp_fetch.py:163` uses the meeting and ordinal. The search-to-get test at `tests/test_mcp_fetch_payload.py:157` checks both endpoints and the original parent segment for all three enriched types. |
| CR-02 — Full passages in concise results | Fixed | The formatter at `src/mnv/mcp_fetch.py:188` clips duplicate text fields. The enriched-item test checks both text representations and compares the detailed response with the original passage. |
| CR-03 — Stale SQL discovery | Fixed | Tool listing at `src/mnv/mcp_server.py:38` reads the current embedder. Describe uses its current connection, and SQL execution checks again. The replacement test at `tests/test_mcp_server.py:102` covers both transitions through a connected client. |
| CR-04 — Utterance ordering | Fixed | Meeting citations and utterance neighbours use the shared ordering rule at `src/mnv/mcp_fetch.py:127`. The test at `tests/test_mcp_fetch_payload.py:120` checks time order, ties and a missing timestamp. |
| CR-05 — Speaker counts for repeated titles | Fixed | The example at `src/mnv/mcp_query.py:126` groups by meeting ID and title. The test at `tests/test_mcp_query.py:289` checks separate counts for two meetings titled “Team sync”. |
| WR-01 — Persistent network hook in pytest | Fixed | The fixture at `tests/conftest.py:148` installs the fake provider with pytest's reversible monkeypatch. Only child processes load the generated startup hook. The concurrency test uses the new fixture. |
| WR-02 — Older store retrieval | Fixed | The lookup at `src/mnv/mcp_fetch.py:245` checks available tables and selects compatible projections. The test at `tests/test_mcp_fetch_payload.py:142` follows child and parent links in a format 1 store. |
