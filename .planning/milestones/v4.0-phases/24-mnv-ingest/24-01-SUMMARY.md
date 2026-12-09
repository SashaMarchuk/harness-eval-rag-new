---
phase: 24-mnv-ingest
plan: "01"
subsystem: cli-and-storage
tags: [python, duckdb, ingest, transactions]
requires:
  - phase: 21-embeddings
    provides: Backend selection and local embedders
  - phase: 23-meeting-layer
    provides: The builder for all three linked layers
provides:
  - The installed ingest command and its DuckDB writer
  - Automated coverage for published stores and batch rollback
affects: [24-02, 25-search-by-meaning]
tech-stack:
  added: []
  patterns: [bound DuckDB inserts, private staging with hard-link publication]
key-files:
  created: [src/mnv/store.py, tests/test_cli_ingest.py, tests/test_store.py]
  modified: [src/mnv/cli.py]
key-decisions:
  - Store the optional ISO date as nullable VARCHAR to match the layer builder's data type.
  - Use an adjacent private directory and a hard link to publish a closed database without overwriting a competing creator.
requirements-completed: [STO-001]
coverage:
  - id: D1
    description: Installed command and reopened DuckDB schema and records
    requirement: STO-001
    verification:
      - kind: integration
        ref: tests/test_store.py#test_reopened_store_has_exact_schema_and_layer_records
        status: pass
      - kind: integration
        ref: tests/test_cli_ingest.py#test_ingest_folder_in_order_leaves_bm25_and_other_files_alone
        status: pass
    human_judgment: false
  - id: D2
    description: Rollback, cleanup and initial publication
    requirement: STO-001
    verification:
      - kind: integration
        ref: tests/test_cli_ingest.py#test_bad_input_leaves_no_partial_import
        status: pass
      - kind: integration
        ref: tests/test_store.py#test_initial_publication_preserves_competing_creator
        status: pass
    human_judgment: false
actuals:
  tokens: 6162
  tasks: 2
  commits: 4
commits: 4
plan_head_before: 4229c1c40ae99e7ec1b912d4f3c7b79d324c181c
plan_head_after: b0e8dcad4061b6ff8a301142e456d91c4b201983
duration: 5 min
completed: 2026-12-08
status: complete
---

# Phase 24 Plan 01: Initial DuckDB import summary

`mnv ingest` persisted all three layers and their vectors in DuckDB. A separate read-only connection confirmed the saved records and the rollback checks confirmed that a failed batch left the previous records intact.

## Performance

- Duration was 5 minutes and 12 seconds, from 2026-12-08T22:30:10Z to 2026-12-08T22:35:22Z.
- Two tasks changed four files.

## Accomplishments

- The installed command imported the product review and persisted its nine utterances and two segments. Tests checked the metadata, column definitions, ordered links, raw file digest, and stored vectors.
- The sample-folder import saved three meetings and 28 utterances. The emitted counts matched the database and the existing BM25 file kept the same bytes. A custom destination saved a WebVTT transcript with a nullable date.
- Failed batches rolled back partial inserts and left no staging files. A publication race test confirmed that the writer preserved a competing creator's destination.

## Task commits

| Task | RED | GREEN |
| --- | --- | --- |
| 24-01-01 | `8b1d1c1` | `503acfb` |
| 24-01-02 | `df552a7` | `b0e8dca` |

GSD classified both JUnit reports as `RED_EVIDENCE_OK`. The product-review test initially failed because the installed script exited with code 2 for the missing subcommand. The folder test and existing-store test then failed because the single-file writer rejected folders and existing destinations, respectively. Both targets passed after their implementation commits.

## Verification

| Command | Result |
| --- | --- |
| `uv run pytest -q tests/test_cli_ingest.py tests/test_store.py` | 2 passed on the product-review task and tracer rerun |
| `uv run pytest -q tests/test_cli_ingest.py tests/test_store.py tests/test_cli_index.py` | 37 passed after the folder task |
| `uv run pytest` | 512 passed, 2 model tests deselected by the project defaults |
| `uv run ruff check .` | Passed |

## Deviations from plan

- Rule 2. The existing-store append path checks the backend name and vector dimension before inserting. This keeps stored metadata consistent with newly added rows. The dimension rejection test verified the error and compared all stored rows before and after. Commit `b0e8dca` includes the check and its test.

## Issues encountered

- The SDK's `planning.inspect` and state updates rejected the existing Phase 23 verification status `pending_independent_revalidation`. The Phase 24 initialization query resolved the active planning root. Phase 24 state was updated directly from the committed tasks and on-disk plan counts.

## Next plan

Wave 2 is ready. STO-001 appears in both plans, so the requirement checklist is updated when the remaining summary is present.

## Self-Check: PASSED

All four implementation and test files exist. All four task commits are ancestors of the implementation tip, and the persisted plan ledger measures four commits.
