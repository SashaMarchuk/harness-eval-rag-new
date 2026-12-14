---
phase: 35-readers
plan: "03"
status: complete
subsystem: ingest
tags: [src-005, src-007, docx, python-docx, fixture, xxe]

requires:
  - phase: 35-02
    provides: "tests/fixtures/formats/ layout and the *.expected.json oracle style"
provides:
  - "python-docx==1.2.0 runtime dependency (with lxml 6.2.1), locked in uv.lock"
  - "mnv.docx_text.docx_lines(raw: bytes) -> list[str], the only module that imports python-docx"
  - "tests/fixtures/formats/document.docx: stored ZIP, fixed timestamps, rebuilt byte for byte by the test"
  - "tests/fixtures/formats/document.expected.json: hand-written DOCX reader oracle for plan 35-07"
affects: [35-07]

actuals:
  tokens: 13204   # chars/4 over the full realized diff (uv.lock is 42.7k of the 52.8k chars)
  tasks: 2
  commits: 5
plan_head_before: 90489be259ddf518952179b53b29c44bcc200405
plan_head_after: 114d3a4cecb3c52ef3096d0f98a92a88dcfb39a8

tech-stack:
  added: ["python-docx 1.2.0", "lxml 6.2.1 (transitive)"]
  patterns:
    - "A third-party format library sits behind one small bytes-in adapter module, so the reader core stays free of it"
    - "Binary fixtures are built from XML held in the test with stored ZIP entries and fixed metadata, and the test rebuilds them byte for byte"

key-files:
  created:
    - src/mnv/docx_text.py
    - tests/test_docx_text.py
    - tests/fixtures/formats/document.docx
    - tests/fixtures/formats/document.expected.json
  modified:
    - pyproject.toml
    - uv.lock
    - tests/test_console_script.py

key-decisions:
  - "35-D20: python-docx==1.2.0 added with no human checkpoint; tasks.md group 4 names the package, the pin is exact, uv.lock hashes are committed and the install came from the local uv cache (--offline)"
  - "35-D16: docx_lines reads only Document.paragraphs; table cells and tracked changes are not read (docstring states it; candidate new ticket)"
  - "35-D21: document.docx uses ZIP_STORED, 1980-01-01 timestamps, create_system 3, mode 0644 and the order [Content_Types].xml, _rels/.rels, word/document.xml"
  - "35-03: docx_lines maps exactly zipfile.BadZipFile, KeyError, ValueError, lxml XMLSyntaxError and PackageNotFoundError to ValueError('cannot read the file as DOCX'); other errors stay visible"

patterns-established:
  - "DOCX lines: each paragraph's text is split on \\n (a soft break), and an empty paragraph stays an empty line, so line numbers are physical"

requirements-completed: [SRC-005, SRC-007]  # DOCX adapter and fixture only; REQUIREMENTS.md tick held by the shared-ID gate (plans 35-04 to 35-07 also declare these IDs)

coverage:
  - id: D1
    description: "pyproject.toml pins python-docx==1.2.0 between psutil>=6 and pyyaml==6.0.4, and uv.lock holds it"
    requirement: "SRC-005"
    verification:
      - kind: unit
        ref: "tests/test_console_script.py#test_entry_point_declared"
        status: pass
      - kind: other
        ref: "uv lock --check --offline"
        status: pass
  - id: D2
    description: "DOCX bytes become ordered text lines; a soft break gives two lines, an empty paragraph an empty line, and Ukrainian text comes back unchanged"
    requirement: "SRC-007"
    verification:
      - kind: unit
        ref: "tests/test_docx_text.py#test_paragraphs_become_lines_with_soft_breaks_and_empty_paragraphs"
        status: pass
  - id: D3
    description: "Plain text, a ZIP without the DOCX parts, malformed document.xml and a non-Word package each raise ValueError('cannot read the file as DOCX')"
    requirement: "SRC-005"
    verification:
      - kind: unit
        ref: "tests/test_docx_text.py#test_bytes_that_are_not_a_docx_package_raise_one_clear_error"
        status: pass
  - id: D4
    description: "An external entity pointing at a marker file is never resolved"
    requirement: "SRC-005"
    verification:
      - kind: unit
        ref: "tests/test_docx_text.py#test_external_entities_are_not_resolved"
        status: pass
  - id: D5
    description: "document.docx is rebuilt byte for byte from DOCUMENT_XML, reads as 8 physical lines, and its oracle names real header and appended lines"
    requirement: "SRC-005"
    verification:
      - kind: unit
        ref: "tests/test_docx_text.py#test_fixture_is_rebuilt_byte_for_byte_from_the_xml_in_this_file"
        status: pass
      - kind: unit
        ref: "tests/test_docx_text.py#test_fixture_reads_as_eight_physical_lines"
        status: pass
      - kind: unit
        ref: "tests/test_docx_text.py#test_oracle_header_and_appended_lines_point_at_the_fixture_lines"
        status: pass

