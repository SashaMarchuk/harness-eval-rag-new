---
phase: 35-readers
plan: "05"
status: complete
subsystem: index
tags: [ing-001, ing-002, src-005, src-008, src-009, bm25, read_transcript, unknown-display]

requires:
  - phase: 35-01
    provides: "null-safe display: display_speaker, format_time(None), API start_seconds null, untimed items without anchors"
  - phase: 35-02
    provides: "parse_transcript_bytes, EmptyTranscriptError, the SRC-008 title fallback to the meeting id"
  - phase: 35-04
    provides: "webvtt, srt and whisper readers inside parse_transcript_bytes"
provides:
  - "read_transcript(path, *, format=None, meeting_id=None, drive_created_time=None) as the path wrapper of parse_transcript_bytes"
  - "index_folder on the new readers with meeting_id=path.stem and the error 'cannot read <file>: no utterances'"
  - "ING-002 end-to-end scenario test (mnv index, then mnv search shows Unknown)"
affects: [35-06, 35-07, 35-08]

actuals:
  tokens: 7393   # chars/4 over the realized diff (29,571 chars)
  tasks: 2
  commits: 3
plan_head_before: 40334558c7adfec9f6d2e2fd579ab3abcfeaca82
plan_head_after: 048651ebe48a7df04840d77b52726be29ccb3a9b

tech-stack:
  added: []
  patterns:
    - "A zero-utterance file is caught as EmptyTranscriptError before the generic ValueError mapping and named in the error"
    - "A fixture that a new reader rule refuses moves to an input that still produces the old case (WebVTT voice tag), and the old assertions stay"

key-files:
  created: []
  modified:
    - src/mnv/ingest.py
    - src/mnv/index.py
    - tests/test_ingest_read_transcript.py
    - tests/test_index.py
    - tests/test_cli_search.py
    - tests/test_cli_index.py
    - tests/test_api_meeting.py
    - tests/test_web_meeting.py
    - tests/test_web.py

key-decisions:
  - "35-D07 implemented: a zero-utterance file stops mnv index with 'cannot read <file>: no utterances' and exit 1"
  - "35-D09 implemented: index_folder calls read_transcript(path, meeting_id=path.stem); parse_txt, read_txt, parse_vtt, read_vtt and read_txt_dir keep their old behaviour until 35-07"
  - "35-D14 kept: TRANSCRIPT_SUFFIXES stays {.txt, .vtt}; test_only_top_level_lowercase_suffixes passes unchanged"
  - "35-05: the index stores the meeting id as the title where it stored null before; FORMAT_VERSION stays 2"

patterns-established:
  - "Each rewritten caller test cites the requirement that forces the change in its docstring or a comment"

requirements-completed: [ING-001, ING-002, SRC-005, SRC-008, SRC-009]  # BM25 side only; REQUIREMENTS.md tick held because plans 35-06 to 35-08 also declare these IDs

duration: 7min
completed: 2026-12-13
---

# Phase 35 Plan 05: BM25 index on the new readers Summary

**`mnv index` now reads every `.txt` and `.vtt` through `parse_transcript_bytes`. A speakerless WebVTT cue is stored as JSON null and shown as `Unknown` by `mnv search`, the API and the pages. A title-only file is refused by name.**

## Performance

- **Duration:** about 7 min (measured from the plan start time)
- **Started:** 2026-12-13T16:56:58Z
- **Tasks:** 2
- **Files modified:** 9 (2 source, 7 test)

## Accomplishments

- `read_transcript(path, *, format=None, meeting_id=None, drive_created_time=None)` is now a thin path wrapper of `parse_transcript_bytes` (SRC-005). A speaker-lines file named `meeting.srt` is read, not refused.
- `index_folder` passes `meeting_id=path.stem`, so a file without a title stores its meeting id as the title (SRC-008).
- A blank-only or title-only file stops `mnv index` with `mnv: error: cannot read <file>: no utterances` and exit 1 (SRC-009, 35-D07).
- The ING-002 scenario runs end to end. The saved index holds `"speaker": null` and no `Unknown` string. `mnv search "just text"` prints `1. retro, Unknown, 00:00:05`. A paragraphs TXT hit prints `Unknown, --:--:--`.
- `/api/search`, `/api/meetings/notes`, `/` and `/meetings/notes` show real reader nulls as `Unknown`, `start_seconds: null` and `--:--:--`. Untimed lines get no anchor, and their result links have no `#t-` fragment.

## Task Commits

1. **Task 1 (tracer): a speakerless WebVTT cue goes from mnv index to mnv search as Unknown**
   - RED `aa2028e` (test): failing ING-002 end-to-end test and read_transcript wrapper tests
   - GREEN `dce41e3` (feat): read index transcripts by content through parse_transcript_bytes
2. **Task 2: pages and APIs show real reader output, and title-only files are refused** - `048651e` (test)

