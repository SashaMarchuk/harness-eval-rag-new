---
phase: 94-embedder-decision
reviewed: 2026-12-29T08:35:20Z
depth: standard
files_reviewed: 16
files_reviewed_list:
  - bench/candidates/embeddings/static.py
  - bench/embedding_decision.py
  - bench/test_embedder_decision.py
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/doctor.py
  - src/mnv/embeddings.py
  - src/mnv/mcp_describe.py
  - src/mnv/mcp_query_safety.py
  - src/mnv/semantic.py
  - src/mnv/store.py
  - tests/test_cli_doctor.py
  - tests/test_embedding_audit.py
  - tests/test_http_access.py
  - tests/test_store_embedders.py
findings:
  critical: 2
  warning: 1
  info: 0
  total: 3
  necessity: 0
status: issues_found
---

# Phase 94 Code Review

## Summary

I reviewed the Python changes in the execution commit against RNK-003 and EMB-001. The audit supports both selections. The English training gain was −0.0009 and the multilingual pool gained 0.456. The README reports the 0.086 loss. The HTTP access fixture uses the multilingual default with deterministic test vectors.

## Narrative Findings (AI reviewer)

### CR-01: Existing stores can trigger a large download

**Severity:** BLOCKER

**File:** `src/mnv/store.py:263-307`

**Issue:** The lead limited the large download to new multilingual stores. The write path uses `stored_width is None` to authorize the download. The identity check returns None for every local store, including a populated one. A cache miss while updating an existing store can therefore initiate the download. Both ingest at line 594 and build at `src/mnv/build.py:885` pass this value. The mixed-store fixture always mocks a cache hit.

**Fix:** Pass the creation state from `initialize` and `not plan.exists` to the loader. Keep the width for remote dimension checks. Test an existing multilingual store with missing weights and a changed source in both commands.

### CR-02: An internal alias enables the large download in English mode

**Severity:** BLOCKER

**File:** `src/mnv/embeddings.py:127-134`

**Issue:** The public environment selector accepts the internal alias `model2vec-multilingual`. With that value and the default English mode, `src/mnv/cli.py:725-738` passes the alias through to the loader. The same happens in build. A new English store can therefore trigger a 512 MB download. The CLI option and role configuration already restrict public choices.

**Fix:** Validate public selectors before resolving internal aliases. Preserve the internal name for stored identities. Test an English store with this environment value and an empty cache.

## Warnings

### WR-01: Remote mismatch omits the rebuild command

**Severity:** WARNING

**File:** `src/mnv/store.py:82-93,271-288`

**Issue:** Choosing an OpenAI-compatible embedder for an existing local store raises in `openai_store_dimension` before reaching the new mismatch message. The same happens when the configured remote model changes. The message names both models but omits the command. The new mismatch test covers only a local hash selector.

**Fix:** Supply the write command when validating remote identities. Keep query diagnostics separate. Test both write commands with a remote role and assert zero provider calls.

## Tests retaining the English pin

- `test_embeddings.py` uses the old pin for loader arguments, selector precedence, error handling and the empty offline cache. `test_embeddings_model.py::test_real_model_ranks_paraphrase` checks the real model's ranking.
- `test_layers_model.py::test_sample_meeting_model_segments` and `test_three_topics_model_segments` use the original segment boundaries. `test_eval.py::test_model2vec_thresholds` and `test_model2vec_console_streams` use the original retrieval floors and console contract.
- `test_cli_ingest.py::test_ingest_defaults_to_pinned_snapshot_at_loader` and `test_installed_ingest_selects_embedder_offline` exercise the English default. `test_ingest_with_conflicting_backend_names_both_identities`, `test_store.py::test_backend_conflict_is_reported_before_model_construction` and `test_build_lifecycle.py::test_embedder_mismatch_changes_nothing_and_loads_no_model` check an explicit conflicting selector. `test_empty_store_loads_no_local_model` checks the explicitly selected identity without loading weights.
- `test_cli_errors.py::test_fixed_diagnostic` checks English loader failures. `test_cli_doctor.py` uses the English cache output in its shared checker and missing-folder test. `test_credential_equal_to_two_fixed_lines_leaves_output_unchanged` keeps the same role across both runs. `test_cli_config.py::test_config_check_defaults`, `test_config_check_lookup_order` and `test_sources_config.py::test_config_check_reports_incomplete_source` check the public provider name.
- `test_demo.py` checks the demo's explicit selector and cache policy. `test_translation_ingest.py::test_ingest_replay_uses_cached_embeddings_only` checks offline replay of an explicit selector.
- `test_benchmark.py::test_headroom`, `test_embedding_audit.py`, `test_language_modes.py::test_hash_replay_floor` and `test_qmsum.py::test_audit` preserve historical comparisons. `test_retrieval_compare.py` uses a scripted encoder with the reference identity.
- `test_cli_semantic.py::test_pinned_backend_resolution`, `test_mcp_server.py::test_describe_model2vec_without_weights` and the mixed fixture in `test_store_embedders.py` need the previous identity to exercise legacy reads. The mixed fixture also checks existing writes, query routing and both model names in mismatch diagnostics.

The disabled-role test remains intact. The access matrix uses a separate indexing configuration with the mode set to multilingual and no selector.

_Reviewer: gsd-code-reviewer_

