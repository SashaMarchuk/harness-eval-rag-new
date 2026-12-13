---
phase: 35-readers
reviewed: 2026-12-13T19:46:31Z
depth: standard
iteration: 3
files_reviewed: 5
files_reviewed_list:
  - src/mnv/docx_text.py
  - src/mnv/ingest.py
  - tests/test_docx_text.py
  - tests/test_ingest_captions.py
  - tests/test_ingest_speaker_lines.py
findings:
  critical: 0
  warning: 1
  info: 0
  total: 1
  necessity: 0
status: issues_found  # WR-01 fixed in 194c464, see 35-REVIEW-FIX.md
---

# Phase 35: Code Review Report (iteration 3)

**Reviewed:** 2026-12-13T19:46:31Z
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found (one Warning)

## Summary

This review checks only the iteration-2 fix commits, `git diff 8909108..8520ced`. Iteration 2 is kept in `35-REVIEW.iter2.md`. In this report, `WR-01` means this iteration's finding. "Iteration-2 WR-01" means the finding that a fix commit answers.

Method:
- Each claim was reproduced by calling `parse_transcript_bytes` or `docx_lines` with synthetic input.
- Old behaviour was checked by running the same input against `src/mnv` from `8909108`, which was extracted to a scratch directory.
- The proposed fix for WR-01 was applied to a scratch copy of `src/` and tested there. A session hook confirmed that pytest imported the patched module.
- `uv run pytest -q`: 1524 passed, 4 deselected (the model tests). `uv run ruff check .`: all checks passed.
- I read the full test diff. It removes no line, so no test was weakened. Each new case asserts the behaviour that the fix report describes.
  - The DOCX stream cases damage the format itself: a reserved deflate block type, a bad bzip2 magic and an invalid LZMA properties byte. So the `__cause__` type checks do not depend on the zlib, bzip2 or liblzma build.
- Necessity was checked against `necessity-review.md`, and it gives no finding. The 9-digit cue-number guard is needed, because the SRT identifier `[0-9]+` has no length bound and Python's `int()` has a 4300-digit limit. The `OSError` catch is reachable, because a damaged bzip2 stream raises `OSError`.
- This repository has no project skills (`.claude/skills` and `.agents/skills` do not exist).

Three of the four fixes work with no regression. The fourth (iteration-2 IN-01) adds one new silent text loss, see WR-01.

- **Iteration-2 WR-01 (DOCX zip errors):** I mutated 24,000 packages at random, in four groups: deflate, stored, bzip2 and LZMA. None let an exception other than `ValueError` escape. I also tested targeted header damage for each of the four methods. These cases were:
  - an oversized compressed size (`0xFFFFFFF0` and 4 times the file size);
  - a ZIP64 marker with no extra field;
  - a bad extra-field length;
  - flag bit 5 (patched data) and flag bit 6 (strong encryption).

  Each case ends as `ValueError("cannot read the file as DOCX")`. Its cause is `BadZipFile` or `NotImplementedError`. A valid package still reads.
  - **Module-level `import lzma` (the fix report asked a person to check it):** this is not a defect for this project. The uv-managed CPython that the project uses includes `_lzma`. `mnv.ingest` imports `docx_text` only inside `_read_docx`. So a Python built without liblzma could still read every text format. Only a DOCX read would fail, with `ImportError`.
- **Iteration-2 WR-02 (SRT digits-only line):** the review's `42` input now gives Anna `The answer is 42`, and line 4 is reported. Other checks:
  - Real cue numbers in a chain (1, 2, 3) are still dropped, and nothing is reported.
  - Zero-padded numbers (`0001`, `0002`) are still dropped.
  - The normal blank-line form is unchanged.
  - Stray text before the first cue stays its own utterance.
  - A 5000-digit number does not crash.
  - The 2-second merge still works: `Hello again` is merged, and `late`, 5 s later, stays separate. A kept digits-only line does not block the merge (`Hello 7 again`).
  - The gap case (cue numbers 1, 2, 4, 5 with no blank lines) keeps `4` and `5` as reported text. The fixer disclosed this. No text is lost, and no rule can tell a skipped cue number from a spoken number, so this is not a finding.
- **Iteration-2 IN-01 (broken timing with no start time):** these work as intended:
  - `--> 00:02.000` and `--> 00:00:02,000 align:start` are dropped.
  - `--> 3 people left` and a bare `-->` stay as reported text.
  - Stray lines with an arrow in a URL stay as reported text. Both `see https://x.com/?q=a-->b&t=1` and `--> https://x.com/?t=00:02.000` are kept, because a URL is not a clock.

  But prose after a full clock is now dropped silently, see WR-01.
