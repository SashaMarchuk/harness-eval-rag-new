---
phase: 24
status: clean
depth: standard
findings:
  critical: 0
  warning: 2
  info: 0
---

# Phase 24 code review

Reviewed the phase changes to the CLI, embedder selection, DuckDB writer and both ingest test modules against the storage and embedding delta specs.

- W1. Folder imports can silently lose a transcript. With both `sync.txt` and `sync.vtt`, the writer uses the same meeting ID for both and deletes the first file's rows when it processes the second. The same directory also triggers replacement on every rerun. Detect duplicate stems within a single input batch before writing.
- W2. The existing-store path reads the format version alongside the dimension and embedder but ignores the version. An import can therefore commit into a store marked with an unsupported version. Check the version before accepting an existing store.

## Disposition

- W1 fixed. Source discovery now rejects a batch containing two files with the same meeting ID. CLI regression tests cover fresh and populated stores.
- W2 fixed. Ingest checks the format version before loading an embedder or changing rows. A CLI regression test snapshots all tables around the rejected import.

All three new cases failed before the fixes. On re-review both checks precede writes to meeting rows. The complete suite passed with 527 tests and 2 opt-in tests deselected. Ruff passed. No findings remain open.
