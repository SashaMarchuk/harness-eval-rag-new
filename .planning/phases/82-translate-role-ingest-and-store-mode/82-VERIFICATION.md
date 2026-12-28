---
phase: 82-translate-role-ingest-and-store-mode
verified: 2026-12-28T07:09:34Z
status: passed
score: 6/6
covered_files: [".planning/phases/82-translate-role-ingest-and-store-mode/82-01-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-01-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-02-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-02-SUMMARY.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-03-PLAN.md",".planning/phases/82-translate-role-ingest-and-store-mode/82-03-SUMMARY.md","README.md","docs/audit/translation.md","pyproject.toml","src/mnv/build.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/http_server.py","src/mnv/ingest.py","src/mnv/layers.py","src/mnv/local_translation.py","src/mnv/mcp_describe.py","src/mnv/mcp_fetch.py","src/mnv/mcp_query.py","src/mnv/mcp_query_safety.py","src/mnv/mcp_search.py","src/mnv/mcp_server.py","src/mnv/role_chat.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/store.py","src/mnv/translation.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_ingest.py","tests/test_config.py","tests/test_config_docs.py","tests/test_console_script.py","tests/test_eval_ci.py","tests/test_http_answer.py","tests/test_mcp_query.py","tests/test_sources_config.py","tests/test_store.py","tests/test_translation_choice.py","tests/test_translation_ingest.py","uv.lock"]
covered_digest: "v4:sha256:3abcfb2d5ae6ecd946406ceff3f266ff75ac3f3bb28d19288d13bfc18867d4b1"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 82 verification

Ticket 207 (translation ingest), rechecked after the HTTP changes. Checked the proposal, design D1, D2 and D4, the delta specs and all three plans. The roadmap and requirements map the same four IDs. No orphaned IDs.

## Observable checks and coverage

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

## Artifacts and wiring

`verify.artifacts` passed all six plan entries. `verify.key-links` matched the README directly. Five Python links used module imports or CLI calls instead of literal file paths. Manual tracing confirmed these links. The replay fixture loads configuration through ingest. The bad reply test patches `translation.translate`. The interrupted child imports that module and the mismatch test reads the store through the CLI. The runtime test intercepts the local adapter import.

`store.py` checks mode before writes. `translation.py` reads recordings before provider dispatch and saves completed replies outside the store. `layers.py` carries both forms to keyword indexing. `show.py` reads the stored original. No unresolved debt markers found in changed code. No shell probes declared.

## Plan 03 and follow-up

The previous verification checked the same manifest and lock. `uv lock --offline --check` resolved 115 packages. `uv sync --offline --frozen --dry-run --extra translate --python-platform x86_64-unknown-linux-gnu` selected torch 2.9.1+cpu. The manifest places runtime pins in the optional extra. Human review of the final manifest and lock remains a separate gate.

README lines 54–55 and 127–150 cover defaults, switching, replay, privacy, offline tests and the four measured languages. `test_readme_configuration_table_matches_loader` passed. The audit records the lead's comparison for Transformers 5.27.0. All 66 fixed codes belong to the detector classes and exclude English. `test_local_languages` replayed Italian. `test_unsupported_language` checked the Japanese count. The pinned card was unavailable offline for an independent comparison.

In the previous verification, three synthetic calls through `load_model` with fake loaders and Transformers 5.27.0 length preparation returned 257 as the only limit. No generation warnings appeared. No live provider or model calls.

## Commands

Offline flags `UV_OFFLINE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`.

- `uv run --frozen --offline pytest -q tests/test_translation_ingest.py tests/test_config_docs.py tests/test_translation_choice.py tests/test_http_answer.py` passed 66 tests in 9.98 seconds.
- `uv run --frozen --offline ruff check .` passed.
- `CI=1 OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed 26 items.
- `uv run --frozen --offline pytest -q` finished in 460.44 seconds with 3852 passed, 5 deselected and 1 expected failure.

## Gaps

None in the six scenario tests. The final dependency review remains with the lead.

_Verifier: gsd-verifier_
