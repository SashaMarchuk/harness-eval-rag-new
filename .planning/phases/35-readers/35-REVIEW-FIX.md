---
phase: 35-readers
fixed_at: 2026-12-13T19:36:08Z
review_path: .planning/phases/35-readers/35-REVIEW.md
iteration: 3
findings_in_scope: 7
fixed: 5
skipped: 2
status: all_fixed_or_declined
---

# Phase 35: Code Review Fix Report (iteration 2)

**Fixed at:** 2026-12-13T19:36:08Z
**Source review:** .planning/phases/35-readers/35-REVIEW.md (iteration 2)
**Iteration:** 2

**Summary:**
- Findings in scope: 6 (fix scope `all`: WR-01, WR-02, IN-01 to IN-04)
- Fixed: 4 (WR-01, WR-02, IN-01, IN-02)
- Skipped: 2 (IN-03, IN-04, both kept declined from iteration 1)

In this report, IDs like `WR-01` mean the iteration-2 findings. The iteration-1 findings have the same IDs but other meanings, so they are always written as "iteration-1 WR-01".

Each fix is one commit with a regression test on synthetic data. WR-01 has a second, test-only commit. For each finding, at least one new test case failed on the old code before the fix. Details:
- Some guard cases passed on the old code on purpose. In WR-02, the `chain` case keeps real cue numbers 2 and 3 dropped. In IN-01, the `prose-after-arrow` case keeps `--> 3 people left` as text.
- Some cases were added after the fix, so they were not run on the old code first: WR-02 `huge-number`, and IN-02 `trailing-mixed`, `after-time-mark` and `nbsp-inside`. The old IN-02 code strips only spaces and tabs, so all three IN-02 cases would give a second speaker there. The `nbsp-inside` input failed on the old code in an earlier draft of the test.
- The three WR-01 stream cases of the test-only commit were checked against the pre-fix `docx_lines`. Each escaped with the same raw error type.

## Verification

- `uv run pytest -q`: **1524 passed, 4 deselected** (the model tests). Before these fixes the count was 1505 passed.
- `uv run ruff check .`: **All checks passed**.
- Where the gates ran: in the lane checkout (branch `harness/20261213-141554-861d36/t76`). No worktree was used, so the result is reproducible from this tree.
- No test in `tests/test_command_provider.py` (the known timing-sensitive file) failed in the final run.

## Fixed Issues

### WR-01: The DOCX reader still raises errors other than ValueError for damaged ZIP entries

**Status:** fixed
**Files modified:** `src/mnv/docx_text.py`, `tests/test_docx_text.py`
**Commits:** 5c3f558 (fix and tests), 8520ced (test-only: format-level stream damage)
**Applied fix:** `docx_lines` now also catches `RuntimeError`, `zlib.error`, `OSError` and `lzma.LZMAError`, and turns each into `ValueError("cannot read the file as DOCX")`.
- `RuntimeError` covers an encrypted entry. It also covers `NotImplementedError`, a subclass, for an unknown compression method.
- `zlib.error` covers a damaged deflate stream.
- I probed more zip damage, as the guidance asked. A damaged bzip2 stream raises `OSError: Invalid data stream`. A damaged LZMA stream raises `lzma.LZMAError: Corrupt input data`. Both escaped before, so both are now caught. The input is bytes in memory, so an `OSError` here never comes from a real file.
- These probes already gave `BadZipFile`, which was handled: a central-directory size past the end of the file, a bad local header offset, a bad local signature, and a truncated entry.

**Test:** `test_a_damaged_zip_entry_raises_the_same_clear_error`, with 5 cases: damaged deflate stream, compression method 99, encrypted flag, damaged bzip2 stream and damaged LZMA stream. Each case also checks the type of `__cause__`. This proves that the case reaches the zipfile error it is meant to cover, and not `BadZipFile`. The existing `_stored_zip` helper and the byte-for-byte fixture test are unchanged.
- In 5c3f558 the three stream cases flipped bytes of compressed output. The error they reach could then change with the zlib, bzip2 or liblzma build. Commit 8520ced damages the format instead: a reserved deflate block type, a broken bzip2 signature and an invalid LZMA properties byte.
- **Check by a person:** `docx_text.py` now imports `lzma` at module level. A Python built without liblzma would fail to import the module. The uv-managed Python this project uses includes it.

