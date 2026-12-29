---
phase: 99-page-api-and-old-commands-on-the-one-store
verified: 2026-12-29T19:27:50Z
status: human_needed
score: 13/13 must-haves verified
covered_files: [".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-01-PLAN.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-01-SUMMARY.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-02-PLAN.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-02-SUMMARY.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-03-PLAN.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-03-SUMMARY.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-04-PLAN.md",".planning/phases/99-page-api-and-old-commands-on-the-one-store/99-04-SUMMARY.md","README.md","docs/ui-230-search.png","openspec/changes/one-store/specs/api/spec.md","src/mnv/api.py","src/mnv/cli.py","src/mnv/demo.py","src/mnv/doctor.py","src/mnv/find.py","src/mnv/http_server.py","src/mnv/index.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/retrieval_eval.py","src/mnv/search.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/web.py","tests/test_api.py","tests/test_api_meeting.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_help.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_search.py","tests/test_cli_serve.py","tests/test_console_script.py","tests/test_demo.py","tests/test_index.py","tests/test_null_display.py","tests/test_path_checks.py","tests/test_path_local.py","tests/test_reader_limits.py","tests/test_search.py","tests/test_store_selection.py","tests/test_web.py","tests/test_web_meeting.py"]
covered_digest: "v4:sha256:d0ba62d9c717892afd504855e71b6d1c16c91aef44135a772c2b7857c0298924"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 13/13
  gaps_closed: []
  gaps_remaining: []
  regressions: []
human_verification:
  - test: Inspect the pull request description for PRC-001.
    expected: The changed page screenshot appears in the description.
    why_human: The pull request comes after verification.
---

# Phase 99 verification

Rechecked the four plans and the added API-001 scenario. The roadmap lists three IDs and no separate success criteria. The records below refer to the plan checks in order. The parent worker runs the full suite and independent request probes.

## Observable truths

| Plan and check | Status | Evidence |
| --- | --- | --- |
| 01.1 IDX-001 | Verified | tests/test_cli_index.py test_index_sample_data compares the three source rows and checks file absence. |
| 01.2 IDX-001 | Verified | cli.py:883–903 counts both tables after ingestion. test_index_sample_data compares all output lines with SQL counts. test_index_counts_whole_store exercises repeated ingestion. |
| 01.3 IDX-001, ONB-002 | Verified | test_index_then_offline_doctor passed. test_legacy_file_untouched guards file opens, checks bytes and counts the info line. |
| 01.4 SRCH-001 | Verified | tests/test_cli_search.py test_search_outage_cites_incident_retro_first checks the first result. test_search_matches_find_status passed with three ordered pairs. |
| 01.5 SRCH-001 | Verified | cli.py:901–918 passes the first speaker, time and snippet to search.py:102. test_search_prints_best_first_with_citations and test_search_no_match_prints_message cover output and exit status. |
| 02.1 API-001 | Verified | tests/test_api.py test_scenario_charged_twice_finds_weekly_sync_first and test_bad_q_returns_400 exercise api.py:152–165. |
| 02.2 API-001 | Verified | test_status_page_matches_find_order_and_times compares three ordered pairs at 5 and 6. The 5 case passed independently. tests/test_web.py:109–124 compares the rendered rows with API and CLI data. |
| 02.3 API-001, API-002 | Verified | tests/test_api.py:80–108 compares complete JSON objects. tests/test_api_meeting.py test_docx_and_markdown_searches_open_ordered_utterances passed. |
| 02.4 API-001 | Verified | cli.py:1113–1123 gates listener startup. tests/test_cli_serve.py:15–72 checks the exact line count, message, return code and absence of listener calls. |
| 03.1 IDX-001, ONB-001 | Verified | sources.py:57–63 excludes the reserved name. store.py:494–505 checks link targets. doctor.py:339–340 checks metadata only. test_fresh_machine passed. |
| 03.2 SRCH-001, API-001 | Verified | tests/test_cli_search.py:65–98 opens the ingest store. tests/test_web.py:109–124 and tests/test_api.py:129–139 check persisted data. |
| 04.1 IDX-001 | Verified | README.md:20–26 contains the quick start and explains the count. |
| 04.2 API-001, IDX-001, SRCH-001 | Verified | All eight scenario checks are mapped below. The parent worker records full-suite results separately. |

## Artifacts and wiring

GSD artifact checks passed for all four plans. The key-link matcher missed Python module imports and command examples. Manual tracing resolved all seven links.

| Artifact | Wiring and data flow |
| --- | --- |
| cli.py, doctor.py | cli.py:738–753 imports store.ingest. Lines 890–895 read the two counts through store.open_store_reader. Doctor emits the metadata check at lines 339–340. |
| cli.py, api.py, web.py | cli.py:919 and 1032 and api.py:68 call find.search_configured. find.py:495–526 supplies default filters. web.py:22–23 imports the shared handlers. Lines 205–217 use the search results. The meeting route reads ordered utterances from DuckDB in api.py:92–124. |
| index.py, search.py | demo.py:15–19 imports the helpers and lines 28–37 consume their output. |
| README.md | Lines 20–21 match the CLI dispatch in cli.py:658–664. |