duration: 7min
completed: 2026-12-14
---

# Phase 35 Plan 03: python-docx pin and DOCX line reader Summary

**python-docx 1.2.0 is pinned and locked offline. `mnv.docx_text.docx_lines` turns DOCX bytes into physical text lines and never resolves external entities. A synthetic stored-ZIP fixture, which the test rebuilds byte for byte, ships with its hand-written oracle for plan 35-07.**

## Performance

- **Duration:** about 7 minutes
- **Tasks:** 2 of 2
- **Files:** 4 created, 3 modified

## Accomplishments

- `uv add --offline "python-docx==1.2.0"` placed the pin between `psutil>=6` and `pyyaml==6.0.4`. The `uv.lock` diff only adds lines: new `lxml 6.2.1` and `python-docx 1.2.0` entries, plus the project's dependency lines. `typing-extensions` was already locked. No existing version moved. The lxml entry carries manylinux and musllinux cp311 wheels with hashes for CI's `uv sync --locked`.
- `src/mnv/docx_text.py` reads paragraphs in order, splits soft breaks and keeps empty paragraphs. It turns the five listed failure types into one `ValueError`. Its docstring states the 35-D16 limitation.
- `tests/fixtures/formats/document.docx` (1621 bytes) was written once by calling the test helper `_build_docx(DOCUMENT_XML)` from standard input. No generator script is tracked. A Python 3.11 rebuild in the scratchpad gave identical bytes too, which matches CI's interpreter.

## Task Commits

1. **Task 1 (tracer): pin python-docx and read DOCX bytes.** RED `6352809`, GREEN `71afc99`, REFACTOR `1f0231a` (test imports moved to module top). Tracer gate: `<verify>` re-ran after GREEN and REFACTOR (lock check ok, 10 passed). The full suite then gave 1327 passed and 4 deselected, before Task 2 started.
2. **Task 2: synthetic DOCX fixture and oracle.** RED `7952c2f`, GREEN `114d3a4`.

## TDD Gate Compliance

Each task has a `test(35-03)` commit before its `feat(35-03)` commit. RED evidence was JUnit XML from `pytest --junitxml`. `check tdd-red-evidence` returned `RED_EVIDENCE_OK` for both.

- **Task 1:** the target was `test_entry_point_declared`. It failed on the list assertion: at index 8, `'pyyaml==6.0.4' != 'python-docx==1.2.0'`. The five DOCX tests failed inside their bodies with `ModuleNotFoundError`, because `mnv.docx_text` and `docx` did not exist yet. The RED tests imported both inside the test bodies, so no failure happened at collection. The REFACTOR commit moved the imports to the module top.
- **Task 2:** the target was `test_fixture_is_rebuilt_byte_for_byte_from_the_xml_in_this_file`. It failed on `AssertionError: missing fixture document.docx`. The other two new tests failed on their own missing-file assertions, and the 6 Task 1 tests passed.

## Verification (observed)

