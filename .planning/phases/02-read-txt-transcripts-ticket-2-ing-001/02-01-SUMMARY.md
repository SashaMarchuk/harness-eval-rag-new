---
phase: 02-read-txt-transcripts-ticket-2-ing-001
plan: 01
subsystem: ingest
tags: [python, stdlib, regex, dataclasses, pytest, tdd]

requires:
  - phase: 01
    provides: package skeleton (src/mnv, pytest and ruff set up)
provides:
  - "mnv.ingest: Utterance and Transcript frozen dataclasses, UTTERANCE_RE, parse_txt, read_txt, read_txt_dir"
  - "16 ING-001 tests in tests/test_ingest_txt.py (unit, tmp_path and real data/ files)"
affects: [ING-002 WebVTT reader, ING-003 chunking, BM25 index]

plan_head_before: d02aca7ad549afe7e8c5dfc85a8fbeb27ef03aaf
plan_head_after: eca7c45c6a98608254ad4da40e0c23af6bf11802

actuals:
  tokens: 2028
  tasks: 3
  commits: 6

tech-stack:
  added: []
  patterns:
    - "Frozen dataclasses as the shared reader return type (title may be None)"
    - "Linear line regex: one negated class before a literal colon, fullmatch on the stripped line"

key-files:
  created:
    - src/mnv/ingest.py
    - tests/test_ingest_txt.py
  modified: []

key-decisions:
  - "read_txt_dir returns list[tuple[Path, Transcript]] sorted by path (A1)"
  - "Only line 1 can be the title; a later # line is a non-matching line and is skipped (A2)"
  - "A matched line with empty trimmed speaker or text is skipped (A3)"
  - "No range check on minutes and seconds: [00:99:99] gives 6039 (A4)"
  - "The .txt suffix match is case-sensitive; NOTES.TXT is ignored (A5)"
  - "Invalid UTF-8 raises UnicodeDecodeError to the caller; utf-8-sig drops a BOM (A6)"
  - "UTTERANCE_RE uses [^:]* before the first colon, not the lazy research pattern (threat T-02-01)"

patterns-established:
  - "TDD split per task: test(02-01) RED commit, then feat(02-01) GREEN commit"
  - "Tests locate data/ from Path(__file__), never from the working directory"

requirements-completed: [ING-001]

coverage:
  - id: D1
    description: "read_txt on data/2026-11-03-weekly-sync.txt returns title 'Weekly sync — 2026-11-03' and first utterance Anna at 5 seconds, 13 utterances"
    requirement: ING-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_weekly_sync_scenario"
        status: pass
    human_judgment: false
  - id: D2
    description: "Timestamp [hh:mm:ss] converts to integer start_seconds; speaker is split at the first colon (Marco, 62)"
    requirement: ING-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_marco_line_gives_62_seconds"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_timestamp_and_speaker"
        status: pass
    human_judgment: false
  - id: D3
    description: "Title line is exposed as Transcript.title, never as an utterance; later # lines are skipped"
    requirement: ING-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_title_not_utterance"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_later_hash_line_is_skipped"
        status: pass
    human_judgment: false
  - id: D4
    description: "Blank and non-matching lines are skipped without failing; utterances stay in file order; a 2,000-char line without a colon parses in under 1 second"
    requirement: ING-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_non_matching_lines_skipped"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_file_order"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_long_line_without_colon_is_skipped"
        status: pass
    human_judgment: false
  - id: D5
    description: "read_txt_dir reads only direct, regular, lower-case .txt files in sorted order; on data/ it returns both transcripts (13 and 9 utterances)"
    requirement: ING-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_dir_reads_only_txt"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_data_dir_returns_utterances"
        status: pass
    human_judgment: false
  - id: D6
    description: "Encoding rules: BOM dropped, invalid UTF-8 raises UnicodeDecodeError"
    requirement: ING-001
    verification:
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_bom_is_stripped"
        status: pass
      - kind: unit
        ref: "tests/test_ingest_txt.py#test_invalid_utf8_raises"
        status: pass
    human_judgment: false

duration: 3min
completed: 2026-12-05
status: complete
---

# Phase 2 Plan 1: Read .txt transcripts (ING-001) Summary

**Stdlib `.txt` transcript reader (`mnv.ingest`) returning frozen `Utterance`/`Transcript` dataclasses, with a linear-time line regex and 16 tests including the real `data/` files.**

## Performance

- **Duration:** about 3 min
- **Completed:** 2026-12-05T18:26:48Z
- **Tasks:** 3
- **Files modified:** 2 (both new)