### WR-02: For a second cue with no blank line before it, SRT silently drops a digits-only payload line

**Status:** fixed: requires human verification (logic change)
**Files modified:** `src/mnv/ingest.py`, `tests/test_ingest_captions.py`
**Commit:** e40002c
**Applied fix:**
- SRT: in a block, a digits-only line right before a later timing line is dropped as the cue number only when it is the previous cue's number + 1.
- The count starts from the number line before the block's first timing line. A cue whose number line is missing still counts as the next number.
- When the block's first cue has no number, no later digits-only line is taken as a number.
- Any digits-only line that is not dropped stays text of the previous cue, and its line number is added to `appended_lines`. The reader cannot tell a wrong cue number from a spoken number, so a person can check it in the report.
- The normal blank-line form is unchanged: the number line before the block's first timing line is still dropped.
- A number longer than 9 digits is never compared. This keeps `int()` far from Python's digit limit.

So the review's input now gives Anna `The answer is 42`, with `appended=4`.

**Check by a person:** after one rejected number, the count is one ahead of the file's own numbers. In one block with no blank lines and cue numbers 1, 2, 4, 5, the lines `4` and `5` both stay text and are reported (lines 7 and 10). No text is lost. The reviewer's sketch behaves the same way.

**Test:** `test_srt_drops_a_digits_only_line_before_a_timing_line_only_as_the_next_cue_number`, with 5 cases: `not-the-next-number` (the review's `42` input), `count-continues-past-a-missing-number`, `no-first-number`, `chain` (real numbers 2 and 3 are still dropped, nothing reported) and `huge-number` (5000 digits). The existing `test_a_cue_without_a_blank_line_before_it_starts_a_new_cue` is unchanged and passes. Its `2` case still gives `appended_lines == ()`.

**WebVTT part: declined, no code change.** Without a blank line before it, a WebVTT cue id cannot be told apart from speech. The WebVTT identifier pattern is `.+`, so any rule that drops the line before a later timing line would also drop real speech, such as `Anna: Hello` in `00:01.000 --> 00:02.000\nAnna: Hello\n00:03.000 --> ...`. So a line like `Date: cue-two` or `#cue-two` in this position stays text of the previous cue. Normal blank-line cue ids (`Date: cue-one`, `#cue-one`) are still dropped, and their existing tests pass unchanged. Which rule wins here (the ticket's cue-id rule or the WebVTT parsing algorithm) is an owner decision.

### IN-01: Broken timing lines with no start time are now indexed as words

**Status:** fixed
**Files modified:** `src/mnv/ingest.py`, `tests/test_ingest_captions.py`
**Commit:** 6cfe349
**Applied fix:** `_BROKEN_TIMING_RE` has one more branch: an arrow followed by a full clock (optional hours, `mm:ss` and a `.` or `,` fraction), then optional settings. This is the reviewer's pattern. `--> 00:02.000` and `--> 00:00:02,000 align:start` are dropped as 35-D15 syntax again. `--> 3 people left`, `prices --> up` and a bare `-->` stay text and are reported. The pattern stays linear: 100,000-character inputs match in under 2 ms. The 20,000-space test in `tests/test_ingest_vtt.py` still passes.
**Test:** `test_a_timing_line_without_a_start_time_is_dropped_but_prose_is_kept`, with 3 cases: WebVTT end time only, SRT end time with settings, and `--> 3 people left` (kept, line 6 reported).

### IN-02: `_blank` treats all Unicode whitespace as blank, but names strip only space and tab

**Status:** fixed (differs from the proposed code)
**Files modified:** `src/mnv/ingest.py`, `tests/test_ingest_speaker_lines.py`
**Commit:** 08dd60e
**Applied fix:** `_speaker_name` now turns each whitespace character other than space and tab (NBSP, U+3000) into a plain space. Then it strips spaces and tabs from the ends. So ` Anna` with a leading NBSP is the same speaker as `Anna`, and `Anna<NBSP>Smith` is `Anna Smith`. `_numbered_lines` is unchanged, as the review and the guidance asked.
**Why it differs from the proposed code:** the proposed `" ".join(words)` also collapses runs of spaces inside a name. The full suite showed that this breaks an existing test, `tests/test_web_meeting.py::test_meeting_page_preserves_internal_whitespace`. That test pins the speaker `Ann  Lee` (two ASCII spaces) on the meeting page. I may not weaken it, so runs of spaces and tabs inside a name stay as typed. One effect remains: `Anna  Smith` (two spaces) and `Anna Smith` are still two speakers. This was already the case before, and the page test requires it.
**Test:** `test_unicode_whitespace_in_a_speaker_name_is_not_a_new_speaker`, with 6 cases: leading NBSP, leading U+3000, NBSP inside brackets, trailing U+3000 and NBSP, NBSP after a time mark, and NBSP inside a two-word name. Each case expects the same speaker for both lines.

## Skipped Issues

### IN-03: In a DOCX, one late `Label: text` paragraph turns all earlier prose into header, and nothing stores the header

**File:** `src/mnv/ingest.py:780-795`
**Reason:** This is still declined with the iteration-1 reason, and it needs an owner decision. The code follows the literal SRC-008 text: in the DOCX reader, the lines before the first speaker line are the header. An at-least-half threshold would break the `document.docx` fixture expectations (35-07-SUMMARY). The other way is to persist `header` in the index and the store, which is new behaviour in other modules. Only an owner or a new ticket can decide that. No code was changed.
**Original issue:** A DOCX made of prose and a closing `Next steps: ...` paragraph keeps the prose out of search, because `index.py` and `store.py` never read `transcript.header`.

### IN-04: DOCX tables and tracked insertions are dropped with no sign in the parse report

**File:** `src/mnv/docx_text.py:9-10, 31-32`
**Reason:** This is still declined with the iteration-1 reason. The finding's own fix says to track it in a new ticket. Decision 35-D16 documents the limitation. A skipped-paragraph count would add a field that SRC-009 does not define, and requirement changes belong in `openspec/`. No code was changed.
**Original issue:** A table cell and a run inside `w:ins` disappear, and the parse report does not say so.

## Iteration 1 record (short)

Source: `35-REVIEW.iter1.md`. Fix scope `all`, 10 findings in scope, 8 fixed and 2 skipped.

| Iteration-1 finding | Disposition | Commit |
|---|---|---|
| WR-01 second cue without a blank line merged into the previous cue | fixed (human verification) | 38dce38 |
| WR-02 prose line with `-->` dropped | fixed (human verification) | eaf76ba |
| WR-03 file of only Unicode whitespace accepted | fixed (human verification) | 9ca289b |
| WR-04 malformed DOCX raises AttributeError | fixed | 1715499 |
| WR-05 Whisper times have no upper bound | fixed (human verification) | feda9f1 |
| IN-01 UTF-32 BOM decoded as UTF-16 | fixed | d398940 |
| IN-02 SRT tag pattern removes word-shaped "tags" | fixed | 7faf319 |
| IN-05 `lxml` imported but not declared | fixed | 1d5f2eb |
| IN-03 late DOCX speaker line turns prose into header | skipped: needs an owner decision (SRC-008 rule, or persist `header`) | none |
| IN-04 DOCX tables and tracked insertions dropped silently | skipped: limitation 35-D16, track in a new ticket | none |

Iteration-2 WR-01 completes iteration-1 WR-04. Iteration-2 WR-02 corrects part of iteration-1 WR-01.

---

_Fixed: 2026-12-13T19:36:08Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 2_


## Iteration 3

Source: `35-REVIEW.md` (iteration 3). One finding, fixed by the orchestrator after the last
re-review (the --auto loop cap is 3 iterations).

| Finding | Result | Commit |
|---|---|---|
| WR-01 prose after a full clock in a line without a start time was dropped (`--> 00:02.000 then Bob left`) | fixed: only `name:value` cue settings may follow the clock; the line is kept and reported (SRC-007, SRC-009). Regression cases `prose-after-clock` and `webvtt-end-only-with-settings` in `tests/test_ingest_captions.py` | 194c464 |

Gates after the fix: `uv run pytest -q` gave 1525 passed, 1 failed, 4 deselected. The failure is
`tests/test_command_provider.py::test_timed_out_invocation_preserves_other_active_slot`, a known
timing-sensitive provider test this branch does not touch (see `deferred-items.md`). A rerun of
that file passed 2 of 3 times. `uv run ruff check .` passed.

Open findings: none. Declined with reasons: IN-03 and IN-04 (DOCX header rule and DOCX
tables/tracked insertions) and the WebVTT cue id without a blank line before it.
