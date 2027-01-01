---
phase: 104
slug: cite-the-matching-passage
status: draft
nyquist_compliant: false
wave_0_complete: false
---

# Phase 104 validation

Run focused hash tests after each task. Task 4 creates the benchmark and model tests before their first run. Use the commands in plans 01 through 03.

| Plan | Task | Check | Pass condition |
| --- | --- | --- | --- |
| 01 | 1 | Command and selector suite | All assertions pass |
| 02 | 2 | API and page suite | All assertions and viewport check pass |
| 02 | 3 | Meeting search tool suite | Both serializers and pagination pass |
| 03 | 4 | Hash benchmark | All rule cases pass |
| 03 | 4 | Cached model | Sample and measured scenarios pass |

| Check | Task | Evidence |
| --- | --- | --- |
| SEM-006 selection, ties and ranking | 1 | test_find.py |
| SEM-006 command output and JSON | 1 | test_cli_find.py, test_cli_search.py |
| SEM-006 English mode | 1–3 | test_bilingual_results.py and adapter tests |
| SEM-006 API and page | 2 | test_api.py, test_web.py, test_web_meeting.py and viewport check |
| SEM-006 tool and pagination | 3 | test_mcp_server.py, test_mcp_search_payload.py |
| SEM-006 Not the greeting and The page opens the right place | 4 | test_citations_model.py |
| SEM-006 Measured | 4 | test_citations.py, one cached run and ranking.md |
| README example | 4 | Sample output comparison |
| Offline suite, lint, specs and paths | Verification | Command results |
| PRC-001 | UI review and shipping | Commit the changed page screenshot during review. Link it in the PR description at shipping. |

Use the page test before the PR exists. Screenshot availability belongs to the later checks.
