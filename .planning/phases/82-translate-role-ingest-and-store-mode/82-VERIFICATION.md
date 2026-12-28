---
phase: 82-translate-role-ingest-and-store-mode
verified: 2026-12-28T16:57:56Z
status: human_needed
score: 16/17
covered_files: [".planning/phases/82-translate-role-ingest-and-store-mode/82-01-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-01-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-02-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-02-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-03-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-03-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-04-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-04-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-05-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-05-SUMMARY.md","README.md","bench/language_detection.py","bench/translation.py","bench/translation_data.py","docs/audit/translation.md","openspec/changes/translate-to-english/design.md","openspec/changes/translate-to-english/specs/translation/spec.md","pyproject.toml","security/audit.py","src/mnv/build.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/http_server.py","src/mnv/ingest.py","src/mnv/layers.py","src/mnv/local_translation.py","src/mnv/mcp_describe.py","src/mnv/mcp_fetch.py","src/mnv/mcp_query.py","src/mnv/mcp_query_safety.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/role_chat.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/store.py","src/mnv/translation.py","tests/test_build_lifecycle.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_ingest.py","tests/test_config.py","tests/test_config_docs.py","tests/test_console_script.py","tests/test_dependency_audit.py","tests/test_eval_ci.py","tests/test_http_answer.py","tests/test_mcp_query.py","tests/test_sources_config.py","tests/test_store.py","tests/test_translation_bench.py","tests/test_translation_choice.py","tests/test_translation_groups.py","tests/test_translation_ingest.py","uv.lock"]
covered_digest: "v4:sha256:e7da4fea0c31aeb21dc60b0fda1a19624499077c388323f1517edd356b860252"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 9/10
  gaps_closed: []
  gaps_remaining: []
  regressions: []
human_verification:
  - test: "SEC-004 hosted audit for ticket 254"
    expected: "A successful audit job on the candidate pull request head."
    why_human: "The engine controls pull request creation. The operator must confirm the hosted result."
shipping_gates:
  - id: SEC-004
    status: pending
    check: "The operator must confirm a successful hosted audit on the exact combined pull request head before merge."
---

# Phase 82 verification

## Plan 05, ticket 252 (meeting language detection and batched ingest)

Candidate `09a8665` (review fixes). The roadmap lists five plans and four phase IDs. All seven checks in plan 05 passed. The earlier nine local checks stand. The sole pending item is the hosted SEC-004 dependency audit from plan 04 at shipping.

### Observable checks

| Plan 05 | Status | Evidence |
| --- | --- | --- |
| 1. TRN-003, D4 | Verified | `translation.py:32–45,166–183` feeds each transcript's ranked scores into the vote and stores the chosen code. `test_meeting_languages` queried ordered language, original and output columns for sss, se, seeee, sfe, eee and jj using the real detector and a fake translator. `test_language_threshold` and `test_short_meeting_votes` exercised both boundaries. |
| 2. TRN-003, D4 | Verified | `translation.py:48–54,177–186,248–253` feeds the summary. `test_script_length` covered seven scripts, punctuation, mixed Han and Latin, and whitespace. `test_short_summary` observed one failed, one unsupported (ja) and two short. `test_unsupported_language` and `test_piece_failure_retry` passed. |
| 3. TRN-001, D2 | Verified | `local_translation.py:10,44–68` uses adapter version 3. `test_sentence_identity` compared exact stored strings, including spaces, with one German and two Spanish pieces. `test_sentence_marks`, `test_long_spans`, `test_previous_local_cache` and `test_warning_isolation` checked boundaries, old cache exclusion and visibility of a second warning. |
| 4. TRN-003, TRN-005, STO-001 | Verified | `test_live_parsed_meetings` counted 70 weak references in each mode, within 32 and one respectively, with zero survivors and 70 stored rows. `store.py:518–528,587–616` calls the same preparation as `build.py:352–361`. `test_sorted_batches_restore_order` observed 32 and 8 sorted pieces and exact source order in the store. `test_collection_build` passed. |
| 5. TRN-007, STO-002 | Verified | `store.py:547–619` commits once. `test_rollback_after_first_group_keeps_translations` observed 32 inserts, only the original row after rollback and one new translation on retry. `test_reingest_old_english_meeting` recovered the skipped Spanish text with one call and reused the compatible reply. `test_interrupted_ingest` observed exit 42 after 50, no database, 70 more calls and the line `Translated 100 utterances, 20 left, 0 files left`. `test_progress_across_groups` observed 100 done, 28 left and six files left. |
| 6. TRN-003, D4 | Verified | `bench/language_detection.py:23–108` uses the shared detector, seed 7, the first 500 devtest rows and complete groups. I verified the cached parquet against the manifest and recalculated the audit's 16 rows. The 40-piece maxima were 5/392 (1.28%) and 20/1573 (1.27%). At 12 pieces the Spanish minority case missed 56/394 (14.21%). The audit explains the vote threshold and cites the lead's 11.3% trial. |
| 7. TRN-001, D2, D3 | Verified | The committed offline run in `docs/audit/translation.md` records six separate successes for `3.14`, `2.5.1`, `v1.2.3`, `4.18.2`, `config.yaml` and `example.org`. One model instance translated 200 ten-word sentences in 32.866 s and 2.899 s (11.34×), with 0/200 differences. The audit records matching unrounded batched chrF scores and 26/27 protected tokens. I checked the script and the saved measurement. |

