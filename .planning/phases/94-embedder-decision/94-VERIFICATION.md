---
phase: 94-embedder-decision
verified: 2026-12-29T10:28:12Z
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
covered_digest: "v4:sha256:ecb7d32cb36719d38d5886b68a6c8767169d63ca29e81082b52fc9569134188d"
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed:
    - Doctor checked both stored models under all five selector cases.
  gaps_remaining:
    - Independent replay of the candidate measurements.
  regressions: []
gaps:
  - truth: RNK-003 plan 94-02 replay
    status: partial
    reason: Three candidate snapshots were unavailable. The machine rules prohibit real meeting data.
    artifacts:
      - path: docs/audit/embeddings.md
        issue: The recorded results passed the decision test. Independent reproduction remains incomplete.
    missing:
      - Local candidate snapshots and a permitted evaluation environment for QMSum.
---

# Phase 94 verification

Goal from the roadmap is embedder decision. Re-verification covered all five plans. RNK-003 and EMB-001 are the canonical references.

## Evidence

| Plan | Result | Evidence |
| --- | --- | --- |
| 94-01 | Verified | The static adapter caches one encoder for build and query. The lifetime test observed two loads for two adapters and six calls. The strict checks exercised zero, 0.001, -0.03, -0.029, -0.02 and -0.019. |
| 94-02 | Partial | The paired audit test checked four candidates per mode. The pooled gain was +0.456 with bounds +0.351 and +0.553. QMSum lower bound was -0.021. The training gain was -0.0009 with lower bound -0.0114. Both timing orders appear in the two tables. The eight multilingual trial recalls agree to three decimals. Independent replay was incomplete. |
| 94-03 | Verified | Existing writes retained both identities. Explicit conflicts returned 1 and preserved bytes. At 100 MB the notice was absent. At 101 and 512 MB the uncached notice preceded the loader. The cached 512 MB case was silent. Doctor checked each recorded model in both cache permutations. |
| 94-04 | Verified | Both find cases returned 0 and called both models. The mixed fixture also covers ask, HTTP and MCP query embedding. Joint scaling yields 0.5, 1/6 and 0 for the controlled scores. |
| 94-05 | Verified | README records the 0.086 loss and three selector cases. The review lists old-pin tests. The access matrix and shared access fixture use the default. |

## Doctor probe

I created a synthetic multilingual store with `mnv ingest sample.txt --embedder model2vec` using an offline deterministic encoder. I removed the mode configuration and left the selector unset. The snapshot substitute accepted only 8M. The command `mnv doctor --offline` returned 0 and printed `ok language.mode multilingual (store)` and `ok cached weights minishlab/potion-base-8M`. Both `mnv find budget --store index` and `mnv ingest new.txt` returned 0. The three loader calls all used 8M.

The mixed-store test independently made each model unavailable under implicit selection, hash, off, explicit model2vec and an environment override. Doctor reported a warning for the missing model and success for the cached one. The alias flows from store metadata through `check_store_embedder` into `_weights`. The loader was quiet and local only. Each model was checked once per run. The four inferred and configured mode cases also passed with the snapshot substitute.

## Artifacts and links

All five artifact checks passed. The automated link checker found no literal target references for the five descriptive links. Manual tracing found the following connections.

- D5 maps to the strict boundary and winner tests through the decision module.
- The replay and timing entry points share the pinned static encoder and the candidate modules. The replay uses recorded replies and the QMSum evaluator. The timing runner uses the adapter build and query methods.
- Configuration supplies the implicit selector to build, ingest and doctor. Existing metadata determines the alias. The backend checks the pinned revision and vector width.
- Find calls semantic store resolution. MCP reads the same identity. The HTTP search test checks both encoder calls.
- The README links to the audit. The audit test reads the Markdown and JSON and recalculates the winners. The README values were checked directly against those tables.

## Behavioral checks

The earlier verification used `nice -n 10 env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run --offline --no-sync pytest -q`. This run used `nice -n 10 env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q` on each doctor test, the access matrix, implicit writes, explicit conflicts, find, download and audit checks. The remaining rows record earlier evidence.

| Test | Passed cases |
| --- | --- |
| tests/test_store_embedders.py::test_doctor_checks_each_stored_model_in_one_mode | 10 |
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

The count test accepted 240, 60 and 481 questions. Adding one to each group separately raised a count error. The access fixture clears MNV_EMBEDDER before requesting the shared stores. It checks the 128M identity in both databases. The HTTP answer, audit and server tests use this fixture. The access matrix uses a separate multilingual configuration for indexing.

## Coverage

RNK-003 maps to all five plans. EMB-001 is covered by the pinned identity and store tests. The lead decisions were “English mode: potion-base-8M stays.” and “Multilingual mode: potion-multilingual-128M”. The audit and code agree with both. The disabled role test remains intact. The review lists loader, precedence, compatibility and historical comparison cases. Tests setting the environment to model2vec to verify a stored hash backend use that selector as a conflicting input only.

The lead also specified “The provider rule stays”. The disabled role test still passed both cases. The old-pin review covers exact model identities, historical fixtures, loader and selector behavior. The missing-cache doctor test explicitly selects the English pin to exercise the loader on a hash fixture. The format 1 refusal test uses the public selector to prove the format check precedes model loading.

## Boundary and volume probes

Both pins accepted 256 dimensions and rejected 257 with controlled snapshots. The notice test observed no line at 100 MB and one line before loading at 101 MB. The paired decision tests checked equality and a 0.001 increment at each lower bound. The training check rejected zero and accepted 0.001.

A synthetic corpus with 1,200 entries each in TXT, DOCX, JSON, SRT and VTT produced 120 windows and 19 segments per file. The default multilingual identity was recorded. The first search required an explicit store because this standalone fixture had no collections. `mnv find budget --store index` returned results. A second ingest reported all five files unchanged. An explicit 8M write returned 1, named both models and the rebuild command, and preserved every database byte.

## Replay scope

The synthetic baseline matched the audit in both modes. English recall was 0.725 on BEN-001 and 0.950 on BEN-007. Multilingual recall was 0.5875 and 0.2667 respectively. The multilingual pool scored 0.1667. Recomputing the gains from the recorded recalls confirmed both winners. Two multilingual candidates passed. No English alternative passed.

An isolated count probe supplied synthetic rows to the benchmark entry point with conversion and scoring replaced by fixtures. Validation accepted 70 meetings and 481 questions. It rejected 71 meetings and 482 questions separately. Training accepted 162 meetings and 1,095 questions. It rejected 163 meetings and 1,096 questions separately.

The current verification ran both timing orders with the offline benchmark runner. The baseline completed all 240 questions in each order. A reverse run measured 0.775 seconds to build and 96.17 ms at query p95. The two 32M models and the multilingual 128M model returned LocalEntryNotFoundError in both orders and in both synthetic modes. The machine rule against real meeting data prevented QMSum replay. The decision check used the committed paired results and the audit. The training figures agree with the lead to four decimal places.

An independent old-store probe used cached 8M weights. It ingested 360 synthetic entries per format and repeated each ingest with no selector. TXT, VTT, SRT, JSON and DOCX produced five meetings and 1,082 utterances. The search exited 0. The focused suite passed 144 tests with two deprecation warnings, including the benchmark tests outside the default test path.

The full offline pytest suite passed 4,245 tests with five model tests deselected and two deprecation warnings. Ruff passed. Strict OpenSpec validation passed all 27 items.

## Advisory

The audit is the source for the unavailable replay measurements. Independent reproduction remains incomplete.
