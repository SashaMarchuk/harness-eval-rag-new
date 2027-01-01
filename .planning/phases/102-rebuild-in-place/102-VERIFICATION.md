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

## Checks

The four CI shards passed 1,723, 246, 466 and 2,408 tests, 4,843 in total. Shards 1 and 3 ran at d6c57e96, shards 2 and 4 at 6cf6fb38, which changes only two test files. In the first run two cases of test_http_answer.py failed because they expected the old advice. Ruff passed. Strict OpenSpec validation passed all 26 items.

## Known limits

- This branch does not contain ticket 231 yet. Its `ingest_source:` keys in `store_info` must join the kept keys at the merge, or a rebuild refuses such a store. The default store of STO-003 is then untested here as well.
- With no embedder configured, a switch of the mode keeps the recorded embedder (RNK-003).
- A switch to multilingual drops the English text from the store. Only the translation cache keeps it.
- A much larger `layers.window_max_tokens` can leave fewer windows than segments with notes. The rebuild then stops with advice.
