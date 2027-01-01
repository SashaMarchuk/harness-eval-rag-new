---
phase: 101-remove-a-meeting
plan: "08"
status: complete
completed: 2027-01-02
---

# Scope of a project and records for every folder

Commit 3beb8682 follows the sixth and seventh lead decisions.

- `known_stores` in src/mnv/sources.py holds the configured stores, the stores on disk in the index folder and the default store of STO-003. The store in the user's data folder counts only when it is that default. Otherwise the output names a copy of the same file there, with the command that removes it.
- Every removal record in a store blocks, from any working folder. The `managed` column is gone. The manifest of one folder does not keep out a file that another folder restored in a shared store.
- A named file opens the other stores before the write. One that cannot be read gives a warning and exit code 0. A busy store that holds a record still gives exit code 1, as before.
- An unknown ID still gives exit code 1. The error line names the interrupted writes in scope, and `--yes` clears them.
- The error for a store with a DuckDB log names `mnv ingest`, not `mnv build`. Before this commit, a build with changed files copied such a store without its log, and DuckDB then refused to open the store. `staged_store` now takes the log over first. A build without changes leaves the log, so it does not help the removal.

## After the third review

DuckDB opens a store beside a log that ends inside its first record, and keeps that log. A build then put a new file next to the old log, and nothing could open the store. `take_over_log` in src/mnv/store.py now stops a build, an add that clears a record, and an ingest before they write. The removal error has the same text. test_torn_log_changes_nothing compares the store and the log byte for byte.
