---
phase: 24-mnv-ingest
verified: 2026-12-09T11:52:25Z
status: passed
score: 10/10 checks verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/milestones/v4.0-phases/24-mnv-ingest/24-01-PLAN.md", ".planning/milestones/v4.0-phases/24-mnv-ingest/24-01-SUMMARY.md", ".planning/milestones/v4.0-phases/24-mnv-ingest/24-02-PLAN.md", ".planning/milestones/v4.0-phases/24-mnv-ingest/24-02-SUMMARY.md", "src/mnv/cli.py", "src/mnv/embeddings.py", "src/mnv/store.py", "tests/test_cli_ingest.py", "tests/test_store.py"]
covered_digest: "v4:sha256:79fdebbd1d73db0d59f1cfe7c1007b1833d50252cecf94916fa751a579aedb83"
---

# Phase 24 verification

Initial verification of ticket 47 against the [store scenarios](../../../../openspec/changes/archive/2026-12-09-add-layered-embeddings/specs/store/spec.md) and the [embedding scenarios](../../../../openspec/changes/archive/2026-12-09-add-layered-embeddings/specs/embeddings/spec.md) owned by ingest.

| Check | Result | Observed evidence |
| --- | --- | --- |
| STO-001 · Store tables | Verified | `test_reopened_store_has_exact_schema_and_layer_records` inspects all four tables and columns, the three metadata entries and each fixed-width FLOAT[256] column. It compares the stored digest, links, content and vectors to the original bytes and layer-builder records. |
| STO-001 · Sample folder | Verified | The installed command in `test_ingest_folder_in_order_leaves_bm25_and_other_files_alone` exited 0. It printed 13/3, 9/2 and 6/1 utterance/segment counts in filename order, then the default store path. Read-only SQL found three meetings, 28 utterances and zero unresolved links. Nested and unsupported files were ignored. |
| STO-001 · One transcript | Verified | `test_console_script_ingests_product_review` reopened the default store and found the product-review ID and nine utterances. `test_ingest_vtt_in_custom_store` verified a single VTT, six utterances, its raw-byte digest and the custom destination. |
| STO-001 · BM25 preservation | Verified | The folder test first ran the installed index command, then compared its JSON bytes before and after ingest. The unrelated sentinel file also kept its bytes. The CLI diff from the plan commit leaves the index handler and dispatch path intact. |
| STO-001 · Bad input and atomicity | Verified | `test_bad_input_leaves_no_partial_import` checked missing paths, empty folders, unsupported files and empty transcripts against fresh and populated destinations. Each returned 1, one stderr line and empty stdout. Reopened snapshots and destination listings verified rollback and cleanup. `test_later_invalid_input_rolls_back_edited_meeting` also recovered the previous rows and vectors after a later file failed. |
| STO-002 · Second import | Verified | `test_ingest_sample_twice_preserves_all_rows` compared every field in four tables and all three unchanged lines. `test_unchanged_ingest_does_not_parse_construct_or_write` observed zero row writes and guarded parsing, backend construction and layer building on a digest hit. |
| STO-002 · Changed transcript | Verified | `test_reingest_replaces_only_the_edited_meeting` removed a product-review utterance. The updated store matched a fresh edited-file import on every product-review field, with eight utterances. Both peer meetings and their descendants matched their original snapshots. |
| STO-002 · Different embedder | Verified | The conflicting-backend CLI test observed exit 1, both full identities, delete-to-rebuild guidance and an identical store. `test_backend_conflict_is_reported_before_model_construction` guarded the model constructor and confirmed the early exit. |
| EMB-001 · CLI selection | Verified | `test_installed_ingest_selects_embedder_offline` verified environment-only hash selection and explicit overrides in both directions. Successful stores identify hash-256-v1. Omitting both selectors reached the model loader. An explicit bert selection returned usage on stderr and exit 2. |
| EMB-002 · Empty model cache | Verified | An independent invocation of the installed command on the full sample folder with explicit model2vec, HF_HUB_OFFLINE=1 and isolated empty cache paths returned 1. Its only stderr line was `mnv: error: Could not load minishlab/potion-base-8M`. Stdout was empty and no store was published. |

## Implementation and checks

The GSD artifact check passed all four declarations in each plan. Its path matcher did not recognize the Python imports for the five declared links. Source inspection confirmed each call and the command tests exercised the links. The CLI passes the path, destination and backend to `store.ingest`. The writer checks backend metadata and the raw-file digest before constructing the embedder. The TXT/VTT parser and layer builder consume the same source snapshot as the stored digest. Parameterized inserts persist the builder's records and vectors within one transaction. The CLI emits the writer's counts after the transaction and initial publication succeed.

- `uv run pytest` passed with 527 passed and 2 deselected in 17.44 seconds.
- `uv run ruff check .` passed.
- Separate named pytest runs passed for edited-meeting replacement, rollback of an edited meeting and the unchanged-file write guard.
- The changed implementation and tests contained no outstanding debt markers. The phase declares no shell probes or deferred human checks.

## v4.0 closeout revalidation

Harness independently validated commit `59442fed41055ac2d325a6ed747021c972999a7d` (passed with remarks). The tested commit is an ancestor of the merged implementation at `9d8d5accef98ed7666f62739e09b8508f6bcc8f1`. [PR #53](https://github.com/SashaMarchuk/harness-eval-rag-new/pull/53)

On that merged revision, locked dependency sync and Ruff passed. The offline default test run passed 545 tests. Both cached-model tests passed in the explicit model run. Installed CLI checks covered first ingest, unchanged re-ingest, BM25 index preservation, and semantic search against stores built with both embedders.
