---
phase: 85-ticket-174-reader-input-limits
reviewed: 2026-12-28T02:31:58Z
depth: standard
files_reviewed: 24
files_reviewed_list:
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
  critical: 1
  warning: 2
  info: 0
  total: 3
  necessity: 0
status: issues_found
---

# Phase 85 code review

## Summary

The phase summaries lacked task commit rows. The GSD resolver used the phase range. The 24 files matched the execution diff. Review covered SEC-001, CFG-001 and ONB-003.

## Narrative Findings (AI reviewer)

## Critical Issues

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
