---
phase: 21-embeddings
verified: 2026-12-09T11:52:25Z
status: passed
score: 6/6 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".github/workflows/ci.yml", ".planning/milestones/v4.0-phases/21-embeddings/21-01-PLAN.md", ".planning/milestones/v4.0-phases/21-embeddings/21-01-SUMMARY.md", ".planning/milestones/v4.0-phases/21-embeddings/21-02-PLAN.md", ".planning/milestones/v4.0-phases/21-embeddings/21-02-SUMMARY.md", ".planning/milestones/v4.0-phases/21-embeddings/21-03-PLAN.md", ".planning/milestones/v4.0-phases/21-embeddings/21-03-SUMMARY.md", "AGENTS.md", "README.md", "openspec/changes/archive/2026-12-09-add-layered-embeddings/proposal.md", "openspec/changes/archive/2026-12-09-add-layered-embeddings/specs/embeddings/spec.md", "openspec/config.yaml", "pyproject.toml", "src/mnv/cli.py", "src/mnv/embeddings.py", "tests/conftest.py", "tests/test_cli_ingest.py", "tests/test_cli_semantic.py", "tests/test_console_script.py", "tests/test_embeddings.py", "tests/test_embeddings_model.py", "uv.lock"]
covered_digest: "v4:sha256:e3bdbd5c49171577e3ee8edd84193e54a6a129ed0ba61adba586593c361a62f7"
deferred:
  - truth: Ingest option parsing, exit status, stderr and store creation
    addressed_in: "Phase 24 (ticket 47)"
    evidence: "21-VALIDATION.md assigns the ingest subprocess scenarios to the mnv ingest phase."
  - truth: Queries use the stored embedder identity
    addressed_in: "Phase 25 (SEM-001)"
    evidence: "The embeddings delta references SEM-001 for queries."
---

# Phase 21 verification

All four acceptance criteria for ticket 44 passed at commit `6e868c5`. The checks below cover both phase plans and the phase-owned scenarios in the [embeddings delta](../../../../openspec/changes/archive/2026-12-09-add-layered-embeddings/specs/embeddings/spec.md).

| Plan check | Result | Evidence |
| --- | --- | --- |
| Hash vectors and repeatability (EMB-001) | Verified | `test_hash_vector` matched the five signed coordinates for the billing example. `test_hash_batch` exercised the complete stop list, tokenless rows, repeated tokens and ordered input. `test_process_repeatability` compared raw vector bytes across interpreters with different hash seeds. The ticket worker independently compared 553 vectors against the spec algorithm and reported exact equality. |
| Offline defaults (EMB-002) | Verified | With an empty model cache, network denied and the caller requesting model2vec, the default suite passed, including the fixture assertions for hash and offline mode. The cache contained zero files afterward. |
| Default model, revision and selector (EMB-001) | Verified | Both variants of `test_pinned_model_loader` observed `snapshot_download` receiving `minishlab/potion-base-8M` and `bf8b056651a2c21b8d2565580b8569da283cab23`. Its returned directory went to `StaticModel.from_pretrained` with `force_download=False`. The unset selector used that loader. `test_backend_selection` exercised explicit hash precedence and invalid selections. |
| Load error at the library boundary (EMB-002) | Verified | The snapshot and local-weight failure tests raised the typed exception with the single line `Could not load minishlab/potion-base-8M`. A separate interpreter reproduced that error with an empty offline cache. |
| Marker selection and real-model ranking (EMB-002) | Verified | Default and explicit marker collections were disjoint. Only the explicit selection contained `test_real_model_ranks_paraphrase`. It passed offline using the cached pinned snapshot, producing three 256-element float32 unit vectors and a higher cosine for the billing pair than for the hiring pair. |
| Project policy in three documents | Verified | The documentation check matched the complete proposal quotation to the AGENTS.md bullet verbatim. README.md documents the exact revision, first-use download, offline hash tests and opt-in command. The sole config change updates the OpenSpec context line with the pin, cache, offline hash and marker policy. |

## Commands and results

- With `UV_OFFLINE=1`, `HF_HUB_OFFLINE=1`, an empty temporary HF cache and macOS `sandbox-exec -p '(version 1) (allow default) (deny network*)'`, ran `uv lock --check`, `uv sync --locked`, `uv run ruff check .` and `uv run pytest -q`. Locked sync succeeded, Ruff passed, and pytest reported **451 passed, 1 deselected**. This replays the repository CI checks locally.
- Under the same network denial with the existing snapshot, `uv run --no-sync pytest -q -m model` reported **1 passed, 451 deselected**.
- Ran the marker-collection and documentation comparison scripts from `21-VALIDATION.md` under network denial. Both exited 0.
- GSD artifact checks passed 5/5 for each plan. The generic key-link scanner reported no literal target paths. Direct checks resolved all five links: the hash backend imports and calls the shared tokenizer, the autouse fixture reads the registered marker, the real test calls the production factory and encoder, the documented pytest command selects that test, and the config context matches the proposal policy. No unresolved debt markers or declared shell probes were found.

## Notes

Phase 24 owns subprocess verification for `mnv ingest`, including flag precedence, usage errors and failure before store creation. Phase 25 owns selection from the stored embedder during queries. Both are recorded in the phase validation handoff. No human verification is pending for ticket 44.

## v4.0 closeout revalidation

Harness independently validated commit `5fc79415418606d950d90fa7a796a19bec452339` (passed with remarks). The tested commit is an ancestor of the merged implementation at `9d8d5accef98ed7666f62739e09b8508f6bcc8f1`. [PR #50](https://github.com/SashaMarchuk/harness-eval-rag-new/pull/50)

On that merged revision, locked dependency sync and Ruff passed. The offline default test run passed 545 tests. Both cached-model tests passed in the explicit model run. Installed CLI checks covered first ingest, unchanged re-ingest, BM25 index preservation, and semantic search against stores built with both embedders.
