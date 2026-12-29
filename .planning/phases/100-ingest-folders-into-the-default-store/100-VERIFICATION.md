---
phase: 100-ingest-folders-into-the-default-store
verified: 2026-12-29T22:15:25Z
status: gaps_found
score: 5/5 must-haves verified
covered_files: [".planning/phases/100-ingest-folders-into-the-default-store/100-01-PLAN.md",".planning/phases/100-ingest-folders-into-the-default-store/100-01-SUMMARY.md","README.md","openspec/changes/one-store/design.md","openspec/changes/one-store/specs/store/spec.md","src/mnv/cli.py","src/mnv/config.py","src/mnv/find.py","src/mnv/ingest.py","src/mnv/store.py","tests/conftest.py","tests/test_bilingual_results.py","tests/test_cli_answer.py","tests/test_cli_config.py","tests/test_cli_doctor.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_search.py","tests/test_cli_semantic.py","tests/test_cli_serve.py","tests/test_cli_show.py","tests/test_console_script.py","tests/test_eval.py","tests/test_eval_replay.py","tests/test_mcp_query.py","tests/test_mcp_server.py","tests/test_question_translation.py","tests/test_retrieval_eval.py","tests/test_sources_config.py","tests/test_store.py","tests/test_store_selection.py","tests/test_translation_ingest.py"]
covered_digest: "v4:sha256:c3199b1c8884483c2ed14a818c03931a96ce6cc3071e5188dc3560e12fa38609"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed: []
  gaps_remaining: ["Stored paths with matching stems"]
  regressions: []
gaps:
  - truth: "STO-001 and D3, explicit paths"
    status: failed
    reason: "The duplicate check runs before the stored path lookup."
    artifacts:
      - path: src/mnv/store.py
        issue: "_batch_sources rejects a repeated stem even for two individually named files."
    missing:
      - "See ticket 231, comment 22, for the missing test matrix."
---

# Phase 100 verification

Updated review of the folder ingestion phase. The roadmap lists no separate success criteria. Plan 100-01 supplies five checks. The canonical sources are the one-store store specification and design D2 and D3.

## Observable truths

| Plan check | Status | Evidence |
| --- | --- | --- |
| STO-003 (1–2) | Verified | test_store_selection.py:26–59 ran separate CLI processes. Both queries returned the weekly meeting. The new directory had mode 0700. The existing project case left the fallback absent. |
| STO-001 (1, 7) | Verified | test_cli_ingest.py:607–635 checks versions 1 and 3, one diagnostic, exit 1 and identical snapshots. test_store.py:454 compares all file bytes for version 1. |
| STO-001 (2–4) | Verified | test_store.py:95 checks DESCRIBE for each table. test_cli_ingest.py:60 checks ordered output, format 2, 3 meetings, 28 utterances, 37 keyword documents and zero broken links. Line 36 checks the single product review and 9 utterances. |
| STO-001 (5–6) | Verified | test_cli_ingest.py:132 compares index.json bytes. Lines 241–328 cover missing, empty, unsupported, README, zero utterances and mixed failures. The assertions compare stored rows or check database absence and require one stderr line. |
| STO-001 (8) | Verified | test_cli_ingest.py:331 checks two distinct standup IDs, the path digest, separate texts, unchanged output and identical snapshots after reversed inputs. Editing one file replaces its terms only. |

## Artifacts and links

The artifact query passed 4/4. The link query returned 0/3 because the plan uses prose and the Python imports use dotted module names. Direct inspection and CLI tests verified all three links.

| Artifact | Status | Wiring and data |
| --- | --- | --- |
| src/mnv/find.py | Verified | cli.py:64–66 imports both selectors. Lines 727 and 980 call them. find.py:136–171 reads configuration, filesystem and environment. |
| src/mnv/store.py | Verified | cli.py:725–754 passes the batch to ingest once. store.py:503 and 359 call the imported discovery and parser functions. Lines 548–603 read prior IDs and assign path-derived suffixes. Lines 648–739 cover rollback and commit. |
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

The seven separate imports at lines 437–459 produced seven IDs and repeated in reverse order with seven unchanged lines. A separate probe reserved the stem, relative suffix and successive full-path prefixes. It observed suffix lengths of 8, 16, 24 and 72 characters. Each repeat kept its ID. Lines 477–507 check the link and target, outside links and a directory cycle. The file link and target both reported unchanged on repeat. A separate folder link probe reported two rows for the file and its alias. The folder link produced no extra rows and the outside link was skipped.

The README example used the installed CLI, the hash embedder and an isolated home. The nested weekly sync and direct product review produced 13 and 9 utterances. The separate search directory returned the weekly sync for "charged twice".

A synthetic batch under two nested directories produced 900 utterances per format. The measured input sizes in bytes were 131290 TXT, 158190 VTT, 158182 SRT, 163149 JSON and 39605 DOCX. A read-only query counted 4500 utterances and the second import reported five unchanged meetings.

The change adds no provider call or server entry point. The existing translation replay test forbids the local runtime and reads both translated rows. The offline suite includes provider retry, timeout, size and concurrency checks using substitutes.

## Original plan coverage

Plan 100-01 covers both roadmap entries and all ten scenarios. No orphaned entries. No phase context or declared shell probes.

## Offline checks

Each command ran with `nice -n 10`, a temporary MNV_HOME, offline Hugging Face settings and the local cache. The per-test fixture sets MNV_HOME and the hash embedder. The six model tests were outside the default selection.

| Command | Result |
| --- | --- |
| `uv run --offline pytest -q` | 4337 passed, 6 deselected in 527.52 seconds |
| `uv run --offline ruff check .` | Passed |
| `openspec validate --all --strict` | 26 passed |
| `uv run --offline pytest -q tests/test_no_local_paths.py` | 2 passed |

## Test quality audit

No disabled scenario tests, circular verdicts or missing assertions found. The checks use literal counts, independent schema definitions, saved bytes and query results. No unresolved debt markers or stubs found in the phase implementation.

## Gaps

The five plan checks passed. Ticket 231, comment 22, clarified the mixed-extension case after the initial review. The folder validation test at test_cli_ingest.py:271–275 covers two new files.

The follow-up probe used `mnv ingest team.txt team.vtt`, the reverse order and `mnv ingest .` with the hash embedder. All nine calls returned 1 with "duplicate meeting id: team" and no stdout. With neither file stored, all three refusals passed. After importing team.txt alone, all three errors omitted team.vtt. After importing team.vtt alone, the store held team and team-0bc09ca2. All three repeats failed with zero unchanged lines. The duplicate check in store.py:541–546 precedes the known-path lookup in _meeting_ids. No human checks remain.

_Verified 2026-12-29T22:15:25Z by gsd-verifier._
