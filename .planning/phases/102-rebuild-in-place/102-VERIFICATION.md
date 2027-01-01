---
phase: 102-rebuild-in-place
verified: 2027-01-02
status: passed
score: 4/4 must-haves verified
---

# Phase 102 verification

| Scenario | Evidence |
| --- | --- |
| STO-005 A new embedder | test_new_embedder: two sources, notes, items, a duplicate, translations and a removal record, source files deleted. CLI run from `hash` to the cached `model2vec`. |
| STO-005 Another language mode | test_another_mode. CLI run with a local command as translator: one call, both texts in `mnv show`, originals after the way back. |
| STO-005 Interrupted rebuild | test_interrupted_at_each_write stops at every statement of the new store, the commit and the swap. The old file keeps its bytes. test_killed_rebuild ends a real process at the swap. |
| STO-002 mismatch errors | test_writer_errors_name_rebuild, test_mode_errors_name_rebuild, test_store_embedders.py, test_store.py, test_cli_find.py. CLI runs for ingest, build and find. |
| STO-002 other scenarios | Existing tests, unchanged. After a rebuild, `mnv ingest` and `mnv build` print `unchanged` in the CLI run. |

test_generated_stores runs 40 generated stores. With the same settings a rebuild gives the same rows as ingest, enrich and remove wrote. With other settings the kept columns are equal, and a second rebuild changes nothing. Three deliberate faults each failed it: new boundaries for meetings with notes, a new summary, and window numbers ignored.

## Final gate

The four CI shards passed at a7fb4e2a with 1,787, 246, 492 and 2,564 tests, 5,089 in total. This code contains main at 8e16af64. The eight tests that need the real model are excluded by the project settings. Ruff and the strict OpenSpec validation passed.

The check before the first embedding took 0.21 s of a 5.3 s rebuild, measured once with 100 generated meetings and the hash embedder.

## Merge with the default store

Checked with test_folder_ingest_after_a_rebuild, test_default_store, test_default_embedder_follows_the_mode and the two tests after it, and with a CLI run under a temporary `MNV_HOME`.

## Checks after the review fixes

A targeted run of the rebuild, store, command, page, MCP, evaluation, translation and enrichment tests gave 2,414 passed and 1 failed. test_retrieval_store_error_text expects the name of the store file in the error, so the error names it again. After that fix the rebuild, MCP, find, HTTP and path tests passed, 435 in total. Ruff and the strict OpenSpec validation passed.

## Checks after the second merge

The branch contains the removal branch at 42a314f4 and main at 38ae130e. The rebuild, build, remove, store, import and find tests passed, 1,653 in total. test_store_with_unsaved_changes now follows the advice for a store with a DuckDB log: the import saves the change and the rebuild keeps it.

## Checks before the merge

The four CI shards passed 1,723, 246, 466 and 2,408 tests, 4,843 in total. Shards 1 and 3 ran at d6c57e96, shards 2 and 4 at 6cf6fb38, which changes only two test files. In the first run two cases of test_http_answer.py failed because they expected the old advice. Ruff passed. Strict OpenSpec validation passed all 26 items.

## Known limits

- The rebuild has not run on Windows yet. test_swap_without_open_files checks on Unix that no store file is open at the swap.
- A switch to multilingual drops the English text from the store. Only the translation cache keeps it.
- A much larger `layers.window_max_tokens` can leave fewer windows than segments with notes. The rebuild then stops with advice.
- A rebuild holds the text of all meetings in memory.
- The check before the first embedding runs after the translation, because the windows depend on the translated text. A refused store can cost translation requests. Their results are cached.
