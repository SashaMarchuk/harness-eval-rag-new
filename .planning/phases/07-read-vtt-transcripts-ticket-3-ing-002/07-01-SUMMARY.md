---
phase: 07-read-vtt-transcripts-ticket-3-ing-002
plan: 01
subsystem: ingest
tags: [webvtt, python, stdlib, regex, pytest]

requires:
  - phase: 02-read-txt-transcripts-ticket-2-ing-001
    provides: Utterance and Transcript types, parse_txt/read_txt, test style
provides:
  - parse_vtt and read_vtt in src/mnv/ingest.py (ING-002)
  - tests/test_ingest_vtt.py with 25 test functions (32 collected tests)
affects: [IDX-001 index build (reads .vtt files from a folder), SRCH-001 citations]

actuals:
  tokens: 4250
  tasks: 3
  commits: 4

plan_head_before: e71342fbec412817e1ded8cd93f972cf4fd7e7a7
plan_head_after: 8ebb5375b4016c79a9047de391882f4a14500456
commits: 4

tech-stack:
  added: []
  patterns:
    - "Blank-line block loop plus three small linear regexes for WebVTT"
    - "Timing tests with crafted long lines and a non-vacuity check"

key-files:
  created: [tests/test_ingest_vtt.py]
  modified: [src/mnv/ingest.py]

key-decisions:
  - "Fractional cue starts are truncated to int; Utterance.start_seconds stays int"
  - "A cue without a voice tag gets Unknown and is kept (ING-002 overrides the ticket wording)"
  - "Tags are removed before entities are decoded; first voice tag is the speaker"
  - "No .vtt folder reader here; that belongs to IDX-001"

patterns-established:
  - "Voice regex has one optional class group and exactly one whitespace char, to stay linear"

requirements-completed: [ING-002]

duration: 5min
completed: 2026-12-06
status: complete
---

# Phase 7 Plan 01: Read .vtt transcripts Summary

**WebVTT reader (`parse_vtt`, `read_vtt`) in stdlib Python: speaker from the `<v Name>` tag or `Unknown`, truncated cue start, same `Transcript` shape as the `.txt` reader.**

## Performance

- **Duration:** about 5 min
- **Tasks:** 3 (Task 1 tracer, TDD: RED commit then GREEN commit)
- **Files:** 2 (1 modified, 1 created)

## Accomplishments

- `read_vtt` on `data/2026-11-17-incident-retro.vtt` gives 6 utterances; the first is `Priya` at 4 seconds (ING-002 scenario).
- `.txt` code and `tests/test_ingest_txt.py` are unchanged; the only removed line in `src/mnv/ingest.py` is the old docstring line.
- Crafted cue lines of 20,000-30,000 characters parse in well under 1 second.
- No new dependency, no network call, `openspec/` untouched.

## Task Commits

1. Task 1 RED: `99f911d` test(07-01): failing tests for read_vtt
2. Task 1 GREEN: `897271e` feat(07-01): parse_vtt and read_vtt
3. Task 2: `c674877` test(07-01): WebVTT structure rules, A1-A6, edge cases
4. Task 3: `8ebb537` test(07-01): crafted-input timing and encoding tests

## Ticket check to test mapping

| Ticket #3 check | Test |
|-----------------|------|
| 1 several speakers, expected speakers and text | `test_incident_retro_scenario`, `test_several_speakers_and_text` |
| 2 cue without voice tag (ING-002 text: `Unknown`) | `test_cue_without_voice_tag_is_unknown` |
| 3 .vtt and .txt give the same shape | `test_same_shape_as_txt` |
| 4 txt tests still pass | `tests/test_ingest_txt.py`: 17 passed, file unchanged |
| 5 `<v Name>text</v>` gives `Name` and `text` | `test_voice_tag_speaker_and_text` |
| ING-002 scenario | `test_incident_retro_scenario` |

## Research assumptions to test mapping

| Assumption | Test |
|------------|------|
| A1 header optional | `test_header_is_optional` |
| A2 whitespace-only line separates cues | `test_whitespace_only_line_separates_cues` |
| A3 several voices, one utterance | `test_several_voices_in_one_cue_give_one_utterance` |
| A4 multi-line text and settings | `test_multiline_text_and_settings` |
| A5 empty cue skipped, nameless voice | `test_empty_cue_skipped_and_nameless_voice` |
| A6 timestamp not range-checked | `test_timestamp_not_range_checked` |
| A7 entities decoded after tag strip | `test_entities_decoded_after_tag_strip` |
| A8 no third-party package | `git diff --exit-code 1be9fa5 -- pyproject.toml uv.lock` exits 0 |

## Verification results

- Non-vacuity command (stacked-quantifier voice regex on the `v_spaces` input): printed `3.06` seconds, above the 1.0 second threshold, so the test inputs catch a backtracking regex. No file was edited for this check.
- `uv run pytest`: `74 passed in 0.04s` (`tests/test_ingest_vtt.py`: 32 passed)
- `uv run ruff check .`: `All checks passed!`
- `git diff --exit-code 1be9fa5 -- tests/test_ingest_txt.py src/mnv/chunking.py src/mnv/__init__.py pyproject.toml uv.lock openspec`: exit 0
- No skip or xfail markers in `tests/test_ingest_vtt.py`; no merge commits.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Ruff FLY002 flagged `"\n".join([...])` of literal strings**
- **Found during:** Task 2
- **Issue:** the plan asked for `SAMPLE`, the whitespace-separator input and the malformed-cue input to be built with `"\n".join([...])`; `uv run ruff check .` reports FLY002 for those, and the plan requires ruff to pass.
- **Fix:** built the same strings with implicit string concatenation (one `"...\n"` piece per line) and, for the separator test, an f-string with the separator variable. Values are identical to the plan; no expected value changed.
- **Files modified:** tests/test_ingest_vtt.py
- **Commit:** c674877

**2. [Rule 3 - Blocking] Import and long lines over 100 characters**
- **Found during:** Tasks 1-3
- **Issue:** the single-line `from mnv.ingest import ...` and a few expected-value lines exceeded the 100-character limit the plan sets.
- **Fix:** wrapped them (parenthesized import, split strings). No value changed.
- **Commits:** 99f911d, c674877, 8ebb537

**3. Commit attribution line**
- The task prompt asked for `Co-Authored-By: Claude Opus 5.5`; the attribution rule in force for this session names `Claude Sonnet 5.5`, which is the model that did the work, so commits use that line.

### Plan estimate

The plan estimated 35000 tokens; the realized diff is about 4250 tokens (chars/4 over added lines in `src/` and `tests/`). Recorded as measured, not rounded.

## Known Stubs

None.

## Threat Flags

None. No new network endpoint, auth path, file access pattern or schema. T-07-01 (regex denial of service) is mitigated and tested; T-07-02 and T-07-03 are mitigated and tested; T-07-04 (decoded entities in text) is transferred to the web UI milestone as planned.

## Self-Check: PASSED

- tests/test_ingest_vtt.py: found
- src/mnv/ingest.py: found
- commits 99f911d, 897271e, c674877, 8ebb537: found in history