Tracer feedback gate (interactive, end-of-phase mode, automated verify): the Task 1 verify command was re-run after GREEN and passed (80 passed). Expansion to Task 2 went ahead.

## TDD Gate Compliance

- **RED (Task 1):** `uv run --offline --frozen pytest -q --junitxml=... tests/test_cli_search.py::test_cue_without_a_speaker_is_indexed_as_null_and_searched_as_unknown` exited 1. `gsd_run check tdd-red-evidence` returned `RED_EVIDENCE_OK` (format junit, 1 test, 1 fail). Semantic assessment: the target ran and failed on the planned assertion `'Unknown' not in saved`, because the old reader stored the string `Unknown` in the index. The other nine failing tests in the RED commit failed on their planned assertions too (titles `None` instead of the meeting id, `DID NOT RAISE IndexBuildError`, old suffix reader output, missing `meeting_id` keyword).
- **GREEN (Task 1):** `dce41e3`; the four Task 1 test files pass (80 passed). The commit also corrects one wrong RED expectation (`format="webvtt"` does not raise) and moves the control-character fixture; see Deviations 2 and 4.
- **Task 2 (test-only):** its RED is the five tests the full suite failed after GREEN (`test_meeting_without_utterances_returns_empty_list`, `test_transcript_text_is_escaped`, `test_transcript_markup_is_shown_as_text`, `test_title_only_meeting_shows_no_lines`, `test_single_utterance_and_title_only_meetings`). The new display tests passed at once: plan 35-01 built the display, and Task 1 built the data path. No source change was needed.
- **REFACTOR:** not needed.

## Rewritten tests and the requirement that forced each change

| Test | Old assertion | New assertion | Forced by |
|------|---------------|---------------|-----------|
| `test_index.py::test_meeting_rows_carry_title_and_utterances_in_reader_order` | `rows["c.vtt"]["title"] is None` | `== "c"` | SRC-008 |
| `test_index.py::test_every_transcript_represented` | `b.txt` (`# Title only`) indexed with 0 chunks | `IndexBuildError` matching `cannot read b.txt: no utterances`; the other assertions kept on the folder without `b.txt` | SRC-009 |
| `test_index.py::test_index_folder_saves_transcript_titles` | `["Meeting a", "", None, None]` | `["Meeting a", "b", "c", "d"]` | SRC-008 |
| `test_ingest_read_transcript.py::test_txt_suffix_uses_txt_reader`, `test_vtt_suffix_uses_vtt_reader` | equal to `read_txt` / `read_vtt` | equal to `parse_transcript_bytes(path.read_bytes(), filename=path.name)`; Anna, 5 and the `#` title; Priya, 4 and the meeting-id title | SRC-005, SRC-008, ING-001, ING-002 |
| `test_ingest_read_transcript.py::test_unknown_suffix_raises` | `.srt` raises | `.srt` speaker lines are read with `speaker-lines`; `format="nope"` raises | SRC-005 |
| `test_ingest_read_transcript.py::test_txt_and_vtt_give_the_same_shape` | both equal `Transcript(None, [...])` | same utterances, cue end times on the WebVTT side, title `meeting` | SRC-007, SRC-008 |
| `test_cli_index.py::test_reader_value_error_is_a_clear_error` | stub `reject_transcript(path)` | stub accepts and checks `meeting_id="broken"` | SRC-008 |
| `test_cli_search.py::test_search_output_has_no_control_characters` | TXT label `Ann\x1b[31m\x7f:` | the same speaker through a WebVTT voice tag; expected output byte-identical | SRC-006 |
| `test_api_meeting.py::test_meeting_without_utterances_returns_empty_list` | `# Only title` meeting indexed by `index_folder` | meeting built with `build_index`; `index_folder` refuses `e.txt` | SRC-009 |
| `test_web_meeting.py::test_title_only_meeting_shows_no_lines`, `test_single_utterance_and_title_only_meetings` | same | same, through the shared `title_only_client` helper | SRC-009 |
| `test_web_meeting.py::test_transcript_markup_is_shown_as_text` | TXT label `<b>Eve</b>:` | markup speaker through a WebVTT voice tag (`v.vtt`); `x.txt` keeps the markup title and text; every escape assertion runs on both pages | SRC-006 |
| `test_web.py::test_transcript_text_is_escaped` | TXT label `<b>Ann</b> & Co:` | markup speaker through `<v &lt;b&gt;Ann&lt;/b&gt; &amp; Co>` in `v.vtt`; `x.txt` keeps the markup title; every escape assertion kept | SRC-006 |

