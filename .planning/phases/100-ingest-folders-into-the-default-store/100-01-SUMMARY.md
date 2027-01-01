---
phase: 100-ingest-folders-into-the-default-store
plan: "01"
subsystem: ingestion
tags: [cli, duckdb, storage]
requires: [99-04]
provides: [batch import, default data directory]
affects: [cli, search]
requirements-completed: [STO-001, STO-003]
status: complete
completed: 2026-12-30
---

# Phase 100 Plan 01 Summary

The CLI uses the shared store selector. The import transaction records a path fingerprint in store_info so that a later direct import can identify the same file. New name collisions use a relative path digest. The README example returned the weekly sync from a second folder.

## Scenario checks

- STO-001 (1) `test_existing_store_rejects_incompatible_metadata`
- STO-001 (2) `test_reopened_store_has_exact_schema_and_layer_records`
- STO-001 (3) `test_ingest_sample_writes_format_2_store`
- STO-001 (4) `test_console_script_ingests_product_review`
- STO-001 (5) `test_ingest_folder_in_order_leaves_bm25_and_other_files_alone`
- STO-001 (6) `test_bad_input_leaves_no_partial_import`
- STO-001 (7) `test_old_store_refusal_leaves_bytes_unchanged`
- STO-001 (8) `test_nested_same_names` and `test_existing_stem_survives_nested_ingest`
- STO-003 (1) `test_cross_directory_store`
- STO-003 (2) `test_existing_project_store`

The first tracer run failed on the unknown home setting. The selector tests passed after the configuration fix. The initial suite exposed old fixture paths. The final suite passed after the fixture updates. A separate synthetic import returned 720 utterances each for TXT, VTT, SRT, JSON and DOCX.

## Verification

All checks used offline settings and temporary data folders. See [validation](100-VALIDATION.md) for the targeted runs.

- `nice -n 10 uv run --offline pytest` exit 0, 4323 passed, 6 deselected.
- `nice -n 10 uv run --offline ruff check .` exit 0.
- `nice -n 10 openspec validate --all --strict` exit 0, 26 passed.
- `nice -n 10 uv run --offline pytest tests/test_no_local_paths.py` exit 0, 2 passed.

These counts predate the follow-up below. See [verification](100-VERIFICATION.md) for the final run.

## Follow-up

The lead decisions added the missing-path rules, the full-path suffix, separate IDs for links and the lookup of stored paths before the same-name check. `source_path` in src/mnv/path_checks.py holds the path identity for reuse. The scale benchmark now names its store because the default location changed.

## Commits

- f355b1b default store selection
- a08ea6e CLI fixture updates
- adb0322 recursive batch ingestion
- a6c31dd quick start and precedence tests
- 9a6972b7 missing paths and stable path IDs
- 863c8652 stored paths before the same-name check
- f5a716d6 scale benchmark store
