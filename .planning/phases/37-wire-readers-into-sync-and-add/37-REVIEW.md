---
phase: 37-wire-readers-into-sync-and-add
reviewed: 2026-12-14T09:10:00Z
depth: standard
files_reviewed: 8
files_reviewed_list:
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/sources.py
  - src/mnv/upload.py
  - tests/test_cli_add.py
  - tests/test_cli_sync.py
  - tests/test_gdrive.py
  - tests/test_sources_config.py
findings:
  critical: 1
  warning: 0
  info: 3
  total: 4
  necessity: 0
status: issues_found
---

# Phase 37: Code Review Report

**Reviewed:** 2026-12-14T09:10:00Z
**Depth:** standard
**Files Reviewed:** 8
**Status:** issues_found

## Summary

Scope: `git diff ho/20261213-141554-861d36..HEAD -- src tests`. The phase wires `parse_transcript_bytes` into `mnv sync` (folder and Drive) and `mnv add`. It adds the `parsed` summary line and makes a zero-utterance file an error. It also checks reader names in `--format` and in the source `format` key.

The wiring matches 37-CONTEXT D-01 to D-07 in the normal cases:
- The parse runs before `record_entry`, so a refused file gets no cache copy and no new row.
- An existing row is marked `error` and keeps its sha256, cache copy and meeting id.
- The `parsed` line follows the status line only after a successful record.
- The source `format` is validated in `validate_sources`, before any file is read.

`uv run ruff check .` passes. The full `uv run pytest` passes (1709 passed, 4 model tests deselected). The changed contracts have no other callers: `add_file` (now `list[str]`) is called only from `cli.py:310`, and `SyncResult.lines` is read only in `cli.py:302-303`.

One blocker: the new per-file error handling catches only `ValueError`. The DOCX reader can raise `EOFError` on a damaged package. A 40-second fuzz run of `parse_transcript_bytes` found this, and a real `mnv sync` and `mnv add` reproduced it. One damaged `.docx` file aborts the whole sync with a traceback, so per-file error isolation (SRC-003) is lost.

Test changes were checked against AGENTS.md ("never skip or weaken a test"). The four zero-utterance tests were rewritten as D-03 prescribes. `test_sync_suffix_edges` now asserts the SRC-009 error line, exit code 1, and no row or cache copy. The `no-such-reader` cases became exact config or usage errors with unchanged rows. No assertion was dropped without a stricter replacement.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: A damaged DOCX file crashes `mnv sync` and `mnv add` with a traceback instead of an error line

**File:** `src/mnv/sources.py:394-404`, `src/mnv/sources.py:470-483`, `src/mnv/upload.py:71-74` (root cause in `src/mnv/docx_text.py:32-53`, called through `src/mnv/ingest.py:841-844`)

**Issue:** `_sync_folder`, `_sync_drive` and `add_file` treat "the reader cannot read this file" as `except ValueError`. The `parse_summary` docstring (sources.py:71-72) says the same. But `docx_lines` does not turn every failure into `ValueError`. Its exception tuple has no `EOFError`. `zipfile` raises it when the zip headers point a member's data past the end of the bytes. That exception escapes `parse_summary`. `sync()` (sources.py:518-522) catches only `RECORD_ERRORS` (`OSError`, `sqlite3.Error`, `ManifestError`, `UnicodeError`), so the whole command dies:

- **`mnv sync`:** prints a Python traceback and exits 1. No status line is printed for any file. Files later in the listing and every later source are never synced. Rows already committed for earlier files are written to the manifest, but the user never sees their `new`/`changed` lines. This breaks SRC-003 ("per-file errors, the sync goes on") and D-01 ("an error for that file … Other files and sources go on").
- **`mnv add`:** prints a traceback instead of `mnv: error: cannot read <file>: …`.

Before this phase, sync only hashed and cached bytes. So this crash is new with phase 37, even though the missing exception type is in the phase-35 module. A Word file with damaged zip headers in a watched folder or a shared Drive folder is enough to trigger it, and every later run fails the same way. A file that is simply cut short does not trigger it: every truncation length of `document.docx` gives `BadZipFile`, which is already caught.

Fuzz coverage, run on `tests/fixtures/formats/document.docx` without stopping at the first hit:
- every truncation length: no crash;
- about 40 seconds of edits to the unzipped XML members, then re-zipped: no crash;
- about 70 seconds of random byte flips in the zip: `EOFError` is the only exception type that is not a `ValueError`.

So adding `EOFError` closes every crash the fuzz found.

Deterministic recipe for the damaged file (two byte edits, verified to raise `EOFError` from `parse_transcript_bytes(raw, filename="bad.docx")`):

