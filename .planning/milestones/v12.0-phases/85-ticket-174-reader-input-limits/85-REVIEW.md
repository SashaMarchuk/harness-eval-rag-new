---
phase: 85-ticket-174-reader-input-limits
reviewed: 2026-12-28T05:58:17Z
depth: standard
files_reviewed: 25
files_reviewed_list:
  - tests/test_build_lifecycle.py
  - README.md
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/demo.py
  - src/mnv/docx_text.py
  - src/mnv/gdrive.py
  - src/mnv/index.py
  - src/mnv/ingest.py
  - src/mnv/limits.py
  - src/mnv/manifest.py
  - src/mnv/routing.py
  - src/mnv/sources.py
  - src/mnv/store.py
  - src/mnv/upload.py
  - tests/test_cli_errors.py
  - tests/test_cli_index.py
  - tests/test_cli_sync.py
  - tests/test_config_docs.py
  - tests/test_gdrive.py
  - tests/test_ingest_captions.py
  - tests/test_ingest_header.py
  - tests/test_ingest_segments.py
  - tests/test_reader_limits.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 85 code review

## Review of the routing change

The phase diff covers 25 files. Routing now reads the last good cache after a refused replacement. The lifecycle test checks that the indexed meeting and routing decision survive. A first refusal has no cache and stays out of routing.

### WR-03 — Returning file after a refusal

**File:** `src/mnv/sources.py`

Removing a file clears its cache path but preserves its digest. A refusal on return replaces the removed status. The next valid sync reported unchanged for the original bytes and changed for different bytes.

**Fixed:** Both digest branches now check for a recorded cache path. Both cases in `test_removed_file_returns_after_refusal` failed before the fix and passed afterward. Each reports new with the original meeting ID.

The automatic re-review found no open findings. All 159 focused tests passed.

## Previous review

## Summary

The phase summaries lacked task commit rows. The GSD resolver used the phase range. The 24 files matched the execution diff. Review covered SEC-001, CFG-001 and ONB-003.

## Narrative Findings (AI reviewer)

The automatic re-review found no open issues.

## Resolved finding

### CR-03: BLOCKER — large integers bypass the depth check

**File:** `src/mnv/ingest.py:661-667`

**Issue:** Python raises a plain `ValueError` when a JSON integer exceeds its digit limit. The reader treats this as invalid syntax and skips the depth check. A valid segment with an extra field containing 65 nested arrays around a 4,301-digit integer returned a paragraph transcript in automatic mode.

**Fix:** Catch `json.JSONDecodeError` separately for text headings. Check depth on other `ValueError` exceptions as on recursion errors. Test the large integer and retain the heading regression.

**Resolution:** The original input now raises `ReaderRefusal` naming `limits.max_json_depth`. All three focused tests passed across both reader entry points and the heading fallback.

`uv run --offline --no-sync pytest -q tests/test_reader_limits.py -k "deep_json or non_json_heading"`

## Prior re-review

Commit `09cdd9b` supplies the remaining compressed input before the final bounded output read. Both exact-size cases passed. The forged-size test confirmed that the decoder stayed within budget.

## Resolved finding

### CR-02: BLOCKER — an exact-size member can end in a separate compressed block

**File:** `src/mnv/docx_text.py:58-70`

**Issue:** The decoder raises as soon as the output reaches the budget, even when the remaining compressed input contains only the end marker. A ZIP member with sixteen stored DEFLATE blocks of 65,531 bytes each followed by an empty final block reproduces this. Each compressed block fills a 65,536-byte input read. Python's ZIP reader returned all 1,048,496 bytes, but the archive check refused the same member with that exact budget. Sorting empty members first does not handle an empty block inside a nonempty member.

**Fix:** Verify the stream terminator at the boundary without allowing output beyond the budget. Add an exact-size regression with a separate final block and keep the forged-size test.

**Resolution:** The sixteen-block reproduction passed. The DOCX regression with 14,000 empty blocks also passed. All four archive checks passed with `pytest -q tests/test_reader_limits.py -k "exact_budget or archive_boundary or bomb"`.

## Earlier review

### CR-01: A large configured ceiling can crash sync

**File:** `src/mnv/ingest.py:37-40`

**Issue:** A positive integer such as `max_file_mb: 100000000000000` passes configuration validation. The resulting read size exceeds Python's signed size type. Even a short file raises an uncaught OverflowError. The default also requests a 50 MiB buffer for every small file.

**Fix:** Read bounded chunks, stopping at the first byte over budget. Test a short file with a large limit.

## Warnings

### WR-01: An empty compressed member causes a false refusal

**File:** `src/mnv/docx_text.py:58-68`

**Issue:** A valid archive that exactly fills the budget and then contains an empty deflated member reaches the refusal before decoding that member. The same condition can occur when the decoder still needs to consume an end marker.

**Fix:** Allow a one-byte probe when the output budget is exhausted. Raise only if the decoder produces more data. Add an empty compressed member to the exact-boundary test.

### WR-02: A refused Google Doc gets the wrong meeting ID

**File:** `src/mnv/sources.py:406,542,559`

**Issue:** The initial refusal strips the final dotted component of a Google Doc title. The next successful sync reuses that ID. A first refusal of `Q3 plan v2.1` produces `q3-plan-v2` instead of the ID in the existing Drive test.

**Fix:** Forward the same suffix policy as the successful Drive path to both refusal calls. Check the ID after a retry.

## Automatic re-review

- CR-01 fixed in `1a6237d`. Chunked reads keep each request within 64 KiB. The large-limit test reads a short file successfully.
- WR-01 fixed in `1a6237d`. The decoder can consume an empty member at the boundary. The forged-size case still fails as expected.
- WR-02 fixed in `5c3c06a`. Both Drive refusal paths preserve the title when assigning the meeting ID. Retry tests cover size and line limits.

All four regression cases reproduced before the fixes and passed afterward. The follow-up review found no open issues.
