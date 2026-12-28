---
phase: 82-translate-role-ingest-and-store-mode
verified: 2026-12-28T14:45:37Z
status: human_needed
score: 9/10
covered_files: [".planning/phases/82-translate-role-ingest-and-store-mode/82-01-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-01-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-02-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-02-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-03-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-03-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-04-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-04-SUMMARY.md","README.md","docs/audit/translation.md","openspec/changes/translate-to-english/design.md","pyproject.toml","security/audit.py","src/mnv/build.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/http_server.py","src/mnv/ingest.py","src/mnv/layers.py","src/mnv/local_translation.py","src/mnv/mcp_describe.py","src/mnv/mcp_fetch.py","src/mnv/mcp_query.py","src/mnv/mcp_query_safety.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/role_chat.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/store.py","src/mnv/translation.py","tests/test_build_lifecycle.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_ingest.py","tests/test_config.py","tests/test_config_docs.py","tests/test_console_script.py","tests/test_dependency_audit.py","tests/test_eval_ci.py","tests/test_http_answer.py","tests/test_mcp_query.py","tests/test_sources_config.py","tests/test_store.py","tests/test_translation_choice.py","tests/test_translation_ingest.py","uv.lock"]
covered_digest: "v4:sha256:4ec0b239037eb6dc09b1e585e052d6fcdedb794b4c08e9ad61cbbdad8ec8395c"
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