```python
raw = bytearray((FORMATS / "document.docx").read_bytes())
raw[508] = 0x1D   # high byte of the extra-field length in the local header of `_rels/.rels`
raw[1581] = 0x15  # high byte of the local-header offset of `word/document.xml` in the central directory
```

Reproduced through the real CLI, with a damaged file from the same fuzz run:

```
src/a-broken.docx   # damaged DOCX (EOFError inside zipfile)
src/b-good.txt      # "Anna: hello\n"
$ mnv sync
Traceback (most recent call last):
  ...
  File "src/mnv/sources.py", line 398, in _sync_folder
    summary = parse_summary(content, filename=part, format=source.format)
  ...
  File ".../zipfile/__init__.py", line 1136, in _read2
    raise EOFError
EOFError
exit=1            # b-good.txt never synced, no output lines
$ mnv add src/a-broken.docx
Traceback ... EOFError
```

**Fix:** Fix the root cause in the reader, and add regression tests where the phase uses the reader. Note for the fixer: `src/mnv/docx_text.py` is outside `files_reviewed_list`, but the fix belongs there. Widening the `except` in `sources.py`/`upload.py` instead would hide real bugs.

```python
# src/mnv/docx_text.py: the exception tuple in docx_lines
    except (
        zipfile.BadZipFile,
        EOFError,  # zipfile: a member's compressed stream ends early
        KeyError,
        ...
    ) as error:
        raise ValueError(_NOT_DOCX) from error
```

Build the damaged bytes with the recipe above, in the test or as a committed fixture, and test them in three places. Also add a unit test in `tests/` for `docx_lines` itself:
- `tests/test_cli_sync.py`: next to a good file. Expect `error\tteam\tbad.docx\tcannot read the file as DOCX`, then the good file's `new` and `parsed` lines, and exit code 1.
- `tests/test_cli_add.py`: expect `mnv: error: cannot read bad.docx: cannot read the file as DOCX`, and no `.mnv` folder.
- `tests/test_gdrive.py`: a Drive `.docx` item with the damaged bytes.

## Info

### IN-01: A gdrive source with `format: docx` or `format: whisper` fails every Google Doc

**File:** `src/mnv/sources.py:470-477`

**Issue:** The comment says a Doc export "is plain text, never a DOCX package: its title … must not choose the reader". So the code passes `filename=None` for Docs. But an explicit `format=source.format` still applies to the Doc export. If the format is `docx`, every Doc fails with `cannot read the file as DOCX`. If it is `whisper`, every Doc fails with `cannot read the file as Whisper JSON`. Both were checked directly with `parse_summary(b"\xef\xbb\xbfAnna: plan for Q3\r\n", filename=None, format=...)`. Users with a Drive folder of Word files are the ones most likely to set `format: docx`. Those folders often also hold Docs converted from Word, and every one of them then becomes an error line on every sync.

This matches the README ("`format` names the reader for every file of that source") and SRC-005, so it is not a defect. No test covers a Doc together with an explicit `format`, though.

**Fix:** Add a test that pins the chosen behaviour (a Doc with `format: docx` gives an error line). Or, if the intent is that a Doc export is never a DOCX package, ignore a `docx` format for `DOC_MIME` items. Record that choice in a new ticket and do not change it here.

### IN-02: Sync now unpacks untrusted DOCX packages with no size cap

**File:** `src/mnv/sources.py:470-477` (reader: `src/mnv/docx_text.py:33`)

**Issue:** Before this phase, sync only hashed and cached Drive and folder bytes. Now every accepted `.docx` is unpacked in memory by python-docx on every run, including `unchanged` files. A small DOCX that unpacks to gigabytes (a "zip bomb") in a shared Drive folder can exhaust memory and kill the sync. This rests on judgment: memory and performance are outside v1 review scope. It is listed because it is a new exposure to files that other people control.

**Fix:** In a follow-up ticket, check the total uncompressed size in the zip directory (`zipfile.ZipFile(...).infolist()`) before calling `docx.Document`, and reject packages above a limit with `ValueError(_NOT_DOCX)`.

### IN-03: The hand-written summary constants are copied in four test files

**File:** `tests/test_cli_sync.py:36-47`, `tests/test_cli_add.py:20-23`, `tests/test_gdrive.py:23-31`, `tests/test_sources_config.py:18-23`

**Issue:** `SPEAKER_ONE` is defined four times, along with the `document.docx` summary, the reader list and `FORMAT_ERROR`. A change to `format_parse_report` or to `READERS` order must be made in several places. Keeping the values hand-written is right, because they must not be computed by the reader. Only the copies are the issue.

**Fix:** Move the shared constants to one test helper module (for example `tests/parse_summaries.py`) and import them.

---

_Reviewed: 2026-12-14T09:10:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
