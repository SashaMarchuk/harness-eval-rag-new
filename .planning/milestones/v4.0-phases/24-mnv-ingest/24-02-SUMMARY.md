---
phase: 24-mnv-ingest
plan: "02"
subsystem: cli-and-storage
tags: [python, duckdb, ingest, embeddings, transactions]
requires:
  - phase: 24-01
    provides: DuckDB schema, batch transaction and private publication
  - phase: 21-embeddings
    provides: Backend selection and the pinned model loader
provides:
  - Digest-based skips and transactional replacement of one meeting
  - Pre-load backend validation and offline command coverage
affects: [25-search-by-meaning]
tech-stack:
  added: []
  patterns: [static backend metadata, lazy backend construction, meeting-scoped replacement]
key-files:
  created: []
  modified: [src/mnv/embeddings.py, src/mnv/store.py, tests/test_cli_ingest.py, tests/test_store.py]
key-decisions:
  - Read canonical backend metadata from the selected class before constructing a backend.
  - Keep the existing vector-dimension guard and batch transaction around every replacement.
requirements-completed: [STO-001, STO-002]
coverage:
  - id: D1
    description: Repeat sample import and row-write checks
    requirement: STO-002
    verification:
      - kind: integration
        ref: tests/test_cli_ingest.py#test_ingest_sample_twice_preserves_all_rows
        status: pass
      - kind: integration
        ref: tests/test_store.py#test_unchanged_ingest_does_not_parse_construct_or_write
        status: pass
    human_judgment: false
  - id: D2
    description: Revised product review and original rows after a failed batch
    requirement: STO-001
    verification:
      - kind: integration
        ref: tests/test_store.py#test_reingest_replaces_only_the_edited_meeting
        status: pass
      - kind: integration
        ref: tests/test_store.py#test_later_invalid_input_rolls_back_edited_meeting
        status: pass
    human_judgment: false
  - id: D3
    description: Backend and dimension incompatibility checks
    requirement: STO-002
    verification:
      - kind: integration
        ref: tests/test_store.py#test_backend_conflict_is_reported_before_model_construction
        status: pass
      - kind: integration
        ref: tests/test_cli_ingest.py#test_ingest_with_conflicting_backend_names_both_identities
        status: pass
      - kind: integration
        ref: tests/test_cli_ingest.py#test_existing_store_rejects_incompatible_vector_dimension
        status: pass
    human_judgment: false
  - id: D4
    description: Installed command selection and cold-cache output
    verification:
      - kind: integration
        ref: tests/test_cli_ingest.py#test_installed_ingest_selects_embedder_offline
        status: pass
      - kind: integration
        ref: tests/test_cli_ingest.py#test_ingest_defaults_to_pinned_snapshot_at_loader
        status: pass
    human_judgment: false
actuals:
  tokens: 4683
  tasks: 3
  commits: 5
commits: 5
plan_head_before: 96a19a61fca29033bae3efaf8e7bddfd58afc998
plan_head_after: 607b3e5d6e5d313112668615fdda5e7932d2e524
duration: 4 min 30 sec
completed: 2026-12-09
status: complete
---

# Phase 24 Plan 02: Re-ingestion and offline CLI behavior Summary

The sample imported twice with identical stored rows. The edited product review matched an independent fresh build, and a later invalid transcript restored all four tables.

## Performance

- Duration was 4 minutes and 30 seconds, from 2026-12-08T22:37:08Z to 2026-12-08T22:41:38Z.
- Three tasks changed four files.

## Accomplishments

- All three repeat-import statuses appeared in filename order. Test doubles observed no parsing, backend construction, layer building or row writes on a digest match.
- The updated product review had eight utterances and two segments. Its complete records, digest, child IDs and vectors matched the fresh import, and both other meetings kept their original rows. The batch with an invalid final transcript printed no success output and rolled back the earlier replacement.
- The backend mismatch emitted both canonical names and rebuild guidance before loading the model. The dimension guard remained covered by its prior regression test.
- Both hash selection cases persisted `hash-256-v1`. Explicit and default model2vec selection each returned exit 1 and one model-specific error from an empty cache, with no database published. The invalid option emitted argparse usage. The intercepted default loader received the pinned repository and revision.

## Task commits

| Task | RED | Completed task |
| --- | --- | --- |
| 24-02-01 | `471c65a` | `fb1b051` |
| 24-02-02 | `2b037f9` | `7ae3864` |
| 24-02-03 | Existing behavior passed on the first run | `607b3e5` |

The first two JUnit reports were classified `RED_EVIDENCE_OK`. The first repeat import failed the expected-success assertion when it attempted to insert the original primary keys. The second test reached its diagnostic assertion, where a write failure from the changed meeting had hidden the expected later-input diagnostic. The two implementation commits made their targets pass.

## Verification

| Command | Result |
| --- | --- |
| `uv run pytest -q tests/test_store.py tests/test_cli_ingest.py tests/test_embeddings.py` | 36 passed on the tracer task and its rerun |
| `uv run pytest -q tests/test_store.py tests/test_cli_ingest.py` | 27 passed after adding replacement |
| `uv run pytest -q tests/test_cli_ingest.py tests/test_store.py tests/test_embeddings.py` | 44 passed in the final offline run |
| `uv run pytest` | 524 passed, with 2 model tests deselected by the configured default |
| `uv run ruff check .` | Passed |

The final focused suite, full default suite and Ruff ran with network access denied and a fresh Hugging Face cache. The cache contained no files after the run.

## Deviations from plan

- Task 24-02-03 added integration tests only. The installed CLI already forwarded the option, returned argparse usage for an invalid choice and rendered the store's model load error. All six tests passed on their first run.

## Issues encountered

- The SDK updated Phase 24's plan count and both requirement checkboxes. Its state advancement and planning inspection rejected the existing Phase 23 verification status `pending_independent_revalidation`. The Phase 24 state fields were updated directly, and duplicate roadmap checkbox entries from the SDK were consolidated into the existing linked entries.

## Next phase

Both Phase 24 plans have execution evidence for independent phase verification.

## Self-Check: PASSED

All four code and test files exist. All five task commits are ancestors of the implementation tip, and the persisted plan ledger measures five commits.