### Review regressions

- `test_repeated_provider_utterances` passed with and without recording. Two identical Spanish inputs produced one call, two progress completions and two identical rows. Recording produced one entry. Replay made no further call. The worker also replayed the recording into a second file and observed four stored rows. `translation.py:188–207` now saves before the next lookup.
- `test_padded_completion_alongside_exhausted_row` passed with `[0, 2, 1] + [0] * 254` and `[0] + [3] * 256`. The result was `[ENGLISH, None]`. `local_translation.py:72–89` checks the generated portion of each row independently, with maximum length 257 and forced end disabled.
- `test_repeated_local_utterances_and_cached_progress` observed one call for 201 repeats and one recorded entry. The cached run reported 100 and 200 with 101 and one left. `translation.py:157–164,212–246` handles the final piece, shared replies and progress.

### Artifacts, links and coverage

`verify.artifacts` passed 3/3 for plan 05. The literal path checker `verify.key-links` returned 0/3. Manual tracing confirmed all three Python imports and calls. `store.py:36,528` calls `Translations.prepare`. `translation.py:15,216,222` calls the local model and splitter. `bench/language_detection.py` calls `meeting_languages` and `eligible` and writes computed counts to the audit. The named tests exercised the ingest links. The benchmark tests cover the mix, unsupported counts, thresholds and ordering.

`git diff --name-only a1d8206 HEAD` confirmed plan 05 scope. The design covers D2 and D4, the delta spec covers TRN-003 and TRN-007, and README lines 152–156 document the behavior. All four phase IDs map to plans. No other phase changed. The question detector, model identity and ranking code match the planning base. The tests use synthetic inputs. No FLORES corpus was added. No unresolved debt markers or shell probes surfaced.

### Commands

- `HF_HUB_OFFLINE=1 uv run --offline --no-sync pytest -q tests/test_translation_ingest.py::<name>` ran the eight named checks below separately. The same command with `test_translation_groups.py` ran five more. All 22 cases passed.
- Ingest checks `test_padded_completion_alongside_exhausted_row`, `test_repeated_provider_utterances`, `test_interrupted_ingest`, `test_sentence_identity`, `test_meeting_languages`, `test_sorted_batches_restore_order`, `test_warning_isolation`, `test_piece_failure_retry`.
- Group checks `test_live_parsed_meetings`, `test_progress_across_groups`, `test_rollback_after_first_group_keeps_translations`, `test_reingest_old_english_meeting`, `test_repeated_local_utterances_and_cached_progress`.
- `uv run --offline --no-sync ruff check .` passed. `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed 26/26. `git diff --check a1d8206 HEAD` passed.
- `UV_OFFLINE=1 uv run --offline --no-sync python -c` checked the cached manifest and audit arithmetic. All 16 rows, six tokens and the timing ratio passed. The original measurement command appears in the audit.
- `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run --offline --no-sync pytest -q` finished with 4018 passed, 5 deselected and 1 expected failure in 444.15 seconds.

### Notes

The pending hosted dependency audit belongs to shipping. No outstanding ticket 252 checks.

## Plan 04, ticket 254 (long translations and CPU audit)

The six earlier checks and three local checks passed. The tenth check covers the hosted audit. Plan 82-04 schedules it at shipping. Ticket 254 has no candidate pull request yet.

### Current verification

I verified the candidate at `602c635`. The phase evidence fingerprint matched. The roadmap lists four plans. All nine local checks passed. The hosted audit remains pending. Ticket 254 comment 18 states, “The hosted audit stays pending until the pull request exists and is a condition of the merge, not of verification or validation.”

- `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline --locked pytest -q tests/test_translation_ingest.py tests/test_translation_choice.py tests/test_dependency_audit.py tests/test_build_lifecycle.py::test_refused_replacement_keeps_indexed_meeting` passed 69 tests. Separate runs of `test_ordered_sentences`, `test_piece_failure_retry`, `test_previous_local_cache`, `test_cpu_pin` and `test_cpu_scan_errors` passed all nine cases.
- `uv run --offline --locked ruff check .` passed. `CI=1 OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 26 items. `uv run --locked python security/audit.py` scanned 108 packages with zero findings and zero blocking. The CI workflow calls that command on Ubuntu.
- `uv lock --offline --check` resolved 115 packages. The Linux dry run below selected torch 2.14.1+cpu. The integration diff showed only the cache identity change in `translation.py`. The benchmark and ignore list had empty diffs. Design D2 gained one sentence.
- I expanded the four documented source templates and checked each split against the ordered source list. All 160 matched. The recorded English text matched the 40 expected sentences exactly. The revision matched the adapter. The previous offline model run below compared all four replies to that text.
- The GSD artifact check passed all three entries. The literal link check missed both Python links. I traced the local call and cache identity in `translation.py` and the scanner import and `main` calls in `test_dependency_audit.py`. The named tests exercised both paths. No disabled tests or unresolved debt markers appeared in the checked files.

