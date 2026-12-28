---
phase: 84-measure-both-modes-set-the-default
verified: 2026-12-28T20:15:27Z
status: passed
score: 18/18 must-haves verified
covered_files: [".github/workflows/ci.yml",".planning/phases/84-measure-both-modes-set-the-default/84-01-PLAN.md",".planning/phases/84-measure-both-modes-set-the-default/84-01-SUMMARY.md",".planning/phases/84-measure-both-modes-set-the-default/84-02-PLAN.md",".planning/phases/84-measure-both-modes-set-the-default/84-02-SUMMARY.md",".planning/phases/84-measure-both-modes-set-the-default/84-03-PLAN.md",".planning/phases/84-measure-both-modes-set-the-default/84-03-SUMMARY.md",".planning/phases/84-measure-both-modes-set-the-default/84-04-PLAN.md",".planning/phases/84-measure-both-modes-set-the-default/84-04-SUMMARY.md",".planning/phases/84-measure-both-modes-set-the-default/84-05-PLAN.md",".planning/phases/84-measure-both-modes-set-the-default/84-05-SUMMARY.md",".planning/phases/84-measure-both-modes-set-the-default/84-06-PLAN.md",".planning/phases/84-measure-both-modes-set-the-default/84-06-SUMMARY.md",".planning/phases/84-measure-both-modes-set-the-default/84-07-PLAN.md",".planning/phases/84-measure-both-modes-set-the-default/84-07-SUMMARY.md",".planning/phases/84-measure-both-modes-set-the-default/84-08-PLAN.md",".planning/phases/84-measure-both-modes-set-the-default/84-08-SUMMARY.md","README.md","bench/language_modes.py","bench/results/language-modes/replies.jsonl","bench/scale.py","bench/test_run.py","docs/audit/language-modes.json","docs/audit/language-modes.md","docs/ui-209-search.png","openspec/changes/translate-to-english/design.md","openspec/changes/translate-to-english/specs/translation/spec.md","src/mnv/api.py","src/mnv/build.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/doctor.py","src/mnv/enrich.py","src/mnv/find.py","src/mnv/http_server.py","src/mnv/local_translation.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/retrieval_eval.py","src/mnv/store.py","src/mnv/translation.py","tests/conftest.py","tests/test_benchmark.py","tests/test_build_lifecycle.py","tests/test_cli_doctor.py","tests/test_cli_find.py","tests/test_cli_ingest.py","tests/test_cli_semantic.py","tests/test_cli_show.py","tests/test_config_docs.py","tests/test_demo.py","tests/test_enrich_cli.py","tests/test_eval.py","tests/test_eval_ci.py","tests/test_gdrive.py","tests/test_http_answer.py","tests/test_language_modes.py","tests/test_question_answer.py","tests/test_question_mcp.py","tests/test_question_web.py","tests/test_retrieval_eval.py","tests/test_store.py","tests/test_translation_groups.py","tests/test_translation_ingest.py"]
covered_digest: "v4:sha256:9ebb0a4916d4c510e6c4547d384668927de8455ffe0a605bdf64c79467a7ce5b"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 84 verification

Initial verification of the language-mode measurements and default. The roadmap lists eight completed plans. The checks below cite the plan tasks and the canonical translation specification in `openspec/changes/translate-to-english/specs/translation/spec.md`.

## Observable truths and coverage

| Plan tasks | Status | Evidence |
| --- | --- | --- |
| 84-01-01 | Verified | TRN-006 Default and TRN-005 Existing stores and Mode mismatch. `test_default_store_round_trip` checks the metadata and both texts. `test_unset_mode_existing_store` checks two imported rows and a successful find for both metadata variants. Explicit English gives exit 1 on ingest and find. Find emits one stderr line with both modes and `mnv ingest`. |
| 84-01-02 | Verified | The two corrected IDs appear in the translation delta. D5 links to D4 in `2026-12-27-audit-open-alternatives`. Strict validation passed. |
| 84-02-01 | Verified | TRN-005 Mixed collections. `test_mixed_collection_modes` checks five stores including an empty one. Only the two new collections with Spanish input invoke the fake translator. Repeating build leaves the call count unchanged. |
| 84-02-02 | Verified | `test_build_mode_preflight` checks exit 1, both mode names, the build hint and unchanged files. `test_build_selected_collection_mode` checks the selected store. |
| 84-03-01 | Verified | TRN-006 Download failure. `test_download_failure` raises an OSError during model loading for implicit and explicit English. It checks the original text, failure count, retry flag and translated text on retry. `test_local_runtime` simulates a missing import separately. |
| 84-03-02 | Verified | TRN-006 Missing local package and Explicit English. `test_implicit_missing_extra_retry` checks exit 0, one warning with the count and install command, Spanish in both columns and a retry marker. The next ingest replaces the indexed text and clears the marker. `test_build_missing_extra_retry` checks one warning for two collections, both markers and both retries. Explicit English gives exit 1 with the hint in `test_local_runtime` and the build test. `test_missing_extra_groups` checks one warning for 70 utterances. |
| 84-03-03 | Verified | TRN-006 No translation needed. `test_fresh_machine` and `test_english_only_without_extra` check empty stderr. `test_ingest_replay` and `test_ingest_replay_uses_cached_embeddings_only` exercise replay. |
| 84-04-01 | Verified | `test_mcp_unset_mode` covers both schemas. `test_scope` and `test_mixed_stores` check selection, mixed retrieval and explicit errors. The semantic and legacy evaluation calls in `cli.py:897,1044` and both enrichment reads in `enrich.py:451,562` pass the requested mode. |
| 84-04-02 | Verified | `test_web_unset_mode`, `test_mixed_collection_links`, `test_http_unset_mode` and `test_ask_mode_mismatch_before_answer` cover web and HTTP. The mismatch tests reject requests before provider calls. The captured page is in `docs/ui-209-search.png`. |
| 84-05-01 | Verified | TRN-006 Evaluation. `test_retrieval_find_provider_parity` rejects local model use. Find and two retrieval runs send “When is the next meeting?” to the embedder. JSON, text and dry-run output identify the command provider. |
| 84-05-02 | Verified | `test_answer_eval_provider_parity` checks all three CLI queries and both evaluation reports. With English it observes three identical translated queries and three Spanish translation requests. With multilingual it observes three original queries and zero translation calls. |
| 84-06-01 | Verified | TRN-006 Doctor. `test_doctor_language_status` checks set, default and store sources, installed and missing cases, exit status and no package line for multilingual. The fix line explains when the package is needed and gives the install command. |
| 84-06-02 | Verified | `test_readme_configuration_table_matches_loader` and `test_language_mode_documentation` cover README lines 68–69 and 147–170. The package estimate is 634 MB on Apple silicon. The 925 MB model size matches the benchmark download bytes. |
| 84-07-01 | Verified | `test_record_replay_round_trip` checks both modes with fake translations. Missing and invalid replies are rejected by `test_replay_missing_question` and `test_replay_missing_utterance`. |
| 84-07-02 | Verified | TRN-006 Measurement. `test_paired_groups`, `test_reject_unpaired_rows` and `test_report_lower_bound` check pairing, group results and the first paragraph on both sides of the threshold and at equality. |
| 84-08-01 | Verified | The committed local run records the model revisions, versions, offline command and 121 replies. The lead accepted the measurement. Verification checked all 45 input digests, the replies digest, rendered Markdown and exact replay equality with the JSON hash results. |
| 84-08-02 | Verified | TRN-006 Regression. `test_floor_boundary` accepts 0.78 against 0.80 and rejects 0.779999 for each mode. Missing groups and mode baselines fail. `test_hash_replay_floor` runs in the last CI shard and forbids live translation and model loading. |
| 84-08-03 | Verified | Offline checks below. |