- `uv lock --check --offline`: exit 0 (`Resolved 61 packages`).
- `uv run --offline --frozen pytest -q tests/test_docx_text.py tests/test_console_script.py`: **10 passed** (after Task 1).
- `uv run --offline --frozen pytest -q tests/test_docx_text.py tests/test_no_local_paths.py`: **11 passed** (after Task 2).
- `uv run --offline --frozen pytest -q`: **1330 passed, 4 deselected** in 116.3s. The baseline before the plan was 1321 passed, so this plan adds 9 tests.
- `uv run --offline --frozen ruff check .`: **All checks passed!**
- XXE check is not vacuous. In a scratchpad probe, lxml with `resolve_entities=True` put the marker into the parsed text. `docx_lines` returned `['before ']` for the same package, with no marker and no error.

## Decisions Made

- **35-D20, no human checkpoint for python-docx.** The plan planned none, for these reasons. The human-written OpenSpec `tasks.md` group 4 names the package, so no registry search chose it. The pin is exact (`==1.2.0`), the `uv.lock` hashes are committed, and CI runs `uv sync --locked`. The install came from the local uv cache with `--offline`, so nothing was fetched from the network. The online fallback was not needed.
- **35-D16, candidate new ticket.** DOCX table cells and tracked-change paragraphs (`w:ins` / `w:del`) are not read, because `Document.paragraphs` leaves them out and SRC-005 says "paragraphs". A new ticket could read table cells and inserted text, if users need them.
- **Exception mapping.** The plan named five failure types. A test now covers four of them: `BadZipFile` (plain text), `KeyError` (ZIP without `[Content_Types].xml`), `XMLSyntaxError` (malformed `document.xml`) and `ValueError` (a package whose main part is a presentation, not a Word document). `PackageNotFoundError` is only raised for a path argument, so `BytesIO` input cannot reach it. It stays in the list as the plan asks.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Test coverage] One more bad-input case and an oracle consistency test**
- **Found during:** Task 1 GREEN and Task 2 RED
- **Issue:** The plan's three bad-input cases did not reach the `ValueError` branch of the mapping. The plan's two fixture tests did not check the oracle file at all.
- **Fix:** Added the `not-a-word-package` case. Added `test_oracle_header_and_appended_lines_point_at_the_fixture_lines`. It checks only that the oracle's reader is `docx`, that its header equals fixture lines 1 to 3, and that appended lines 5 and 7 are the two stray lines. The oracle itself stays hand-written. Plan 35-07 compares it with the reader output.
- **Files modified:** tests/test_docx_text.py
- **Commits:** 71afc99, 7952c2f

**2. [Sequencing] `_build_docx` was written in Task 1**
- **Found during:** Task 1
- **Issue:** Task 1's XXE and malformed-XML tests need a hand-built package. The plan describes the builder under Task 2.
- **Fix:** Task 1 added `_stored_zip` and `_build_docx` with the full 35-D21 metadata. Task 2 added `DOCUMENT_XML`, the fixture and its tests.
- **Commit:** 6352809

## Known Limitations

- **T-35-07 (accepted):** `docx_lines` has no size limit, so a zip bomb or a huge `document.xml` is not guarded against. Files are local in this phase. Phase 36 (ticket #77, synced sources) owns size limits for synced files.
- **35-D16:** table cells and tracked changes are not read (see Decisions).

## Known Stubs

None.

## Threat Flags

None. T-35-06 (XXE) is mitigated and tested, T-35-SC is mitigated as recorded in 35-D20, and T-35-07 is accepted as planned. `docx_text` reads bytes only: no path, no file write and no network.

## Not done by design

- No requirement was ticked in REQUIREMENTS.md. SRC-005 and SRC-007 are shared with plans 35-04 to 35-07, which have no SUMMARY yet. Plan 35-02 used the same shared-ID gate.

## Notes for later plans

- Plan 35-07 should import `mnv.docx_text` only in the DOCX branch, so `import mnv.ingest` does not load lxml.
- `docx_lines` returns lines without numbers. Line N is `lines[N - 1]`, and the oracle's `appended_lines` use those 1-based numbers.

## Self-Check: PASSED