The full suite evidence below applies to this candidate. `git diff --name-only a7b22b7 HEAD` lists only the phase review and verification records. I reused the successful run. The earlier validator run on `d765d14` reported a command slot timeout in `tests/test_command_provider.py` in the full suite. The isolated run passed on that commit. The execution summary lacks the exact parameter ID. The refused replacement test failed alone there. The clock correction resolved it. The subsequent full suite passed both cases.

### Execution evidence after the clock correction

The routing clock correction in `a7b22b7` matches the reference test in `5a4ce44`. The first line fixes the time read by `save_decisions` in `src/mnv/routing.py:276`. Both builds still compare complete routing rows. The follow-up review in `fca1f1a` changed only the review record.

The execution run on `a7b22b7` finished with 3943 passed, 5 deselected and 1 expected failure in 1173.67 seconds using `UV_OFFLINE=1 UV_LOCKED=1 uv run pytest`. Both the refused replacement and the reparented command session passed. `uv run ruff check .` passed. `openspec validate --all --strict` passed 26 items. `uv run --locked python security/audit.py` reported zero findings across 108 packages.

I ran `uv run --offline --locked pytest -q` separately for `tests/test_build_lifecycle.py::test_refused_replacement_keeps_indexed_meeting`, `tests/test_translation_ingest.py::test_piece_failure_retry` and `tests/test_dependency_audit.py::test_cpu_pin`. All five cases passed. The adapter and audit code match the earlier verification. The hosted audit remains pending for merge.

### Previous verification

The operator accepted local verification at 709ef2e (the prior verification commit). The evidence fingerprint matched. This review reused the full suite and four offline model runs below. The hosted audit remains pending at shipping. The operator requires the exact combined head with ticket 207 (translation integration) before merge.

The verifier reran the ten named tests listed below separately. All 19 cases passed. Ruff passed and strict OpenSpec validation passed 26 items. The locked audit scanned 108 packages with zero findings. The Linux dry run selected torch 2.14.1+cpu. All three artifacts passed. The link checker missed both Python links. Manual tracing confirmed the local adapter import and the audit tests calling the scanner through its main entry point.

- The full offline suite ran with `uv run --offline --frozen pytest -q`. It finished with 3943 passed, 5 deselected and 1 expected failure in 538.44 seconds.

- The verifier repeated all four synthetic translations offline with the pinned model and four CPU threads. Each of the four joined replies matched the documented English text exactly, including every number from 101 through 140. The runtime reported torch 2.14.1, Transformers 5.27.0 and huggingface-hub 2.6.0.
- Separate offline runs of `test_ordered_sentences`, `test_piece_failure_retry`, `test_previous_local_cache` and `test_cpu_pin` passed six cases. The worker ran 64 targeted tests successfully. Ruff passed. Strict OpenSpec validation passed all 26 items. The locked local audit reported zero findings across 108 packages.
- The Linux dry run selected torch 2.14.1+cpu. The integration comparison showed no benchmark or ignore changes. All three plan artifacts passed. Manual tracing confirmed both Python links described below. The evidence fingerprint matched the previous report.
- `gh pr list --head harness/20261227-232310-581956/t254 --json number` returned an empty list. Pull request 253 (earlier translation integration) showed failed and skipped audit checks on its older head. The operator needs a successful job on the candidate head to close this gap.

