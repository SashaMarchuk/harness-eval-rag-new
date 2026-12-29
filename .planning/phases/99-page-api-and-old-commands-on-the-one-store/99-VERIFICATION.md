---
phase: 99-page-api-and-old-commands-on-the-one-store
verified: 2026-12-29T16:44:19Z
status: human_needed
score: 13/13 must-haves verified
covered_files: [".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-01-PLAN.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-01-SUMMARY.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-02-PLAN.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-02-SUMMARY.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-03-PLAN.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-03-SUMMARY.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-04-PLAN.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-04-SUMMARY.md","README.md","src/mnv/api.py","src/mnv/cli.py","src/mnv/demo.py","src/mnv/doctor.py","src/mnv/find.py","src/mnv/index.py","src/mnv/search.py","src/mnv/store.py","src/mnv/web.py","tests/test_api.py","tests/test_api_meeting.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_help.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_search.py","tests/test_cli_serve.py","tests/test_console_script.py","tests/test_demo.py","tests/test_index.py","tests/test_null_display.py","tests/test_path_checks.py","tests/test_path_local.py","tests/test_reader_limits.py","tests/test_search.py","tests/test_web.py","tests/test_web_meeting.py"]
covered_digest: "v4:sha256:9b185044ce21d97b2c314e0a42bea5ed053df5c9c093f253765f1ded5b45515f"
behavior_unverified: 0
overrides_applied: 0
human_verification:
  - test: Inspect the pull request description for PRC-001.
    expected: The changed page screenshot appears in the description.
    why_human: The pull request comes after verification.
---

# Phase 99 verification

Initial verification of the four plans. The roadmap lists three IDs and no separate success criteria. The records below refer to the plan checks in order. The parent worker runs the full suite and independent request probes.

## Observable truths

| Plan and check | Status | Evidence |
| --- | --- | --- |
| 01.1 IDX-001 | Verified | tests/test_cli_index.py test_index_sample_data compares the three source rows and checks file absence. |
| 01.2 IDX-001 | Verified | cli.py:879–898 counts both tables after ingestion. test_index_sample_data compares all output lines with SQL counts. test_index_counts_whole_store exercises repeated ingestion. |
| 01.3 IDX-001, ONB-002 | Verified | test_index_then_offline_doctor passed. test_legacy_file_untouched guards file opens, checks bytes and counts the info line. |
| 01.4 SRCH-001 | Verified | tests/test_cli_search.py test_search_outage_cites_incident_retro_first checks the first result. test_search_matches_find_status passed with three ordered pairs. |
| 01.5 SRCH-001 | Verified | cli.py:901–918 passes the first speaker, time and snippet to search.py:102. test_search_prints_best_first_with_citations and test_search_no_match_prints_message cover output and exit status. |
| 02.1 API-001 | Verified | tests/test_api.py test_scenario_charged_twice_finds_weekly_sync_first and test_bad_q_returns_400 exercise api.py:154–166. |
| 02.2 API-001 | Verified | test_status_page_matches_find_order_and_times compares three ordered pairs at 5 and 6. The 5 case passed independently. tests/test_web.py:109–124 compares the rendered rows with API and CLI data. |
| 02.3 API-001, API-002 | Verified | tests/test_api.py:37–75 compares complete JSON objects. tests/test_api_meeting.py test_docx_and_markdown_searches_open_ordered_utterances passed. |
| 02.4 API-001 | Verified | cli.py:1106–1116 gates listener startup. tests/test_cli_serve.py:15–72 checks the exact line count, message, return code and absence of listener calls. |
| 03.1 IDX-001, ONB-001 | Verified | The only production reference to index.json is doctor.py:337–338. demo.py:28–37 builds in memory. tests/test_demo.py test_fresh_machine covers offline use. |
| 03.2 SRCH-001, API-001 | Verified | tests/test_cli_search.py:65–86 opens the ingest store. tests/test_web.py:109–124 and tests/test_api.py:86–96 check persisted data. |
| 04.1 IDX-001 | Verified | README.md:20–26 contains the quick start and explains the count. |
| 04.2 API-001, IDX-001, SRCH-001 | Verified | All seven scenario tests are mapped below. The parent worker records full-suite results separately. |

## Artifacts and wiring

GSD artifact checks passed for all four plans. The key-link matcher missed Python module imports and command examples. Manual tracing resolved all seven links.

| Artifact | Wiring and data flow |
| --- | --- |
| cli.py, doctor.py | cli.py:738–753 imports store.ingest. Lines 882–896 read the two counts through store.open_store_reader. Doctor emits the metadata check at lines 337–338. |
| cli.py, api.py, web.py | cli.py:914 and 1027 and api.py:73 call find.search_configured. find.py:495–526 supplies default filters. web.py:22–23 imports the shared handlers. Lines 200–209 use the search results. The meeting route reads ordered utterances from DuckDB in api.py:106–129. |
| index.py, search.py | demo.py:15–19 imports the helpers and lines 28–37 consume their output. |
| README.md | Lines 20–21 match the CLI dispatch in cli.py:658–664. |

## Behavioral checks

Each command used `nice -n 10 uv run --offline pytest -q` with offline model access. Each returned one pass in under seven seconds.

- `tests/test_cli_index.py::test_index_then_offline_doctor`
- `tests/test_cli_search.py::test_search_matches_find_status`
- `tests/test_api_meeting.py::test_docx_and_markdown_searches_open_ordered_utterances`
- `tests/test_api.py::test_status_page_matches_find_order_and_times[5]`

## Scenario coverage

| ID | Tests in spec order |
| --- | --- |
| API-001 | test_scenario_charged_twice_finds_weekly_sync_first, test_serve_validates_options_and_runs_uvicorn, test_status_page_matches_find_order_and_times, test_docx_and_markdown_searches_open_ordered_utterances |
| IDX-001 | test_index_sample_data |
| SRCH-001 | test_search_outage_cites_incident_retro_first, test_search_matches_find_status |

No orphaned IDs, shell probes or unresolved debt markers surfaced. The sample has only three hits. The separate boundary test in tests/test_api.py:345–354 compares 20 returned rows against 21 available rows and checks rejection at 21.

## Human verification

PRC-001 awaits the pull request description.

## Independent probes

Offline Python probes used temporary stores, synthetic data and fake providers. Each of DOCX, Markdown and plain text produced 128 windows. Search found each meeting and the meeting endpoint returned all 1,800 utterances per file. API and CLI returned 5, 6 and 20 hits at those limits. At 21 the API returned 400 and the CLI exited 2. Four concurrent API searches each returned 20 hits. Snippet inputs of 160 and 161 characters yielded 160 and 158.

The fake embedding provider received 1,000 and 999 query characters at inputs of 1,000 and 1,001. A provider failure returned 503. Four concurrent requests succeeded. Translation recorded one call at 1,000 characters. Replay and the 1,001-character input added no calls. A simulated HTTP read timeout returned 200 with fallback, including four concurrent requests.

The request work check failed. Direct ASGI calls to both search routes returned 200 at 100,000, 100,001 and 1,000,000 characters. The hash embedder received every character. The result limit does not bound the input to tokenization and embedding.
