# Phase 37: Wire readers into sync and add - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-12-14
**Phase:** 37-wire-readers-into-sync-and-add
**Areas discussed:** Existing tests with zero-utterance inputs, Zero-utterance handling, Unknown reader, Summary coverage, Summary placement

Mode: `--auto` (unattended harness run). Each choice is the recommended option, sourced from the requirements and the code.

---

## Existing tests with zero-utterance inputs

| Option | Description | Selected |
|--------|-------------|----------|
| (a) Follow SRC-009 | `empty.txt` in `test_sync_suffix_edges` becomes an error; three other tests get real transcript bytes | ✓ |
| (b) Keep recording empty files | Only the summary reports the problem | |
| (c) Error only in `mnv add` | Sync still records empty files | |

**Choice:** (a). SRC-009 says "A file with zero utterances SHALL be an error, not an empty meeting" and names both `mnv sync` and `mnv add`. Orchestrator assumption 5 on ticket #93 says the same. Readings (b) and (c) contradict the requirement.
**Notes:** No test is skipped or deleted. The changed assertion is the behaviour SRC-009 requires.

## Zero-utterance handling

| Option | Description | Selected |
|--------|-------------|----------|
| Existing error pattern | Sync: error line, no new row, `_mark_error` on an existing row. Add: `SourceError` before the manifest opens | ✓ |
| Record with an error status | Cache and record the file, then flag it | |

**Choice:** The existing error pattern (`src/mnv/sources.py` `_mark_error`, `src/mnv/upload.py` docstring, assumption 5).

## Unknown reader

| Option | Description | Selected |
|--------|-------------|----------|
| Reject early with READERS listed | `--format` before writing; source `format` in source validation | ✓ |
| Per-file error at read time | Each file gives an error line | |

**Choice:** Reject early (assumption 6; `READERS` in `src/mnv/ingest.py`).

## Summary coverage

| Option | Description | Selected |
|--------|-------------|----------|
| Every accepted file read, unchanged included | Sync reads every accepted file's bytes | ✓ |
| Only new and changed files | | |

**Choice:** Every read file (SRC-009 "Each read file").

## Summary placement

| Option | Description | Selected |
|--------|-------------|----------|
| Own line `parsed\t<source>\t<label>\t<summary>` after the status line | Status lines stay unchanged | ✓ |
| Extra tab field on the status line | Changes every status line | |

**Choice:** Own line. This keeps the current status-line contract and the `error\t` failure check.

## Claude's Discretion

- How the parse is placed in the code (shared helper or inline), the extra parser arguments, and the error reason wording.

## Deferred Ideas

- Custom suffixes for `mnv add --source` (outside acceptance on ticket #93).
- Writing synced meetings into the store or the index.
