---
phase: 102-rebuild-in-place
plan: "01"
status: complete
requirements-completed: [STO-002, STO-005]
completed: 2027-01-02
---

# Rebuild a store in place

- src/mnv/rebuild.py has `mnv rebuild`: selection, schema check, write, copy and comparison. `_TABLES` holds the table of the plan. It uses `staged_store` and `store_locks` of phase 101 unchanged. `_check_layers` refuses a store that cannot be kept before the first embedding.
- `StoredLayers` in src/mnv/layers.py lets a meeting with notes keep its segments and its summary.
- `Translations.prepare` leaves an utterance that already has a translation.
- `StoreMismatch` in src/mnv/store.py adds the rebuild command to each error about another embedder, width, prefix or language mode. Configured collections get `--collection NAME`, other stores `--store DIR`. Service and tool errors show no local path.
- `mnv doctor` names the command too. README has a section about it.

Tests that held the old advice (delete or move the store) now expect `mnv rebuild`. No other expectation changed.

## After the merge of tickets 231 and 234

- The `ingest_source:` keys stay, so the next folder ingest prints `unchanged`.
- The default store follows STO-003, with `MNV_HOME`.
- With no embedder configured, a change of the mode replaces the default embedder of the old mode (STO-005 No embedder configured).
- The new code has no Unix-only call. Both stores are closed at the swap. On Windows the advice quotes the folder for the Windows command line.