## Behavioral checks

At 7fecae4, `nice -n 10 .venv/bin/pytest -q tests/test_store_selection.py tests/test_api.py tests/test_api_meeting.py tests/test_cli_index.py tests/test_cli_search.py tests/test_cli_serve.py tests/test_web.py tests/test_demo.py` passed 288 cases and deselected one. The separate `-m model tests/test_cli_search.py::test_search_outage_cites_incident_retro_first` run passed with cached weights. Both runs used offline model access.

### Store selection, ticket 230 comment 21

The 59 cases in `tests/test_store_selection.py` also passed alone. The matrix ran 44 rows across 15 command forms. Each row populated only the expected directory. Results covered 15 defaults, 15 configured roots and 14 explicit overrides. Six further cases exercised build, enrich and server with both collection roots.

- `find.py:135–165` chooses the directory. The CLI passes it to ingestion, semantic search, evaluation and serve. Search and show use `resolve_stores`. The page and API use the same root at `api.py:146`.
- `test_configured_writes_reach_every_reader` passed for both writers against a pre-existing store. Both searches, both routes and offline doctor succeeded without creating a default directory.
- `test_collection_writer_guidance` passed four cases. The suggested command parsed into four arguments even for a path containing spaces. Each writer issued one collection notice.
- `test_legacy_notice_once` passed with a legacy file in either directory or both. The separate `tests/test_cli_doctor.py::test_bad_store` run passed both missing and corrupt cases.

### API and command checks

- `tests/test_api.py::test_query_at_limit_reaches_embedder` passed twice. Both routes returned 200 with results and passed all 4,000 characters to the hash embedder.
- `tests/test_api.py::test_query_over_limit_stops_before_search` passed eight cases. Both routes returned 400 at 4,001 characters for ASCII, emoji, padded text and whitespace. The API returned the exact detail. The page showed the message, an empty field and no results. Neither search nor embedding ran.
- `tests/test_cli_search.py::test_cli_search_and_find_accept_long_queries` passed. Both commands returned the incident meeting with a 4,212-character query.
- `tests/test_cli_index.py::test_index_then_offline_doctor` passed with both checks green.

## Scenario coverage

| ID | Tests in spec order |
| --- | --- |
| API-001 | test_scenario_charged_twice_finds_weekly_sync_first, test_serve_validates_options_and_runs_uvicorn, test_status_page_matches_find_order_and_times, test_docx_and_markdown_searches_open_ordered_utterances, test_query_at_limit_reaches_embedder and test_query_over_limit_stops_before_search |
| IDX-001 | test_index_sample_data |
| SRCH-001 | test_search_outage_cites_incident_retro_first, test_search_matches_find_status |

No orphaned IDs, shell probes or unresolved debt markers surfaced. The sample has only three hits. The separate boundary test in tests/test_api.py:388–397 compares 20 returned rows against 21 available rows and checks rejection at 21.

## Human verification

PRC-001 awaits the pull request description. Ticket 230 comment 13 accepts the verification evidence for this step. The branch contains docs/ui-230-search.png. Shipping owns its inclusion. The operator checks the rendered image before merge.

## Query length recheck

The prior run found unbounded input. The API at api.py:152 and page at web.py:207 now check decoded length before trimming or calling the shared search handler. The HTTP server and MCP search import the same value from search.py:12. The isolated specification commit changed only the API delta. The parent worker records the independent probes and full suite separately.

## Recheck at f995c91

The offline checks used `nice -n 10 .venv/bin/pytest -q` with cached weights. All 132 cases passed across three invocations.

- 39 passed with `tests/test_cli_index.py::test_reserved_index_in_source tests/test_path_local.py tests/test_api.py::test_query_at_limit_reaches_embedder tests/test_api.py::test_query_over_limit_stops_before_search tests/test_reader_fuzz.py::test_one_hour_meeting tests/test_cli_index.py::test_index_then_offline_doctor tests/test_api_meeting.py::test_docx_and_markdown_searches_open_ordered_utterances`.
- 92 passed with `tests/test_store_selection.py tests/test_api.py::test_scenario_charged_twice_finds_weekly_sync_first tests/test_api.py::test_status_page_matches_find_order_and_times tests/test_api.py::test_bad_q_returns_400 tests/test_api.py::test_fields_of_each_result tests/test_api.py::test_k_boundary_with_more_than_twenty_windows tests/test_cli_serve.py::test_serve_validates_options_and_runs_uvicorn tests/test_cli_index.py::test_index_sample_data tests/test_cli_index.py::test_index_counts_whole_store tests/test_cli_index.py::test_legacy_file_untouched tests/test_cli_search.py::test_search_matches_find_status tests/test_cli_search.py::test_cli_search_and_find_accept_long_queries tests/test_cli_search.py::test_search_no_match_prints_message tests/test_cli_search.py::test_search_prints_best_first_with_citations tests/test_web.py::test_scenario_status_page_lists_incident_retro tests/test_demo.py::test_fresh_machine`.
- One passed with `-m model tests/test_cli_search.py::test_search_outage_cites_incident_retro_first`.