## Accomplishments
- `read_txt` on `data/2026-11-03-weekly-sync.txt` gives title `Weekly sync — 2026-11-03` and first utterance `Anna` at 5 seconds (the ING-001 scenario).
- `read_txt_dir(data/)` returns both `.txt` transcripts (13 and 9 utterances) and ignores the `.vtt`.
- Edge-case defaults A1-A6 and Open Questions 1-2 from the research each have one named test.
- No dependency added; `pyproject.toml`, `uv.lock`, `src/mnv/__init__.py` and `openspec/` are unchanged (guard `git diff --exit-code` against the merge base exits 0).

## Task Commits

Each TDD task was committed as a RED commit then a GREEN commit:

1. **Task 1 (tracer): read data/*.txt end to end**
   - RED `6644017` (test) - tracer tests; fails with `ModuleNotFoundError: No module named 'mnv.ingest'`
   - GREEN `46300ba` (feat) - `src/mnv/ingest.py`
2. **Task 2: line rules**
   - RED `ba105e4` (test) - ten line-rule tests; `test_empty_speaker_or_text_skipped` fails (4 unexpected utterances with empty speaker or text)
   - GREEN `3cf85a7` (feat) - skip matched lines with empty trimmed speaker or text
3. **Task 3: directory and file rules**
   - RED `b496be1` (test) - three tests; `test_dir_reads_only_txt` fails with `IsADirectoryError` on the sub-directory `x.txt`
   - GREEN `eca7c45` (feat) - `is_file()` filter in `read_txt_dir`

**Plan metadata:** the docs commit that follows this summary (see git log).

## TDD Gate Compliance

- Task 1 RED: collection error (the module did not exist), which the plan prescribes ("fails because the module is missing"). Strictly this is a load failure, not an assertion failure. Semantic assessment: the target tests could not run until the module existed, so the RED proves only the missing module. The assertions were proven by GREEN on the real files.
- Task 2 RED: the target test `test_empty_speaker_or_text_skipped` ran and failed on its planned assertion (`Utterance(speaker='Anna', start_seconds=5, text='')` and three more where `[]` was expected). The other nine tests passed, as the plan predicted.
- Task 3 RED: the target test `test_dir_reads_only_txt` ran and failed with `IsADirectoryError` on the `x.txt` sub-directory, as the plan predicted. The other two tests passed.
- Every `test(02-01)` commit is followed by a `feat(02-01)` commit. No REFACTOR commit was needed.
- `gsd_run check tdd-red-evidence` was not run: the plan is `type: execute` and `workflow.tdd_mode` is not set in `.planning/config.json`.

## Files Created/Modified
- `src/mnv/ingest.py` - `Utterance`, `Transcript`, `UTTERANCE_RE`, `parse_txt`, `read_txt`, `read_txt_dir`
- `tests/test_ingest_txt.py` - 16 tests: 3 tracer, 10 line-rule, 3 directory and encoding

## Decisions Made
See `key-decisions` above. All follow the plan's settled assumptions; none was changed.

## Deviations from Plan

**1. [Process] RED and GREEN committed separately**
- **Found during:** Tasks 1-3
- **Issue:** The plan's `<done>` text says each task is "committed as one task commit" (Task 2: "tests and the parse_txt change are committed together"). The TDD reference (`tdd.md`) requires a `test(...)` commit before a `feat(...)` commit.
- **Fix:** Followed the TDD reference. Each task has one RED commit and one GREEN commit, six commits in all, so the observed RED stays visible in git history.
- **Impact:** None on code. Only the commit count differs from the plan wording.

---

**Total deviations:** 1 process deviation, no code deviations.
**Impact on plan:** None. Scope and files are exactly as planned.

## Issues Encountered
None.

## Verification Results
- `uv run pytest -q` - `17 passed in 0.02s`
- `uv run ruff check .` - `All checks passed!`
- `git diff --exit-code "$(git merge-base HEAD main)" -- openspec pyproject.toml uv.lock src/mnv/__init__.py` - exit 0
- Acceptance greps: `^def read_txt_dir` = 1, `encoding="utf-8-sig"` = 1, `[0-9]{2}` = 1, `is_file()` = 1

## Known Stubs
None.

## Threat Flags
None. No new network, auth or file-access surface beyond the plan's threat model (T-02-01 and T-02-03 mitigated by `test_long_line_without_colon_is_skipped` and `test_invalid_utf8_raises`).

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- ING-002 (WebVTT reader) can return the same `Utterance`/`Transcript` types with `title=None`.
- ING-003 (chunking) can take the meeting id from the `Path` returned by `read_txt_dir`.
- No blockers.

## Self-Check: PASSED
- FOUND: `src/mnv/ingest.py`, `tests/test_ingest_txt.py`
- FOUND commits: 6644017, 46300ba, ba105e4, 3cf85a7, b496be1, eca7c45

---
*Phase: 02-read-txt-transcripts-ticket-2-ing-001*
*Completed: 2026-12-05*
