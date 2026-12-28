---
phase: 82-translate-role-ingest-and-store-mode
reviewed: 2026-12-28T14:15:14Z
depth: standard
files_reviewed: 11
files_reviewed_list:
  - docs/audit/translation.md
  - openspec/changes/translate-to-english/design.md
  - pyproject.toml
  - security/audit.py
  - src/mnv/local_translation.py
  - src/mnv/translation.py
  - tests/test_build_lifecycle.py
  - tests/test_console_script.py
  - tests/test_dependency_audit.py
  - tests/test_translation_ingest.py
  - uv.lock
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 82 code review

Reviewed the phase diff, README, runtime pins and lock. Checked TRN-001, TRN-003, TRN-005 and TRN-007 against the ingest, build and reader paths. Compared the translation cache and recording keys with the provider configuration. Checked the original text, timing, keyword terms and failed meeting markers through layer construction.

## Fixed in the first review cycle

**Warning in src/mnv/store.py.** Replay blocked remote embedding roles but the local embedding loader could still fetch weights. The new test in tests/test_translation_ingest.py reproduced the issue with a fake loader. Replay now passes the cache-only flag to the loader. The README explains how to use the hash embedder instead.

## Follow-up review

The replay path checks the recording before constructing a translation client. A missing reply stops ingest. The new test confirms that the local embedding loader receives the cache-only flag. Normal ingest retains the existing download behavior. No findings remain open.

The operator approved Transformers 5.27.0 for the application extra. The benchmark keeps its measured versions and model pin. The Linux dry run selected the CPU wheel. Human review of the manifest and lock remains pending.

## Second review cycle

Reviewed the follow-up changes to the local adapter, language counts, tests, README and audit. The language list contains 66 detector codes. The pinned card was unavailable offline. Three synthetic calls with a small Marian model and a fake tokenizer produced no generation warnings. The audit attributes the benchmark comparison to the lead.

### Resolved findings

- **Local ingest** (TRN-003). A synthetic 301-token input exceeded a 300-position encoder and raised IndexError. The adapter checks the token count before generation. The regression test checks the original text, failure count and next translation.
- **MCP search and get** (TRN-005). Selecting one collection from several bypassed the mode check. Search now checks the final selection. The regression test reproduced the mismatch and confirms both modes and the rebuild command. Shared HTTP search and get preserve the typed mismatch diagnostic. Other store errors keep their generic messages.

No open findings. The manifest and lock still require human review.

## HTTP answer follow-up

Resolved one warning in the HTTP answer handler (TRN-005). The handler opened a single store twice. It now assigns the mode after filtering and lets search validate the store before any provider call. The regression test runs the real answer path with a fake provider for both collection configurations. The response includes only the modes and rebuild hint.

No findings remain open. Human review of the dependency files remains pending.

## Narrative Findings (AI reviewer)

### Plan 04 review for ticket 254 (long utterances and CPU audit)

No open findings. Checked the changes against TRN-001, TRN-003, TRN-007 and SEC-004.

The splitter returned 30 pieces for 30 sentences. A 121-word input produced pieces of 40, 40, 40 and 1 words. The installed generation configuration accepted the override that disables forced ending tokens. A failed piece raises before the adapter returns a joined reply. The ingest path records the failure before the next run checks the meeting digest. The local cache key includes the adapter version and the replay key stays compatible with recorded replies.

The locked export carries separate Linux and non-Linux markers for PyTorch. The scanner preserves those markers and checks the public version against the report. The tests exercise missing packages, skipped scans, version mismatches and findings with and without fixes. The benchmark pins match the measured versions. The audit document lists all box numbers from 101 through 140 in order.

_Reviewer: gsd-code-reviewer_

### Follow-up review after the routing clock correction

Reviewed the ticket diff through `a7b22b7` (routing clock correction). No open findings.

The only source change since local verification is the first line of `test_refused_replacement_keeps_indexed_meeting`. The patch targets the clock that `save_decisions` reads in `src/mnv/routing.py:276`. Both builds now use the same timestamp. The test still compares all routing rows and checks the refused file status and indexed meeting.

For TRN-001, TRN-003 and TRN-007, the adapter checks the prefixed input and the final generated token before decoding. The failed second piece never reaches the cache or recording writes. The retry test checks both failure paths. The local cache version leaves the replay identity unchanged.

For TRN-002, the audit lists the selected revision and all 40 box numbers in order. For SEC-004, the lock selects PyTorch 2.14.1+cpu on Linux. The scanner retains the platform marker and checks the public version. The tests cover both outcomes for a known vulnerability and reject incomplete reports.

The lead's merge condition remains in force. “The hosted audit stays pending until the pull request exists and is a condition of the merge, not of verification or validation.”
