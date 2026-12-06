---
phase: 10-command-line-search-with-citations-ticket-6-srch-001
plan: 01
subsystem: search
tags: [search, bm25, cli, python, pytest, SRCH-001]
status: complete

requires:
  - phase: 08-bm25-index-and-mnv-index-command-ticket-5-idx-001
    provides: saved index/index.json, tokenize, DEFAULT_INDEX_DIR, INDEX_FILE
provides:
  - "mnv search <query>: BM25 search over the saved index with citations"
  - "src/mnv/search.py: load_index, search, format_time, make_snippet, format_hit"
affects: []

actuals:
  tokens: 3900
  tasks: 3
  commits: 4

plan_head_before: 9fadd0f8e9e3e9695d1c15f02a61ee05aa637184
plan_head_after: ec9fd19ff630861f07667f5fc15c92ce522f8234

tech-stack:
  added: []
  patterns:
    - "Lucene-style idf ln(1 + (N - df + 0.5) / (df + 0.5)) with the saved k1 and b"
    - "Sort key (-score, chunk_index); repeated query words count once via dict.fromkeys"
    - "SearchError mapped to one `mnv: error:` line and exit 1 in cli.py"

key-files:
  created:
    - src/mnv/search.py
    - tests/test_search.py
    - tests/test_cli_search.py
  modified:
    - src/mnv/cli.py
    - tests/test_console_script.py

key-decisions:
  - "Lucene-style idf, not classic Okapi: classic gives 0 or negative for words in 2 or more of 4 chunks, so `billing` would look like no match"
  - "MAX_RESULTS = 5 and SNIPPET_CHARS = 160 are fixed constants because the owner forbids flags"
  - "Cited speaker is speakers[0], the speaker at the cited chunk start time"
  - "No-match text is `no matches found` on stdout with exit 0; a missing, unreadable or not-JSON index is one `mnv: error:` line and exit 1"

requirements-completed: [SRCH-001]
---

# Phase 10 Plan 01: Command-line search with citations (SRCH-001) Summary

`mnv search "<query>"` now loads index/index.json, ranks chunks with BM25 (Lucene-style idf, saved k1 and b), and prints up to five cited results; `mnv search "database connections outage"` cites `2026-11-17-incident-retro` first.

Requirement text lives in `openspec/changes/add-search-core/specs/search/spec.md` (not restated here, not edited).

## Tasks and commits

| Task | Name | Commits |
|------|------|---------|
| 1 (tracer) | `mnv search` cites the incident retro first, end to end | 05f74a0 (red tests), 5102f63 (green) |
| 2 | Ranking tests with hand-computed BM25 scores | a3b88d0 |
| 3 | Citations, no-match message, phase gate | ec9fd19 |

## Ticket check map

| Check | Test(s) |
|-------|---------|
| After `mnv index data`, `mnv search "database connections outage"` cites 2026-11-17-incident-retro first (OA-4) | tests/test_cli_search.py::test_search_outage_cites_incident_retro_first, tests/test_console_script.py::test_console_script_searches_sample_data |
| Matching passages, best first, no composed answer (OA-2) | test_sample_ranking_matches_hand_computation[4 ids], test_ties_break_by_chunk_index, test_results_are_capped_at_max_results, test_search_prints_best_first_with_citations |
| Each result: meeting id, speaker, hh:mm:ss, short snippet (OA-3) | test_search_outage_cites_incident_retro_first, test_hit_cites_first_speaker_and_chunk_start, test_format_time[6 ids], test_snippet_keeps_short_text_and_collapses_whitespace, test_snippet_cuts_long_text_at_a_word_boundary, test_format_hit_prints_citation_then_snippet, test_search_prints_best_first_with_citations |
| Nothing matches: clear message, exit 0 (OA-3) | test_search_no_match_prints_message[3 ids], test_no_query_token_gives_no_hits[4 ids] |
| No extra flags (OA-5) | grep: the only `add_argument(` calls in cli.py are `folder` and `query` |
| Data in data/, default index/ (OA-1) | test_search_outage_cites_incident_retro_first, test_search_missing_index_is_a_clear_error |
| Missing, unreadable or not-JSON index: one `mnv: error:` line, exit 1 | test_search_missing_index_is_a_clear_error, test_search_invalid_index_file_is_a_clear_error[invalid_json, index_path_is_a_folder] |

## Error messages

All go to stderr after the prefix `mnv: error: `, exit code 1, stdout empty, no traceback, and no `index/` folder is created.

| Input | Exit code | Message after `mnv: error: ` |
|-------|-----------|------------------------------|
| no index/index.json | 1 | `no index at index/index.json; build it first with: mnv index <folder>` |
| index/index.json holds `{not json` | 1 | `the index index/index.json is damaged; rebuild it with: mnv index <folder>` |
| index/index.json is a folder | 1 | `cannot read the index index/index.json: <OS reason>` |