- **Iteration-2 IN-02 (Unicode whitespace in names):** these work as intended:
  - A leading NBSP and a U+3000 around a name give one speaker.
  - NBSP inside brackets gives one speaker.
  - `Anna<NBSP>Smith` becomes `Anna Smith`.
  - `Ann  Lee`, with two ASCII spaces, is kept as typed.
  - `Bob: <U+3000>` alone still raises `EmptyTranscriptError`, so the iteration-1 WR-03 rule holds.
  - VT, U+0085 and U+2028 inside a name also become a space, and none of them crashes.

Protected rules re-checked on the new code:
- WebVTT `Date: cue-one` and `#cue-two` after a blank line are dropped.
- The literal URL query text `?a=1&b=2` is kept in a cue. The stray-line URL cases above are also kept.
- `10:30: meeting starts` in a cue and `10:30: we begin` in speaker lines are not speakers.
- The 2-second same-speaker merge holds.

Checked and not counted, because the old code (`8909108`) gives the same result:
- The NBSP fix covers the name only. NBSP as a separator still blocks a speaker line:
  - `[Anna<NBSP>10:30] hi`: `_TRAIL_MARK_RE` needs a space or tab before the time.
  - `Anna:<NBSP>hi`: `_COLON_SPACE_RE` needs a space or tab after the colon.
- So the line becomes header text, or text appended to the previous speaker. Iteration 2 did not ask for this, and this diff does not change it. If it matters, it belongs in a new ticket.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: The new "no start time" branch drops prose after the clock, and the report does not show it

**File:** `src/mnv/ingest.py:330-333` (`_BROKEN_TIMING_RE`), used at `src/mnv/ingest.py:456` (`add_stray`)
**Issue:** The new second branch ends with the same `(?:[ \t].*)?` tail as the first branch. So any words after the end time count as cue settings, and the whole line is dropped as broken timing. Input:

`WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\n--> 00:02.000 then Bob left\n`

- `8909108` gave `'hi --> 00:02.000 then Bob left'` with `appended=(6,)`.
- `8520ced` gives `'hi'` with `appended=()`.

The words `then Bob left` are lost, and nothing reports them. SRC-007 says "every word of every cue text ... appears in some utterance".

This text loss is new in this diff, so it is a Warning, as iteration 2 rated the new `42` loss. It is the same class as the deferred `3 --> 2 comeback` item in `deferred-items.md`. That item is about the first branch, and this fix does not touch the first branch.

The new branch can be made narrow on its own. Only `name:value` settings may follow the clock. WebVTT cue settings always have this form, for example `align:start`, `line:0` and `position:10%`.
**Fix:**
```python
_BROKEN_TIMING_RE = re.compile(
    r"(?:[0-9:.,]+[ \t]*-->(?:[ \t]*[0-9:.,]+)?(?:[ \t].*)?"
    r"|-->[ \t]*(?:[0-9]{1,9}:)?[0-9]{2}:[0-9]{2}[.,][0-9]{3}(?:[ \t]+[^\s:]+:[^\s]*)*[ \t]*)"
)
```
Checked on a scratch copy of `src/`:
- The 268 tests in `test_ingest_captions`, `test_ingest_vtt`, `test_ingest_formats` and `test_ingest_speaker_lines` pass. The `webvtt-end-only` and `srt-end-only-with-settings` cases are among them.
- These are still dropped: `--> 00:02.000`, `--> 00:00:02,000 align:start` and `--> 00:02.000 align:start line:0`.
- `--> 00:02.000 then Bob left` is now kept and reported (`appended=(6,)`).
- `--> 3 people left`, `prices --> up`, a bare `-->` and both stray URL lines are still kept.
- The deferred first branch is unchanged: `3 --> 2 comeback` still matches.
- Inputs of 50,000 to 120,000 characters run in about 3 ms.

Add `("WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n\n--> 00:02.000 then Bob left\n", "hi --> 00:02.000 then Bob left", (6,))` to `test_a_timing_line_without_a_start_time_is_dropped_but_prose_is_kept`. If the owner prefers the current behaviour, add this shape to the deferred item instead.

## Declined (carried over)

These items are not counted in `findings`. Each was declined with a reason in an earlier iteration, and this review does not re-raise them.

- **IN-03 (iterations 1 and 2): In a DOCX, one late `Label: text` paragraph turns all earlier prose into header, and nothing stores the header.** This is in `src/mnv/ingest.py`, `_read_docx`. Declined: the code follows the SRC-008 header rule. Changing it, or storing `header`, needs an owner decision or a new ticket.
- **IN-04 (iterations 1 and 2): DOCX tables and tracked insertions are dropped with no sign in the parse report.** This is in `src/mnv/docx_text.py:9-10`. Declined: decision 35-D16 documents the limitation. Track it in a new ticket.
- **Iteration-2 WR-02, WebVTT part: a WebVTT cue id with no blank line before it stays text of the previous cue.** Declined: with no blank line before it, a cue id cannot be told apart from speech, because the identifier pattern is `.+`. Which rule wins is an owner decision.

---

_Reviewed: 2026-12-13T19:46:31Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
_Iteration: 3_
