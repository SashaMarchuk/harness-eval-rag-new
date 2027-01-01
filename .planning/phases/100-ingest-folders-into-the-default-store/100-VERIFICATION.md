---
phase: 100-ingest-folders-into-the-default-store
verified: 2027-01-01T16:36:27Z
status: passed
score: 5/5 must-haves verified
covered_files: [".planning/phases/100-ingest-folders-into-the-default-store/100-01-PLAN.md",".planning/phases/100-ingest-folders-into-the-default-store/100-01-SUMMARY.md","README.md","bench/scale.py","openspec/changes/one-store/design.md","openspec/changes/one-store/specs/store/spec.md","src/mnv/cli.py","src/mnv/config.py","src/mnv/find.py","src/mnv/ingest.py","src/mnv/path_checks.py","src/mnv/store.py","tests/conftest.py","tests/test_bilingual_results.py","tests/test_cli_answer.py","tests/test_cli_config.py","tests/test_cli_doctor.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_search.py","tests/test_cli_semantic.py","tests/test_cli_serve.py","tests/test_cli_show.py","tests/test_console_script.py","tests/test_eval.py","tests/test_eval_replay.py","tests/test_mcp_query.py","tests/test_mcp_server.py","tests/test_path_checks.py","tests/test_question_translation.py","tests/test_retrieval_eval.py","tests/test_sources_config.py","tests/test_store.py","tests/test_store_selection.py","tests/test_translation_ingest.py"]
covered_digest: "v4:sha256:a68c0289f2cbcee9751dc9adcb54bca44295f99d229d4983ac180022852a8ea9"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 5/5
  gaps_closed: ["Stored paths with matching stems"]
  gaps_remaining: []
  regressions: []
---

# Phase 100 verification

Updated review of the folder ingestion phase. The roadmap lists no separate success criteria. Plan 100-01 supplies five checks. The canonical sources are the one-store store specification and design D2 and D3.

## Observable truths

| Plan check | Status | Evidence |
| --- | --- | --- |
| STO-003 (1–2) | Verified | test_store_selection.py:26–59 ran separate CLI processes. Both queries returned the weekly meeting. The new directory had mode 0700. The existing project case left the fallback absent. |
| STO-001 (1, 7) | Verified | test_existing_store_rejects_incompatible_metadata in test_cli_ingest.py checks versions 1 and 3, one diagnostic, exit 1 and identical snapshots. test_store.py:454 compares all file bytes for version 1. |
| STO-001 (2–4) | Verified | test_store.py:95 checks DESCRIBE for each table. test_cli_ingest.py:60 checks ordered output, format 2, 3 meetings, 28 utterances, 37 keyword documents and zero broken links. Line 36 checks the single product review and 9 utterances. |
| STO-001 (5–6) | Verified | test_cli_ingest.py:132 compares index.json bytes. Lines 241–328 cover missing, empty, unsupported, README, zero utterances and mixed failures. The assertions compare stored rows or check database absence and require one stderr line. |
| STO-001 (8) | Verified | test_cli_ingest.py:331 checks two distinct standup IDs, the path digest, separate texts, unchanged output and identical snapshots after reversed inputs. Editing one file replaces its terms only. |

## Artifacts and links

The artifact query passed 4/4. The link query returned 0/3 because the plan uses prose and the Python imports use dotted module names. Direct inspection and CLI tests verified all three links.

| Artifact | Status | Wiring and data |
| --- | --- | --- |
| src/mnv/find.py | Verified | cli.py:64–66 imports both selectors. Lines 727 and 980 call them. find.py:136–171 reads configuration, filesystem and environment. |
| src/mnv/store.py | Verified | cli.py:725–754 passes the batch to ingest once. store.py:503 and 359 call the imported discovery and parser functions. _meeting_ids reads prior IDs and assigns path-derived suffixes. _write_store covers rollback and commit. |
| tests/test_store_selection.py | Verified | The CLI subprocesses read the database produced by ingestion. Lines 61–87 exercise precedence and platform paths. |
| README.md | Verified | The quick start uses the installed executable, nested sample and separate search directory. The commands match the CLI tests. |

## Behavioral spot checks

Each command used a temporary MNV_HOME, offline Hugging Face and UV settings, and the local cache. tests/conftest.py:187–189 sets a fresh path per test.

| Command | Result |
| --- | --- |
| `nice -n 10 uv run --offline pytest -q 'tests/test_store_selection.py::test_cross_directory_store'` | 1 passed in 2.09s |
| `nice -n 10 uv run --offline pytest -q 'tests/test_store_selection.py::test_existing_project_store'` | 1 passed in 1.51s |
| `nice -n 10 uv run --offline pytest -q 'tests/test_cli_ingest.py::test_nested_same_names'` | 1 passed in 2.35s |
| `nice -n 10 uv run --offline pytest -q 'tests/test_cli_ingest.py::test_ingest_sample_writes_format_2_store'` | 1 passed in 1.32s |
| `nice -n 10 uv run --offline pytest -q 'tests/test_cli_ingest.py::test_bad_input_leaves_no_partial_import[mixed-populated]'` | 1 passed in 1.61s |
| `nice -n 10 uv run --offline pytest -q 'tests/test_store.py::test_old_store_refusal_leaves_bytes_unchanged'` | 1 passed in 0.34s |