The six reserved-file cases guarded Path.open for both roots, nested files and a link alias. Each writer stored only the 720-turn JSON transcript. Sync cached only that transcript. The offline doctor regression passed. The store matrix passed all 44 rows and the collection guidance tests passed all four cases.

The baseline at f4702c3 used _report_skips before printing counts. The current path runs cli.py:715, 754 and 883–903 in that order. With an escaping link, the independent index probe printed `skipped\tindex\tescape.txt` before `meetings: 7`, `chunks: 1799` and `saved: index/layers.duckdb`. Exit was 0. Standard error showed one collection notice and one alias notice.

The in-process Python probe built the eight one-hour fixtures from test_reader_fuzz.py with sync and build using hash embeddings. The first run deduplicated identical UTF-8 and UTF-16 content. Distinct meeting names on the second run gave eight HTTP 200 meeting responses with 900 turns each. Both routes returned 200. The inputs covered UTF-8, UTF-16, paragraphs, Markdown, WebVTT, SRT, Whisper JSON and DOCX.

The two routes each embedded all 4,000 characters. At 4,001 the eight rejection cases passed with no search or embedding calls. The page omitted the submitted text and results. The API returned the specified detail. No provider wiring changed since the previous check.

## Independent checks at 7fecae4

The cached default model saved three meetings and three windows to index/layers.duckdb. Offline doctor returned 0 with both store and MCP server marked ok. The outage search ranked the incident retrospective first at 00:00:04.

The eight one-hour fixtures passed through sync and build with a configured root. All eight meeting responses returned 900 utterances each. Both routes returned 400 with zero embedder calls for 4,001 emoji. An injected provider error returned 503. Retry, a 4,000-character query and four concurrent searches per route all returned 200.

An English store used a fake chat provider. Both routes returned the translated question during recording and replay. The provider received one call across four requests.

The fake HTTP embedding transport received no calls at 4,001 characters. At 4,000 it received a dimension probe and the full query per route. A simulated read timeout returned 503. Retry and four concurrent requests per route returned 200.

The full offline run with `nice -n 10 uv run pytest -q` passed 4,302 cases with six model cases deselected. Ruff passed. Strict OpenSpec validation passed all 26 items. The focused path checks passed all 22 cases.

## Earlier verification evidence

The preceding verification matched the report in commit 0e3ecdf. The named scenario and boundary checks ran with `nice -n 10 .venv/bin/pytest -q` and offline model access. The first run passed 13 cases. The second passed 24 and deselected the model case. A separate `-m model` run of `test_search_outage_cites_incident_retro_first` passed with cached weights.

An in-process TestClient probe used the eight one-hour fixtures in test_reader_fuzz.py. Seven returned 900 utterances each after hash ingestion. The default suffix list skipped Markdown. With the configured Markdown source from test_api_meeting.py, sync and build returned 900 utterances and both routes found the meeting.

On both routes the instrumented hash embedder saw 4,000 characters. A 4,001-character emoji query returned 400 without a call. An injected provider timeout returned 503, followed by 200 on retry. Four concurrent requests per route returned 200. A separate English store recorded one fake translation. Both routes returned the translated text twice each, with one call across recording and replay.

The full offline rerun with `nice -n 10 uv run pytest -q` passed 4,245 tests with six model cases deselected. The focused run including both tracked-path checks passed 179 tests with one model case deselected. Ruff passed and strict OpenSpec validation passed all 26 items.

With 21 matching meetings, the API and CLI returned 5, 6 and 20 results at those limits. At 21 the API returned 400 and the CLI exited 2. A separate cached-model run saved three meetings and three windows. Offline doctor returned 0 with both store and MCP server checks green.

## Previous independent checks

- The offline suite passed 4,245 tests with six model cases deselected. The focused suite passed 259 tests, including both tracked-path checks. Ruff and strict OpenSpec validation exited 0.
- Both routes sent all 4,000 characters to a fake embedding provider. Padded and emoji inputs of 4,001 characters returned 400 with zero provider calls. A simulated read timeout returned 503, then the next request returned 200. Four concurrent requests per route all returned 200.
- An English store used one fake translation across both routes. The second request and both replay requests reused the recorded reply.
- The one-hour fixtures from test_reader_fuzz.py passed through sync and build. Each of eight meeting responses contained 900 utterances. Both search routes returned 200.
