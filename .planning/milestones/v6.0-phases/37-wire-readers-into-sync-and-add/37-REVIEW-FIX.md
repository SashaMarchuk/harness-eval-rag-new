---
phase: 37-wire-readers-into-sync-and-add
fixed_at: 2026-12-14T01:18:04Z
review_path: .planning/phases/37-wire-readers-into-sync-and-add/37-REVIEW.md
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

# Phase 37: Code Review Fix Report

**Fixed at:** 2026-12-14T01:18:04Z
**Source review:** .planning/phases/37-wire-readers-into-sync-and-add/37-REVIEW.md
**Iteration:** 1

**Summary:**
- Findings in scope: 1 (fix scope `critical_warning`)
- Fixed: 1
- Skipped: 0
- Info findings IN-01, IN-02 and IN-03: declined in this phase, with reasons under "Declined Info Findings".

## Fixed Issues

### CR-01: A damaged DOCX file crashes `mnv sync` and `mnv add` with a traceback instead of an error line

**Files modified:** `src/mnv/docx_text.py`, `tests/conftest.py`, `tests/test_docx_text.py`, `tests/test_ingest_docx.py`, `tests/test_cli_sync.py`, `tests/test_cli_add.py`, `tests/test_gdrive.py`
**Commit:** 9cb5c88
**Applied fix:**
- The fix is in the reader, as the review asks. `EOFError` is now in the exception tuple of `docx_lines`, with a comment. A damaged package now raises `ValueError("cannot read the file as DOCX")`.
- `sources.py` and `upload.py` are unchanged. Their `except ValueError` now covers this case without a wider catch.
- The new `eof_docx` fixture in `tests/conftest.py` builds the damaged bytes. It applies the review's two byte edits to `tests/fixtures/formats/document.docx`. No new binary fixture was added, because `tests/test_ingest_formats.py` iterates the `formats` folder.
- Regression tests: all five failed with `EOFError` before the fix and pass after it.
  - `tests/test_docx_text.py::test_a_zip_entry_that_ends_past_the_bytes_raises_the_same_clear_error`: calls `docx_lines` directly. It asserts the `ValueError` and that `__cause__` is exactly `EOFError`, so the bytes still reach the path under test.
  - `tests/test_ingest_docx.py::test_docx_with_a_damaged_zip_header_is_refused`: calls `parse_transcript_bytes(..., filename="bad.docx")`.
  - `tests/test_cli_sync.py::test_sync_damaged_docx_is_an_error_line`: folder source. Expects the `error` line for `bad.docx`, then `new` and `parsed` for `good.txt`, and exit 1. It also checks that stderr is empty, that there is one row and that there is one cache copy.
  - `tests/test_cli_add.py::test_add_damaged_docx_is_refused`: expects `mnv: error: cannot read bad.docx: cannot read the file as DOCX` and no `.mnv` folder.
  - `tests/test_gdrive.py::test_drive_damaged_docx_file_is_an_error_line`: puts a Drive Word item with the damaged bytes beside a Doc and a VTT file. Expects the error line between them in label order, exit 1, and rows for the other two files only.

**Verification:** All runs were in the session's own checkout, the harness ticket worktree. Commands:
- `uv run pytest`: 1714 passed, 4 model tests deselected.
- `uv run ruff check .`: all checks passed.
- With the standard library only, the two byte edits raise `EOFError` from `zipfile` on Python 3.11.18 (the CI version), 3.12.16 and 3.15.2.

**Deviation from the default fixer flow:** The fix was edited and committed directly on the ticket branch. No review-fix worktree, temp branch or recovery sentinel was created. `workflow.use_worktrees` is not set in `.planning/config.json`. The orchestrator said to stay in the ticket worktree, which is already isolated. The branch ends in the same state as after a fast-forward.

---

_Fixed: 2026-12-14T01:18:04Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_

## Declined Info Findings

Each Info finding is declined here, with its reason. None of them is a defect in this phase.

- **IN-01 (a Drive source with `format: docx` or `format: whisper` fails every Google Doc):** declined. The reviewer confirms this matches SRC-005 and the README: `format` names the reader for every file of that source. Treating a Doc export differently would change the requirement, so it needs its own ticket. AGENTS.md says to do only what the ticket asks.
- **IN-02 (sync unpacks a DOCX with no size limit):** declined. A size limit is a new behaviour that no requirement of this ticket names (SRC-004, SRC-005, SRC-009). The reviewer marks it as judgment and suggests a follow-up ticket.
- **IN-03 (summary test constants copied in four test files):** declined. It is a test tidy-up with no effect on behaviour. Moving the constants would touch test files outside the ticket's scope.

## Re-review (iteration 2)

The fix commit 9cb5c88 was re-reviewed at quick depth: status clean, 0 findings. The 5 new tests fail with a bare `EOFError` without the fix and pass with it. The gates ran again after the fix: `uv run pytest` gave 1714 passed, 4 deselected (model tests), and `uv run ruff check .` passed.