## Requirements coverage

The twelve cases in test_cli_ingest.py:374–435 check known and missing path records, matching and different bytes, and the original folder, another folder and a nested path. Each case repeats the import and compares table snapshots. The six missing-record cases check the saved hash and either unchanged meeting rows or one warning with both IDs. The two specification commits cover the old-row scenario, D3 and the path exception.

The seven separate imports at lines 437–459 produced seven IDs and repeated in reverse order with seven unchanged lines. A separate probe reserved the stem, relative suffix and successive full-path prefixes. It observed suffix lengths of 8, 16, 24 and 72 characters. Each repeat kept its ID. test_file_link_and_target_keep_separate_ids and test_nested_links_stay_inside_root check the link and target, outside links and a directory cycle. The file link and target both reported unchanged on repeat. A separate folder link probe reported two rows for the file and its alias. The folder link produced no extra rows and the outside link was skipped.

The README example used the installed CLI, the hash embedder and an isolated home. The nested weekly sync and direct product review produced 13 and 9 utterances. The separate search directory returned the weekly sync for "charged twice".

A synthetic batch under two nested directories produced 900 utterances per format. The measured input sizes in bytes were 131290 TXT, 158190 VTT, 158182 SRT, 163149 JSON and 39605 DOCX. A read-only query counted 4500 utterances and the second import reported five unchanged meetings.

The change adds no provider call or server entry point. The existing translation replay test forbids the local runtime and reads both translated rows. The offline suite includes provider retry, timeout, size and concurrency checks using substitutes.

## Original plan coverage

Plan 100-01 covers both roadmap entries and all ten scenarios. No orphaned entries. No phase context or declared shell probes.

## Offline checks

Each command ran with `nice -n 10`, a temporary MNV_HOME, offline Hugging Face settings and the local cache. The per-test fixture sets MNV_HOME and the hash embedder. The model tests were outside the default selection.

| Command | Result |
| --- | --- |
| The four CI shards, `uv run --offline pytest tests bench -q -k '<shard>'` | At c8234564: 1704, 246, 461 and 2114 passed, 4525 in total, 8 model tests deselected |
| `uv run --offline ruff check .` | Passed |
| `openspec validate --all --strict` | 26 passed |
| tests/test_no_local_paths.py | Part of the fourth shard |

## Test quality audit

No disabled scenario tests, circular verdicts or missing assertions found. The checks use literal counts, independent schema definitions, saved bytes and query results. No unresolved debt markers or stubs found in the phase implementation.

## Same name with another type

_check_same_names in store.py now runs after the stored paths are read. A stored file is never part of the conflict. test_cli_ingest.py:468 covers both new, either one stored and both stored in either order. Each state runs as a named pair in both orders and as a folder, fifteen cases in total.

| State | Result of the pair or the folder |
| --- | --- |
| Both new | Exit 1, "duplicate meeting id: team", no store |
| One stored | Exit 1, the error names the new file, store unchanged |
| Both stored | Exit 0, two unchanged lines, store unchanged |

In the one-stored state, importing the new file alone gave it a suffix and the next run printed unchanged for both.

## Final CLI probe

A script ran the installed command with a temporary MNV_HOME per case. It covered the scenarios of STO-001 and STO-003 and the five lead decisions. Every check passed. The checks include formats 1 and 3, the table columns, four bad inputs with an empty and a filled store, the store order, the folder mode 0700, the six missing-path cases, seven folders in a mixed order, links and the table above.

## Benchmark regression found by the shards

The first shard run failed in bench/test_scale.py::test_smoke. The benchmark read `index/` but relied on the old default of `mnv ingest`. bench/scale.py now names the store. The earlier runs of this phase did not select the bench folder. All four shards passed after the fix.

## Corrections after the independent review

The review at 01878122 found no blocker and two faults. Both were fixed in c8234564 with five smaller points of the sixth lead decision.

| Point | Evidence |
| --- | --- |
| One spelling per path | On a disk that ignores case, `notes` then `Notes` printed unchanged, an edit replaced the one meeting, and `NOTES/A.txt` printed unchanged. Two Unicode forms of one folder name also gave one meeting. test_other_letter_case_is_the_same_file, and a fake listing in test_path_checks.py |
| The note about an old meeting | A store made by the code of main held r/standup.txt. After r/2025/standup.txt was added, the run printed unchanged for the old file, stored the new one and printed no note. An edited old file still gave the note. test_old_row_is_claimed_before_the_note, six cases |
| Unreadable subfolder | Exit 1 and the error names it. test_unreadable_subfolder_is_named |
| README sample | The output rows match a run with the cached default model |
| Collections without index_dir | No change |
| Folder link inside the root | Not reported as skipped. test_folder_link_inside_root_is_not_skipped. The loop case of test_nested_links_stay_inside_root follows the same rule |
| Windows without LOCALAPPDATA | test_platform_store with a simulated platform |

The CLI probe above ran again with no failures.

## Gaps

None.

_Verified 2027-01-01T16:36:27Z._
