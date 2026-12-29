---
phase: 94-embedder-decision
verified: 2026-12-29T09:14:42Z
status: gaps_found
score: 4/5
behavior_unverified: 0
overrides_applied: 0
covered_files: [
  ".planning/phases/94-embedder-decision/94-01-PLAN.md",
  ".planning/phases/94-embedder-decision/94-01-SUMMARY.md",
  ".planning/phases/94-embedder-decision/94-02-PLAN.md",
  ".planning/phases/94-embedder-decision/94-02-SUMMARY.md",
  ".planning/phases/94-embedder-decision/94-03-PLAN.md",
  ".planning/phases/94-embedder-decision/94-03-SUMMARY.md",
  ".planning/phases/94-embedder-decision/94-04-PLAN.md",
  ".planning/phases/94-embedder-decision/94-04-SUMMARY.md",
  ".planning/phases/94-embedder-decision/94-05-PLAN.md",
  ".planning/phases/94-embedder-decision/94-05-SUMMARY.md",
  "README.md",
  "bench/candidates/embeddings/static.py",
  "bench/embedding_decision.py",
  "bench/test_embedder_decision.py",
  "docs/audit/embedding-decision.json",
  "docs/audit/embeddings.md",
  "openspec/changes/ranking-for-every-language/design.md",
  "openspec/changes/ranking-for-every-language/specs/benchmark/spec.md",
  "openspec/changes/ranking-for-every-language/specs/embeddings/spec.md",
  "src/mnv/build.py",
  "src/mnv/cli.py",
  "src/mnv/config.py",
  "src/mnv/doctor.py",
  "src/mnv/embeddings.py",
  "src/mnv/mcp_describe.py",
  "src/mnv/mcp_query_safety.py",
  "src/mnv/semantic.py",
  "src/mnv/store.py",
  "tests/conftest.py",
  "tests/test_cli_doctor.py",
  "tests/test_embedding_audit.py",
  "tests/test_http_access.py",
  "tests/test_http_answer.py",
  "tests/test_http_audit.py",
  "tests/test_http_server.py",
  "tests/test_store_embedders.py"
]
covered_digest: "v4:sha256:f776f7d20ced7d4f2390920e247aaee876525380b1ad279e17a0c478bbae925a"
re_verification:
  previous_status: gaps_found
  previous_score: 3/5
  gaps_closed:
    - Access tests now use the implicit multilingual model.
    - Doctor now checks the default for each inferred mode.
  gaps_remaining:
    - Doctor ignores the recorded embedder when it differs from the mode default.
  regressions: []
gaps:
  - truth: "94-03 RNK-003 store identity"
    status: failed
    reason: "Doctor checked 128M on a multilingual store recording 8M with no selector."
    artifacts:
      - path: src/mnv/doctor.py
        issue: "_stores retains modes alone and _weights selects default_embedder(mode)."
    missing:
      - "Check recorded identities for existing stores and distinguish those checks from mode defaults."
      - "Exercise a legacy multilingual 8M store with only its own weights cached."
---

# Phase 94 verification

Goal from the roadmap is embedder decision. Re-verification covered all five plans. No later phase addresses the remaining gap.

## Evidence

| Plan | Result | Evidence |
| --- | --- | --- |
| 94-01 | Verified | The static adapter caches one encoder for build and query. The lifetime test observed two loads for two adapters and six calls. The strict checks exercised zero, 0.001, -0.03, -0.029, -0.02 and -0.019. |
| 94-02 | Verified against committed results | The paired audit test checked four candidates per mode. The pooled gain was +0.456 with bounds +0.351 and +0.553. QMSum lower bound was -0.021. The training gain was -0.0009 with lower bound -0.0114. Both timing orders appear in the two tables. The eight multilingual trial recalls agree to three decimals. |
| 94-03 | Failed | Existing writes retained both identities. Explicit conflicts returned 1 and preserved bytes. At 100 MB the notice was absent. At 101 and 512 MB the uncached notice preceded the loader. The cached 512 MB case was silent. Doctor correctly checks inferred modes but misses the recorded identity in the legacy case below. |
| 94-04 | Verified | Both find cases returned 0 and called both models. The mixed fixture also covers ask, HTTP and MCP query embedding. Joint scaling yields 0.5, 1/6 and 0 for the controlled scores. |
| 94-05 | Verified | README records the 0.086 loss and three selector cases. The review lists old-pin tests. The access matrix and shared access fixture use the default. |

## Doctor probe

I created a synthetic multilingual store with `mnv ingest sample.txt --embedder model2vec` under an offline deterministic encoder, then removed the mode configuration and left the selector unset. DuckDB reported `model2vec:minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23`. I made only the 128M loader raise ModelLoadError. The command `mnv doctor --offline` printed `ok language.mode multilingual (store)` and `warn cached weights minishlab/potion-multilingual-128M`. Both `mnv find budget --store index` and `mnv ingest new.txt` returned 0 and loaded 8M. The four doctor tests cover matching defaults only. The inferred case changes the 8M store mode to English before running doctor.