New tests: `test_ingest_read_transcript.py::test_read_transcript_passes_meeting_id_and_format`, `test_cli_search.py::test_cue_without_a_speaker_is_indexed_as_null_and_searched_as_unknown` (ING-002 scenario), `test_cli_index.py::test_zero_utterance_file_is_refused_by_name` (blank lines and `# Title only`), `test_api_meeting.py::test_real_reader_nulls_show_unknown_and_dashes`, and `test_web_meeting.py::test_real_reader_nulls_show_unknown_and_dashes_on_the_pages`.

No test function was dropped. Every `def test_` name of the plan base (`4033455`) is still present once in all seven changed test files.

## Decisions Made

- The meeting-id title is stored in the index JSON (where `null` was stored before). The API title fallback gives the same visible result, and `FORMAT_VERSION` stays 2. The index is rebuilt by `mnv index`, so this is reversible.
- `test_web.py`: the 35-04 WebVTT reader takes no `#` title line, and a file name cannot hold `/`. So the HTML-looking title stays in a TXT file next to the WebVTT file. The search returns two results, compared after sorting by title.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] The `read_transcript` stub in `test_cli_index.py` moved into Task 1**
- **Found during:** Task 1
- **Issue:** `index_folder` now passes `meeting_id=`, and the stub took only `path`. Task 1's verify command runs `tests/test_cli_index.py`, so it failed with a `TypeError`.
- **Fix:** the stub accepts `**kwargs` and asserts `kwargs == {"meeting_id": "broken"}`.
- **Files modified:** `tests/test_cli_index.py`
- **Commit:** `aa2028e`

**2. [Rule 3 - Blocking] The control-character fixture moved in Task 1, not Task 2**
- **Found during:** Task 1 GREEN
- **Issue:** Task 1's verify command runs all of `tests/test_cli_search.py`, and the old TXT fixture failed under SRC-006.
- **Fix:** the fixture moved to a WebVTT voice tag, as Task 2 planned. The expected output is unchanged.
- **Files modified:** `tests/test_cli_search.py`
- **Commit:** `dce41e3`

**3. [Rule 1 - Test not listed] `test_web_meeting.py::test_transcript_markup_is_shown_as_text`**
- **Found during:** full suite after Task 1
- **Issue:** the same SRC-006 cause as `test_web.py`. The plan did not list it.
- **Fix:** rewritten in Task 2 like the `test_web.py` fixture, with every assertion kept.
- **Commit:** `048651e`

**4. [Rule 1 - Wrong test expectation] One RED assertion corrected in the GREEN commit**
- **Found during:** Task 1 GREEN
- **Issue:** in RED (`aa2028e`), `test_read_transcript_passes_meeting_id_and_format` expected `read_transcript(lines, format="webvtt")` on a speaker-lines file to raise `ValueError`. It does not raise: an explicit caption reader keeps non-cue text as one speakerless, untimed utterance (SRC-007, no lost text).
- **Fix:** the assertion now proves that an explicit format wins in a way the reader really behaves. With `format="paragraphs"`, the report reader is `paragraphs` and the utterance is `Utterance(None, None, "[00:00:04] Priya: Hi.")`. Auto-detection still gives `speaker-lines`.
- **Files modified:** `tests/test_ingest_read_transcript.py`
- **Commit:** `dce41e3`

---

**Total deviations:** 4 auto-fixed (2 blocking, 1 test not listed, 1 wrong test expectation). **Impact:** no scope change; only test files listed in the plan changed.

## Issues Encountered

- `ruff format --check` reports two lines that predate this plan (`src/mnv/ingest.py` caption code from 35-04, and the `test_cli_search.py` expected-output literal). `ruff format` is not a project gate, and `ruff check .` passes. Left as they are.

## Verification

- `uv run --offline --frozen pytest -q tests/test_cli_search.py tests/test_index.py tests/test_ingest_read_transcript.py tests/test_cli_index.py`: 80 passed.
- `uv run --offline --frozen pytest -q tests/test_api_meeting.py tests/test_web_meeting.py tests/test_web.py tests/test_cli_search.py tests/test_cli_index.py`: 144 passed.
- `uv run --offline --frozen pytest -q tests/test_index.py::test_only_top_level_lowercase_suffixes`: 1 passed, test unchanged (35-D14).
- `grep -c 'meeting_id=path.stem' src/mnv/index.py`: 1.
- Full gate: `uv run --offline --frozen pytest -q`: 1424 passed, 4 deselected. `uv run --offline --frozen ruff check .`: All checks passed.

## Known Stubs

None.

## Next Phase Readiness

- Plan 35-06 moves the DuckDB store onto the same readers.
- Plan 35-07 turns the old helpers into thin wrappers and adds DOCX.
- The PR needs a screenshot of the changed page (PRC-001), as plan 35-01 already noted.

## Self-Check: PASSED

- Commits found in HEAD: aa2028e, dce41e3, 048651e, 08c18be.
- `.planning/phases/35-readers/35-05-SUMMARY.md` exists; `tests/test_no_local_paths.py` passes.