### Earlier evidence

| ID | Result | Evidence |
| --- | --- | --- |
| TRN-001, TRN-003, TRN-007 | Verified | `test_piece_failure_retry` passed both cases. The second piece exceeded the input limit or stopped at 257 tokens without an end token. The store retained both original fields. Ingest counted one failure and wrote no cache or recording. The next ingest translated both pieces again. A third ingest reused the completed result. |
| TRN-002 | Verified | The revision in `docs/audit/translation.md` matches `LOCAL_REVISION`. The recorded offline run used torch 2.14.1, Transformers 5.27.0 and huggingface-hub 2.6.0. Spanish, French, German and Ukrainian each recorded 40/40. I checked the shared English output against the ordered list of empty boxes numbered 101 through 140. |
| SEC-004 | Verified locally | `test_cpu_pin` passed both policy cases. `test_cpu_scan_errors` rejected skipped, missing and mismatched packages. The locked scan passed locally. The hosted audit is pending at shipping. |

### Translation and cache evidence

The fake tokenizer received the 30 sentences in order. The stored result joined 30 replies with spaces. The 100-word test yielded 40, 40 and 20 words without punctuation. Each of the three preferred marks produced 30, 30 and 40 words. The abbreviation and decimal test retained every non-space character across the splits. It also checked full-width marks, ellipses and a line break.

`local_translation.py` checks the token count before generation. It disables forced end tokens. The test at the limit accepted a genuine end token. A failed piece raises `ProviderError` before the join returns. `translation.py:118–157` returns early before either write and preserves the original row.

The local identity includes adapter version 2. `test_previous_local_cache` seeded the old key and observed one fresh call and two cache entries. The three provider cases passed a complete two-sentence prompt. The detector is unchanged. Design D2 records the split.

### Audit evidence

The Linux dry run selected torch 2.14.1+cpu. The fake scanner received 2.9.1 for 2.9.1+cpu with the marker intact. Both versions appeared in the output. A fix returned 1. A finding without a fix returned 0. The ignore file and benchmark pins match the integration base.

The lead confirmed the benchmark result in ticket comment 7. “The quality condition for the merge is met.” The audit records equal scores in all four languages and 26 of 27 protected tokens. The lead retains final review of the lock diff.

The local command `uv run --locked python security/audit.py` scanned 108 packages with zero findings and zero blocking. The earlier verification found no pull request for the correction. Pull request 253 covers the earlier integration commit. Its failed and skipped checks apply only to that revision. The candidate audit remains pending.

### Checks and wiring

- `verify.artifacts` passed all three plan 04 entries. The literal link checker missed both Python links. `translation.py:14,41,104` imports and calls the adapter and includes its version. `test_dependency_audit.py:11–14` loads the scanner and tests its exported pins and reports through `main`.
- I ran each named test separately with `uv run --frozen --offline pytest -q tests/<file>.py::<test>` and offline model flags. All 19 cases passed. Translation tests covered `test_ordered_sentences`, `test_long_spans`, `test_sentence_marks`, `test_end_token_at_limit`, `test_piece_failure_retry`, `test_previous_local_cache` and `test_explicit_provider`. Audit tests covered `test_cpu_pin`, `test_cpu_scan_errors` and `test_ci_audit`.
- `uv lock --offline --check` resolved 115 packages. `uv sync --offline --frozen --dry-run --extra translate --python-platform x86_64-unknown-linux-gnu` selected the CPU build.
- `uv run --offline ruff check .` passed. `openspec validate --all --strict` passed 26 items. `uv run --offline pytest -q --tb=short` finished with 3943 passed, 5 deselected and 1 expected failure in 691.32 seconds.
- No disabled checks or unresolved debt markers appeared in the changed tests and implementation. The tests compare against explicit input sequences, stored rows, version strings and exit codes. No shell probes were declared.

## Earlier verification of plans 01–03

### Observable checks and coverage