The independent check used the cached 8M model with a synthetic two-speaker transcript. Find returned the budget window. Doctor exited 0 and warned about missing 128M weights. The loader trace contained only `model2vec-multilingual`.

## Artifacts and links

All five artifact checks passed. The automated link checker found no literal target references for the five descriptive links. Manual tracing found the following connections.

- D5 maps to the strict boundary and winner tests through the decision module.
- The replay and timing entry points share the pinned static encoder and the candidate modules. The replay uses recorded replies and the QMSum evaluator. The timing runner uses the adapter build and query methods.
- Configuration supplies the implicit selector to build, ingest and doctor. Existing metadata determines the alias. The backend checks the pinned revision and vector width.
- Find calls semantic store resolution. MCP reads the same identity. The HTTP search test checks both encoder calls.
- The README links to the audit. The audit test reads the Markdown and JSON and recalculates the winners. The README values were checked directly against those tables.

## Behavioral checks

Each named test ran separately with `nice -n 10 uv run --offline --no-sync pytest -q`.

| Test | Passed cases |
| --- | --- |
| tests/test_store_embedders.py::test_multilingual_doctor | 4 |
| tests/test_http_answer.py::test_access_applies | 1 |
| tests/test_http_server.py::test_session_ownership_and_live_revocation | 1 |
| tests/test_http_access.py::test_default_scores_use_only_readable_stores | 1 |
| tests/test_http_audit.py::test_denials_are_logged_once | 1 |
| tests/test_store_embedders.py::test_implicit_writes_preserve_existing_models | 1 |
| tests/test_store_embedders.py::test_explicit_mismatch_preserves_store_bytes | 2 |
| tests/test_store_embedders.py::test_find_uses_each_store_identity | 2 |
| tests/test_store_embedders.py::test_new_store_notice_before_download | 4 |
| tests/test_embedding_audit.py::test_decisions_match_paired_bounds | 1 |
| bench/test_embedder_decision.py::test_encoder_reused_across_build_and_queries | 1 |
| bench/test_embedder_decision.py::test_strict_bounds | 8 |
| bench/test_embedder_decision.py::test_larger_english_candidate_needs_positive_training_bound | 3 |
| tests/test_store_embedders.py::test_http_mixed_search | 1 |
| tests/test_store_embedders.py::test_ask_uses_both_stores | 1 |
| tests/test_store_embedders.py::test_query_by_store | 1 |
| tests/test_store_embedders.py::test_joint_vector_scaling | 1 |
| tests/test_cli_ingest.py::test_disabled_embed_role_preserves_store_state | 2 |
| bench/test_embedder_decision.py::test_benchmark_cardinalities | 1 |
| bench/test_embedder_decision.py::test_largest_passing_gain_and_fallback | 1 |
| tests/test_store_embedders.py::test_mixed_build_shares_download_for_new_store | 1 |
| tests/test_store_embedders.py::test_existing_multilingual_store_requires_cached_weights | 2 |

The count test accepted 240, 60 and 481 questions. Adding one to each group separately raised a count error. The access fixture clears MNV_EMBEDDER before requesting the shared stores. It checks the 128M identity in both databases. The HTTP answer, audit and server tests use this fixture. The access matrix uses a separate multilingual configuration for indexing.

## Coverage

RNK-003 maps to all five plans. EMB-001 is covered by the pinned identity and store tests. The lead decisions were “English mode: potion-base-8M stays.” and “Multilingual mode: potion-multilingual-128M”. The audit and code agree with both. The disabled role test remains intact. The review lists loader, precedence, compatibility and historical comparison cases. Tests setting the environment to model2vec to verify a stored hash backend use that selector as a conflicting input only.

The parent ran both timing orders. Three candidate snapshots were unavailable. The machine rule against real meeting data prevented QMSum replay. The audit supplies the QMSum figures.

Both pins accepted 256 dimensions and rejected 257 in a controlled loader probe. A synthetic corpus of 1,200 entries per format produced 103 TXT windows, 103 DOCX windows, 109 JSON windows and 97 windows each for SRT and VTT. Ingest and find exited 0. A second ingest reported all five files unchanged.

The offline baseline matched every synthetic group in both modes across 300 questions per mode. The two timing runs gave build times of 1.222 and 1.203 seconds and query p95 of 253.47 and 104.53 ms. Both runs of each alternative stopped at the missing snapshot. The 66 focused tests passed.

The full offline suite ran with `nice -n 10 env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q`. It passed 4,235 tests with five model tests deselected and two deprecation warnings. Ruff passed. Strict OpenSpec validation passed all 27 items.

## Advisory

No additional debt markers or deferred items found. No human check is required for the reproducible doctor gap.