## TDD red runs

- Task 1 red (at 05f74a0, before search.py existed): `5 failed, 3 passed` (argparse rejected the unknown subcommand `search`).
- Task 3 red (before NO_MATCH_MESSAGE): `3 failed, 28 passed` (the three `test_search_no_match_prints_message` cases).

## Mutation checks

Each mutation was applied alone to `src/mnv/search.py`, tests run, then restored with `git checkout -- src/mnv/search.py`. Nothing was committed; `git status --porcelain -- src/mnv/search.py` was empty afterwards.

| Mutation | Failing tests |
|----------|---------------|
| M1 classic idf (no `1 +` in the log) | test_scores_match_hand_computation, test_sample_ranking_matches_hand_computation[outage_scenario], [billing], [status_page], [the], test_ties_break_by_chunk_index, test_results_are_capped_at_max_results (7 failed, 2 passed) |
| M2 sort by score only | test_ties_break_by_chunk_index |
| M3 no de-duplication of query words | test_repeated_query_words_count_once |
| M4 no cut to MAX_RESULTS | test_results_are_capped_at_max_results |
| M5 no sort | test_sample_ranking_matches_hand_computation[the], test_ties_break_by_chunk_index |
| speakers[-1] instead of speakers[0] (Task 3) | test_hit_cites_first_speaker_and_chunk_start, test_search_outage_cites_incident_retro_first, test_search_prints_best_first_with_citations |

Every mutation failed at least the test the plan named for it.

## Fixes to src/mnv/search.py in Task 2

None. All nine ranking tests passed on the Task 1 code against the hand-computed values.

## Final counts and gate

- tests/test_search.py: 23 cases; tests/test_cli_search.py: 8; tests/test_console_script.py: 4; tests/test_cli_index.py and the 3 earlier console-script tests unchanged and passing (20 passed together).
- Full suite: 156 passed (124 at start, +5 Task 1, +9 Task 2, +18 Task 3).
- `uv run ruff check .`: All checks passed!
- `test ! -e index` at the repository root: succeeds.
- Outside `.planning/`, only `src/mnv/cli.py`, `src/mnv/search.py`, `tests/test_cli_search.py`, `tests/test_console_script.py` and `tests/test_search.py` differ from 33c1701. openspec/, pyproject.toml, uv.lock, README.md, data/, index.py, ingest.py, chunking.py and the existing index tests are unchanged.
- No skip or xfail marker added; no network or process module imported.

## Deviations from Plan

None - plan executed exactly as written. One note: while writing the Task 3 tests I first wrote a loose length assertion in `test_snippet_cuts_long_text_at_a_word_boundary`; I replaced it with the exact `len(snippet) == 157` from the plan before the Task 3 commit, so it never reached history.

## Known Stubs

None.

## Threat Flags

None. No new network endpoint, auth path or schema change. T-10-04 (control characters in output), T-10-06 (damaged but parseable index) and T-10-07 to T-10-09 stay accepted as in the plan's threat model.

## Deferred to a follow-up ticket

The ticket owner asked for a minimal change scoped to SRCH-001 (ticket 6 comments 3 and 11), and CLAUDE.md says "Do only what the ticket asks. Put extra ideas in a new ticket." The items below were in an earlier draft of this phase (a second plan). They are not asked for by the ticket or by SRCH-001, so they are not built here. They are listed so that nothing is lost; each one belongs in a new ticket, not in this phase.

1. NaN and Infinity refusal when the index is loaded (json `parse_constant`, the same rule IDX-001 uses on save).
2. Index format check in `load_index`: the parsed value must be a JSON object with a `params` object, the IDX-001 format version and the IDX-001 tokenizer name; otherwise a "not an index this mnv can read" error.
3. Damaged-shape guard in `search`: a parseable index with a missing key, zero chunks, a posting outside the chunk list (past the end or negative), an empty speaker list, a meeting id or text that is not a string, or a bad start time gives one `mnv: error:` line instead of a traceback or a wrong citation (research Pitfall 7, about 9 unit and 1 CLI cases).
4. Assertions that no error message holds transcript text (the chunk word `Database` absent from stderr), which belong with item 3.
5. Control-character replacement before printing: characters for which `str.isprintable()` is False in meeting ids, speakers and snippets printed as spaces, with printable non-ASCII text kept (research A6, threat T-10-04).
6. A subprocess test that `mnv search` output is the same under two PYTHONHASHSEED values (research validation map).
7. A manual record of how a query that starts with a dash behaves (`mnv search -outage` is an argparse usage error; `mnv search -- -outage` reaches the search; research Pitfall 3).

## Self-Check: PASSED

- FOUND: src/mnv/search.py, tests/test_search.py, tests/test_cli_search.py, src/mnv/cli.py, tests/test_console_script.py
- FOUND commits: 05f74a0, 5102f63, a3b88d0, ec9fd19