All rows passed in `tests/test_translation_ingest.py`. The six checks in plans 01–03 passed. The previous score was 6/6. No regressions or advisory findings surfaced.

| Plan | ID | Tests and evidence |
| --- | --- | --- |
| 01 | TRN-001 | `test_ingest_replay` compared the stored reply with the fixture, then checked a missing recording against the unchanged store. The provider guard raised on any call. `test_ingest_replay_uses_cached_embeddings_only` verified the loader flag. `test_explicit_provider` and `test_config_override` used fakes. |
| 01 | TRN-001 | `test_bad_reply` checked stored values and failure counts at zero, the length limit and one above it. |
| 01 | TRN-003 | `test_original_kept_and_searchable` checked the Spanish row, Ada, 1–4.25 seconds, positive keyword scores for both phrases, English windows and embedding inputs, and exact show output with two spaces. |
| 01 | TRN-003 | `test_short_and_english` installed a failing translator for all three inputs. `test_language_threshold` covered 0.899 and 0.9. `test_local_runtime` checked a missing import, one diagnostic with both remedies, an absent new database and unchanged existing bytes. |
| 02 | TRN-007 | `test_interrupted_ingest` observed exit 42 after 50 calls and no database. Restart yielded exactly 120 ordered calls across both runs, hence 70 new calls. The progress line reported 100 done and 20 left. `test_retry_failed` and `test_cache_identity` checked retries and cache separation. |
| 02 | TRN-005 | `test_mode_mismatch` checked both directions for find, show and ingest. Exit 1, one stderr line with both modes and `mnv ingest`, unchanged bytes. `test_legacy_store`, `test_mixed_stores` and `test_collection_build` passed. |

### HTTP regression check

TRN-005 also passed in both cases of `tests/test_http_answer.py::test_ask_mode_mismatch_before_answer`. The test selected finance from one or several grants. It checked HTTP 503, one line with both modes and `mnv build`, and a guard against answer-provider calls.

`http_server.py:70–89` applies the configured mode after filtering. `answer.py:111–128` passes the selected stores to `find.py:394–395`. The reader in `store.py:82–107` compares the stored value and raises the mismatch that the HTTP handler returns.

### Artifacts and wiring

`verify.artifacts` passed all six plan entries. `verify.key-links` matched the README directly. Five Python links used module imports or CLI calls instead of literal file paths. Manual tracing confirmed these links. The replay fixture loads configuration through ingest. The bad reply test patches `translation.translate`. The interrupted child imports that module and the mismatch test reads the store through the CLI. The runtime test intercepts the local adapter import.

`store.py` checks mode before writes. `translation.py` reads recordings before provider dispatch and saves completed replies outside the store. `layers.py` carries both forms to keyword indexing. `show.py` reads the stored original. No unresolved debt markers found in changed code. No shell probes declared.

### Plan 03 and follow-up

The previous verification checked the manifest and lock before plan 04 updated PyTorch. `uv lock --offline --check` resolved 115 packages. `uv sync --offline --frozen --dry-run --extra translate --python-platform x86_64-unknown-linux-gnu` selected torch 2.9.1+cpu. The manifest places runtime pins in the optional extra. Human review of the final manifest and lock remains a separate gate.

README lines 54–55 and 127–150 cover defaults, switching, replay, privacy, offline tests and the four measured languages. `test_readme_configuration_table_matches_loader` passed. The audit records the lead's comparison for Transformers 5.27.0. All 66 fixed codes belong to the detector classes and exclude English. `test_local_languages` replayed Italian. `test_unsupported_language` checked the Japanese count. The pinned card was unavailable offline for an independent comparison.

In the previous verification, three synthetic calls through `load_model` with fake loaders and Transformers 5.27.0 length preparation returned 257 as the only limit. No generation warnings appeared. No live provider or model calls.

### Commands

Offline flags `UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`.

- `uv run --frozen --offline pytest -q tests/test_translation_ingest.py tests/test_config_docs.py tests/test_translation_choice.py tests/test_http_answer.py` passed 66 tests in 9.98 seconds.
- `uv run --frozen --offline ruff check .` passed.
- `CI=1 OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed 26 items.
- `uv run --frozen --offline pytest -q` finished in 460.44 seconds with 3852 passed, 5 deselected and 1 expected failure.

### Earlier gaps

None in the six scenario tests. The final dependency review remains with the lead.

_Verifier: gsd-verifier_
