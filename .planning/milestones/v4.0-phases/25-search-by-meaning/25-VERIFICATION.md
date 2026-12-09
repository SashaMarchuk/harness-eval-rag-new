---
phase: 25-search-by-meaning
verified: 2026-12-09T11:52:25Z
status: passed
score: 4/4 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/milestones/v4.0-phases/25-search-by-meaning/25-01-PLAN.md", ".planning/milestones/v4.0-phases/25-search-by-meaning/25-01-SUMMARY.md", "src/mnv/cli.py", "src/mnv/semantic.py", "tests/test_cli_semantic.py"]
covered_digest: "v4:sha256:dfba6e3f7cc3a8f60aaeeb5e51288cc9b51f2667d2bc57217b31ebcc808bd701"
---

# Phase 25 verification

Initial verification of ticket 48 at commit `a96f433`. Plan 25-01 and the roadmap both point to [SEM-001](../../../../openspec/changes/archive/2026-12-09-add-layered-embeddings/specs/semantic-search/spec.md). All four plan must-haves and all six OpenSpec scenarios passed.

## Scenario evidence

All named tests below ran in `tests/test_cli_semantic.py` against temporary DuckDB stores.

| OpenSpec scenario | Observed result |
| --- | --- |
| Result lines | `test_result_fields` compared every output field against a separate query of the ingested utterances, segments and meetings. It checked ranks, IDs, three decimal places, timestamps including meeting zero time, labels and 160-character previews. |
| A question finds the batch job line | `test_batch_job_console` ran the installed ingest and semantic commands on the sample data. The query returned one line, ranked first, with utterance ID `2026-11-17-incident-retro#u0002` and empty stderr. |
| Meetings only | `test_meeting_sample_in_custom_store` returned three meetings for “status page” from an explicit store directory. The first ID was `2026-11-17-incident-retro`. |
| The store's embedder is used | `test_stored_hash_overrides_environment` queried a hash store for “billing” with model2vec selected in the environment and its constructor set to fail if called. The query returned five rows. The stored name `hash-256-v1` selects the hash factory in `semantic.py`. |
| No store | `test_missing_store` observed exit 1, empty stdout, and one stderr line directing the user to run `mnv ingest`. The directory stayed empty. |
| Bad arguments | All five cases of `test_invalid_arguments_before_store` returned usage on stderr, empty stdout and exit 2. |

## Ranking and wiring

`test_all_layers_share_tie_order_and_limit` checked the implicit and explicit all-layer selections against IDs sorted independently across all three tables. It verified the default five and maximum twenty. `test_global_scores_before_rounding` verified the global order with positive and negative scores, including two distinct scores that both display as 0.125.

The GSD artifact query passed 3/3. Its key-link query reported “Target not referenced in source” for all three paths. Direct inspection and the passing CLI tests establish each connection:

| Source | Verified connection |
| --- | --- |
| `src/mnv/cli.py` | `main` dispatches to `_run_semantic`, which imports and calls `mnv.semantic.semantic_search`. It formats returned hits directly. |
| `src/mnv/semantic.py` → `src/mnv/embeddings.py` | The stored backend name selects the explicit alias for `get_embedder`. The resulting query vector is passed to `np.dot` for each selected row. |
| `src/mnv/semantic.py` → `src/mnv/store.py` | The reader imports `STORE_FILE`, opens the ingest database read-only, and queries its metadata and layer projections. IDs, labels, times, text and vectors come from those rows. Hits sort by descending raw score and ascending ID before the limit. |

## Verification commands

| Command | Result |
| --- | --- |
| `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest` | Exit 0. 545 passed, including all 18 semantic CLI cases. Two opt-in model tests were deselected by the repository default. |
| `UV_OFFLINE=1 HF_HUB_OFFLINE=1 uv run pytest -q tests/test_cli_semantic.py::test_global_scores_before_rounding` | Exit 0. One passed. |
| `UV_OFFLINE=1 uv run ruff check .` | Exit 0. All checks passed. |

No outstanding acceptance gaps, debt markers in the changed implementation and tests, or human verification items.

## v4.0 closeout revalidation

Harness independently validated commit `3e43c02e4d9ba5a85bf5516ecd196fced8ccdda2` (passed with remarks). The tested commit is an ancestor of the merged implementation at `9d8d5accef98ed7666f62739e09b8508f6bcc8f1`. [PR #54](https://github.com/SashaMarchuk/harness-eval-rag-new/pull/54)

On that merged revision, locked dependency sync and Ruff passed. The offline default test run passed 545 tests. Both cached-model tests passed in the explicit model run. Installed CLI checks covered first ingest, unchanged re-ingest, BM25 index preservation, and semantic search against stores built with both embedders.
