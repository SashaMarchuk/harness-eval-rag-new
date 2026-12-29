---
phase: 94-embedder-decision
reviewed: 2026-12-29T10:18:38Z
depth: standard
files_reviewed: 20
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
  - tests/conftest.py
  - tests/test_cli_doctor.py
  - tests/test_embedding_audit.py
  - tests/test_http_access.py
  - tests/test_http_answer.py
  - tests/test_http_audit.py
  - tests/test_http_server.py
  - tests/test_store_embedders.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 94 Code Review

## Summary

I reviewed the phase changes through 257ffbe (stored search weights) against RNK-003 and EMB-001. The audit supports both lead decisions. “English mode: potion-base-8M stays.” “Multilingual mode: potion-multilingual-128M” follows the pooled gain of 0.456. The English training gain was −0.0009. The README reports the 0.086 loss. The HTTP access fixture uses the multilingual default with deterministic test vectors.

## Narrative Findings (AI reviewer)

The re-review found no open issues. The three fixes preserve the pinned models and add regression coverage for both write commands.

The latest doctor change collects the recorded aliases after each successful store check. It adds the configured write model when applicable and checks each local model once. The mixed-store test makes each model unavailable in turn under implicit selection, hash, off, explicit model2vec and an environment override. The cache checks stay offline. The lead's “The provider rule stays” decision still applies to writes.

- The download fix separates store creation from remote vector width. Existing stores use cached weights. A mixed build can share one download when a new collection has inserts. An empty collection loads no model at creation. Its first later update needs cached weights under the lead's download restriction.
- The selector fix validates environment values before backend resolution. Both commands reject the internal alias. Stored identities still resolve to their pinned models.
- The diagnostic fix passes the rebuild command to the remote identity check on writes. The new tests check the message, unchanged bytes and zero provider requests for local and remote stores.

## Tests retaining the English pin

- `test_config_docs.py::test_contributor_guidance_covers_offline_models` checks the documented English revision. `test_cli_doctor.py::test_missing_cache` selects the English model to exercise the missing cache on a hash store. `test_store.py::test_old_store_is_refused_before_any_model_load` uses the public selector to check refusal before loading.

- `test_embeddings.py` uses the old pin for loader arguments, selector precedence, error handling and the empty offline cache. `test_embeddings_model.py::test_real_model_ranks_paraphrase` checks the real model's ranking.
- `test_layers_model.py::test_sample_meeting_model_segments` and `test_three_topics_model_segments` use the original segment boundaries. `test_eval.py::test_model2vec_thresholds` and `test_model2vec_console_streams` use the original retrieval floors and console contract.
- `test_cli_ingest.py::test_ingest_defaults_to_pinned_snapshot_at_loader` and `test_installed_ingest_selects_embedder_offline` exercise the English default. `test_ingest_with_conflicting_backend_names_both_identities`, `test_store.py::test_backend_conflict_is_reported_before_model_construction` and `test_build_lifecycle.py::test_embedder_mismatch_changes_nothing_and_loads_no_model` check an explicit conflicting selector. `test_empty_store_loads_no_local_model` checks the explicitly selected identity without loading weights.
- `test_cli_errors.py::test_fixed_diagnostic` checks English loader failures. `test_cli_doctor.py` uses the English cache output in its shared checker and missing-folder test. `test_credential_equal_to_two_fixed_lines_leaves_output_unchanged` keeps the same role across both runs. `test_cli_config.py::test_config_check_defaults`, `test_config_check_lookup_order` and `test_sources_config.py::test_config_check_reports_incomplete_source` check the public provider name.
- `test_demo.py` checks the demo's explicit selector and cache policy. `test_translation_ingest.py::test_ingest_replay_uses_cached_embeddings_only` checks offline replay of an explicit selector.
- `test_benchmark.py::test_headroom`, `test_embedding_audit.py`, `test_language_modes.py::test_hash_replay_floor` and `test_qmsum.py::test_audit` preserve historical comparisons. `test_retrieval_compare.py` uses a scripted encoder with the reference identity.
- `test_cli_semantic.py::test_pinned_backend_resolution`, `test_mcp_server.py::test_describe_model2vec_without_weights` and the mixed fixture in `test_store_embedders.py` need the previous identity to exercise legacy reads. The mixed fixture also checks existing writes, query routing and both model names in mismatch diagnostics.

The disabled-role test remains intact. The access matrix uses a separate indexing configuration with the mode set to multilingual and no selector.

_Reviewer: gsd-code-reviewer_
