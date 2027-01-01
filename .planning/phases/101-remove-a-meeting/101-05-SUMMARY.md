---
phase: 101-remove-a-meeting
plan: "05"
status: complete
completed: 2027-01-02
---

# One identity for a local file

This corrective round has no separate plan. It follows the fourth lead decision on ticket 275.

- `source_path` in src/mnv/path_checks.py, and `path_key` and `file_key` in src/mnv/removal_ids.py on top of it, give the identity of every file. Direct ingest, folder ingest, folder sources, build, removal and `mnv add` use them. Only a file without a local path keeps the key of source name and file ID.
- The path is the resolved folder plus the file name, as in ticket 231. For a UTF-8 name, `path_key(path).hex()` is the SHA-256 of that path, the value ticket 231 computes, so a merge can keep one function. `source_path` has the name, module and signature of ticket 231.
- `mnv add` clears the manifest record in the transaction that stores the row. It then clears the records in every known store. If such a store is busy, it exits 1 and a repeated call finishes.
- A removal without `--store` now writes a manifest record also for a file that was never synced, so it stays out of every known store.
- The store no longer needs the `synced` column. No release had it.
- `mnv build` counts removed files instead of their IDs.

The link case in tests/test_cli_add.py now expects the path of the link. The verification report lists the checks and the known limits.
