---
phase: 24
status: issues_found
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