## Artifacts, links and data flow

GSD `verify.artifacts` passed all eight plans in order (7, 4, 10, 9, 5, 5, 2, 5 entries). The automated link checker returned zero matches for the eight descriptive links. Manual tracing verified each connection.

1. `config.py:414–419,1253–1254` supplies the optional request to `store.py:102–112,551–559`. The reader resolves stored metadata. `find.py:151–166,409,474–476` checks the same value per store.
2. `build.py:219,255,344,857–858` passes the existing or default mode through the plan to schema creation and validation.
3. `translation.py:216,284–293,335–336` tracks failed meetings and counts missing translations. `store.py:584,670` persists retry state and collects warnings. `build.py:359–380` aggregates across collections.
4. `http_server.py:74–84` applies mode after filtering. `answer.py:126` reaches the shared search. MCP applies the same mode in `mcp_search.py:195–207`.
5. `retrieval_eval.py:196,212,234–235` passes the full configuration and renders the provider. `answer_eval.py:21` uses the same answer path. The CLI passes configuration in `cli.py:997`. Search prepares each question using opened stores in `translation.py:125–133`.
6. `doctor.py:215–246` reads store metadata and checks the runtime only for English. It does not load weights. Both doctor cases passed. The missing package case prints `warn translate package missing` followed by a separate `fix:` line.
7. `bench/language_modes.py` calls `bench/compare.py:28–37` for question-aligned differences. The shared bootstrap uses seed 0, 10,000 draws and percentiles 2.5 and 97.5.
8. `tests/test_language_modes.py:152–157` loads the committed baseline, checks the generated report and executes the recorded replay. `.github/workflows/ci.yml:37–42` includes this test in the offline suite.

The changed source files contained no unresolved debt markers. No shell probes were declared. No human checks remain.

## Measurement evidence

The local record and hash reports both cover 240 English questions, five tags and 15 questions each for de, es, fr and uk. The cached model gain was +0.129167 with interval [+0.070833, +0.187500]. The replay gain was +0.100000 with interval [+0.050000, +0.154167]. Both English lower bounds exceed the follow-up threshold. The report names milestone 14 for the 19 time questions with gain −0.105263. Verification used the accepted cached run and did not overwrite the recordings.

## Behavioral checks

Each named test ran separately with `UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --frozen --no-sync pytest -q` and the corresponding test node. All 12 cases passed.

- `tests/test_translation_ingest.py::test_unset_mode_existing_store`
- `tests/test_build_lifecycle.py::test_mixed_collection_modes`
- `tests/test_translation_ingest.py::test_implicit_missing_extra_retry`
- `tests/test_build_lifecycle.py::test_build_missing_extra_retry`
- `tests/test_question_answer.py::test_answer_eval_provider_parity`
- `tests/test_retrieval_eval.py::test_retrieval_find_provider_parity`
- `tests/test_cli_doctor.py::test_doctor_language_status`
- `tests/test_language_modes.py::test_floor_boundary`

The offline `bench/language_modes.py replay` command passed. A separate read-only comparison of `run(CORPUS, REPLIES, record=False)` with the hash section returned exact equality for all ten groups.

## Offline checks

- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --locked pytest -q` passed. 4,136 passed, 5 deselected, 1 expected failure and 2 warnings in 532.48 seconds. The expected failure covers ranking deferred to milestone 13.
- `uv run --offline --locked ruff check .` passed.
- `openspec validate --all --strict` passed all 26 checks.
