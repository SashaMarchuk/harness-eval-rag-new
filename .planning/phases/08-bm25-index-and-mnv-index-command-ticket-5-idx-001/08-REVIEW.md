---
phase: 08-bm25-index-and-mnv-index-command-ticket-5-idx-001
depth: standard
files_reviewed: 6
files_reviewed_list:
  - pyproject.toml
  - src/mnv/cli.py
  - src/mnv/index.py
  - tests/test_cli_index.py
  - tests/test_console_script.py
  - tests/test_index.py
findings:
  critical: 0
  warning: 3
  info: 1
  total: 4
status: issues_found
---

# Phase 08 Code Review

### WR-01: Builds share a temporary file

**File:** `src/mnv/index.py`

The fixed temporary path allows overlapping saves to stage to the same file or remove another build's staging file during cleanup. Create a unique temporary file in the destination directory for each save. Replace the target after the staged file closes, and clean up only the temporary file created by the current save.

### WR-02: Expected input errors bypass the CLI handler

**File:** `src/mnv/index.py`

Filesystem errors during input discovery, reader value errors, and index encoding errors can escape as tracebacks. Convert them to `IndexBuildError` before saving. Keep reader and serializer diagnostics free of transcript text.

### WR-03: Indexing bypasses the shared transcript reader

**File:** `src/mnv/index.py`

Indexing duplicates the reader dispatch that landed with phase 07. Use `read_transcript` so the folder build uses the same reader selection as the rest of ingestion.

### IN-01: The working brief and phase plan differ on recursion

**File:** `src/mnv/index.py`

The working brief calls for recursive traversal. The phase discussion explicitly deferred recursion under D-02 and the approved plans and tests use top-level discovery. Retain the planned behavior under the unchanged IDX-001.
