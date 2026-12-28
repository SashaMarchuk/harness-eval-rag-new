---
phase: 71-doctor
reviewed: 2026-12-27T22:29:42Z
depth: standard
files_reviewed: 6
files_reviewed_list:
  - src/mnv/cli.py
  - src/mnv/doctor.py
  - src/mnv/output.py
  - tests/test_cli_doctor.py
  - tests/test_doctor.py
  - README.md
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 71 Doctor code review

## Summary

Reviewed the Doctor changes against the integration branch and the lead's decisions for ticket 236. The findings concern ONB-002 (Doctor checks) and CFG-003 (secret protection). The Markdown notice covers SRC-012 (Markdown opt-in).

## Narrative Findings (AI reviewer)

Reviewed the six phase files at the Drive diagnostics merge (`2a08e15`) against its first parent and main. No open findings for ONB-002, SRC-012 or CFG-003. The merge kept the Doctor renderer and shared output guard intact. The CLI passes the credentials collected by `load_config` to Doctor. The unknown-key case still reaches the Doctor renderer. File access errors use the shared CLI handler.

The literal-tab assertions now match the formatter on main. Both commands returned 2 with empty stdout and a single stderr line. The focused Doctor and CLI error selection passed 127 cases, including both status collision tests, the fixed-line comparison, URL masking and terminal encodings. No automatic fixes were needed.

## Prior review at 2026-12-27T21:34:57Z

Rechecked all six files at `cef8972` against the integration branch. No open findings. The lead's store decision resolves the earlier question about ONB-002. With a synthetic transcript and empty model cache, `mnv index data` left the store and MCP checks failing. Doctor recommended ingestion and exited 1. After `mnv ingest data --embedder hash`, both checks passed. Doctor printed the cache warning and remedy and exited 0.

All 67 Doctor cases passed, including the fixed-line comparison, variable masking, terminal encodings and SRC-012 notice. The literal-tab probes for `config check` and `find` matched main byte for byte on both streams and returned 2. Automatic fixes had no findings to address.

## Prior review at 2026-12-27T20:22:20Z

No open findings. The only change since the validated Doctor revision (`69237f6`) is the regression test at `tests/test_cli_doctor.py:288-295`. It checks the baseline prefix before configuring the synthetic credential, then compares the complete output. Both calls check the exit code and empty stderr.

The CLI collects the configured value before offline dispatch (`src/mnv/cli.py:446-447`). The test reaches the same renderer as the variable boundary tests at `tests/test_cli_doctor.py:404-413`. The comparison follows the lead’s final decision on ticket 236. No automatic fixes were needed.

## Prior review at 2026-12-27T18:55:17Z

No open findings. The follow-up review confirmed the fixes in `src/mnv/doctor.py:128-190` and the regression tests in `tests/test_cli_doctor.py:370-401`.

The review applied the fixed-text decision in the phase 71 second plan. Two synthetic matches appeared entirely within literal check labels, one across adjacent labels. Both fall within the approved exception. The review checked variable text separately and retained the status collision tests.

### CR-03 (fixed) — Terminal escaping hides the remedy

**File** `src/mnv/doctor.py:51-60,183`

The ASCII path regression produced only `fix: <redacted>` when the escaped path matched a configured value. The final diagnostic check replaced the entire message. Doctor now checks the printable remedy for matching spans. The test confirms the action and safe path prefix survive and the matching text stays hidden.

The follow-up passed all 66 Doctor tests. The installed command passed the indexed offline, Markdown, unknown key, missing folder and closed-port checks. Both literal-tab errors matched main byte for byte.

## Resolved findings from the initial review

The renderer preserved the action and safe path prefix in the missing-folder example. A second check combined three boundary matches in one render. The output preserved both checks and the remedy while breaking all three matches. The new tests also cover the trailing newline.

### CR-01: BLOCKER — A path match hides the entire remedy

**File:** `src/mnv/doctor.py:129-137`

**Issue:** Only provider remedies use span masking. A missing folder named `missing-private99` with the synthetic credential `private99` produced `fix: <redacted>` in a direct renderer check. The action and safe path prefix disappeared.

**Fix:** Apply span masking to all remedies. Retain the final encoding check and test a long credential matching one path component.

### CR-02: BLOCKER — A credential can span a label and a variable field

**File:** `src/mnv/doctor.py:121-137,271-274`

**Issue:** The renderer checks fields separately. A store with detail `engineering` emits the synthetic credential `store engineering` across the label boundary. A subsequent failed store check can also complete `engineering\nfail store`. The same gap affects the remedy prefix and Markdown notices.

**Fix:** Check assembled output for matches touching variable text. Mask the matching variable spans while preserving the fixed labels. Add regression cases for both boundaries and the final newline.

---

_Reviewer: gsd-code-reviewer_

## Earlier review history


# Phase 71 Doctor follow-up review

## Summary

The review covered the Doctor changes for ticket 219 against ONB-002 and CFG-003. The hostname fix passed re-review. No findings remain open.

## Narrative Findings (AI reviewer)

### CR-05 (Blocker, fixed) — Masking a path changes the hostname

**File:** `src/mnv/doctor.py:99-110`

**Issue:** A direct call to `_printable_endpoint` with `http://café.local/v1/test` and the synthetic value `test` returned `http://caf%C3%A9.local/v1/<redacted>`. The provider parser returned `http://xn--caf-dma.local/v1/test`. A match in the path sends the entire URL through path quoting, which produces a different hostname.

**Fix:** Preserve the original printable hostname or use the provider's ASCII hostname when it contains no matching value. Keep unsafe characters escaped and check for matches again after formatting. Test a Unicode host with a masked path.

**Re-review:** Doctor uses the provider's ASCII hostname when the original host survives masking. It checks the formatted endpoint again for credential matches. The new mocked failure test failed before the fix and passed afterward. It checks the hostname, port, masked path, variable output and exit code. All 51 Doctor tests passed.

## Prior review at 2026-12-27T08:16:34Z

### CR-04 (Blocker, fixed) — The fallback marker can crash Doctor

**File:** `src/mnv/doctor.py:82-86,107`

**Issue:** With strict ASCII stdout, a direct renderer call for the loopback endpoint ending in `/aPATHb` raised `UnicodeEncodeError` on the ellipsis. The synthetic inputs were `ab`, `PATH`, `a<redacted>b`, `a<hidden>b`, `a***b` and `a[masked]b`. Configuration can collect source credentials alongside the five provider values. The test at `tests/test_cli_doctor.py:312-339` stops at the preceding marker.

**Fix:** Prefer printable ASCII fallback characters and check the output encoding before using other characters. Exercise the fallback with a strict ASCII stream.

**Re-review:** Doctor now tries printable ASCII first and checks each candidate against the output encoding. The strict ASCII regression checks the full endpoint outside the masked span, the failure status, the remedy and exit code 1. It checks every synthetic value against the variable text.

## Prior review at 2026-12-27T07:12:00Z

The review covered the Doctor changes for ticket 219 against ONB-002 and CFG-003. The fixed labels and both closed-port cases have direct assertions. No findings remain open.

### CR-01 (Blocker, fixed) — A match in the surrounding prose removes the URL scheme

**File:** `src/mnv/doctor.py:91-94`

**Issue:** The renderer passes the entire remedy to `_mask_spans`. A synthetic value formed from the final word of the introduction, a space and the first four URL characters removes the scheme from an otherwise safe loopback URL. A direct call returned zero occurrences of the full URL. The current cases in `tests/test_cli_doctor.py:304-315` cover matches inside the URL only.

**Fix:** Mask matches inside the URL and handle boundary matches on the prose side. Check the resulting variable field for newly formed matches. Add a regression case that checks the complete URL and the absence of the synthetic value.

**Re-review:** The URL boundary fix in commit `9693b5d` masks each part separately. The renderer checks the joined remedy and uses the masked endpoint alone when a match crosses either boundary. The two new tests check the full URL and the variable output on both sides. The original collision tests still check the complete provider remedy.

## Earlier review evidence

The review at 2026-12-27T04:22:59Z covered the two files above, `src/mnv/cli.py`, `src/mnv/output.py` and `README.md`. It closed with no open findings.

# Phase 71 Doctor code review

## Summary

The review covered the Doctor command, shared CLI changes, tests and documentation for ONB-002. The review found incorrect provider results, unsafe terminal output and a crash on an escaped path.

The follow-up review confirmed all three fixes and checked the shared output guard. No findings remain open.

## Resolved findings

### CR-03 Fixed — An unpaired surrogate crashes the diagnostic renderer

**File:** `src/mnv/doctor.py:38-49`, `src/mnv/output.py:11`

**Issue:** With `data_dir: "bad\uD800"` in a temporary `mnv.yaml`, running `mnv doctor --offline` raised `UnicodeEncodeError` at stdout.write on UTF-8 stdout. The YAML escape passes the nonempty string check in `src/mnv/config.py:787-809`. The folder check puts that path into its fix. Control character filtering leaves the surrogate intact, so the entire report fails to print.

**Fix:** The diagnostic formatter escapes unpaired surrogates before the final credential check. The regression test reproduced the crash before the fix and now confirms the full report, escaped path and exit code.

### CR-01 Fixed — Invalid embedding responses passed the probe

**File:** `src/mnv/doctor.py:122-124`

**Issue:** A mocked response of `{"data":[{}]}` returns `ok` for the embed provider. The probe also omits the configured dimensions. The regular provider sends the requested dimensions and checks the returned vector in `src/mnv/openai_embeddings.py:83-105`.

**Fix:** Doctor closes the existing embedder after its single dimension probe. The constructor closes the client on failure. Both regression cases verify the request count and dimensions.

### CR-02 Fixed — Configuration paths could inject terminal commands

**File:** `src/mnv/doctor.py:35-44`, `src/mnv/doctor.py:61`

**Issue:** A missing data directory named `bad\x1b[2J` produces a fix containing the raw screen-clear sequence. The configuration accepts this path and splitting lines leaves the escape intact. Store paths and unknown keys also reach this renderer.

**Fix:** The shared diagnostic formatter replaces control characters before final redaction. The path regression test confirms the output contains no escape character.

## Integration review of the third correction

GSD phase 71, standard depth, automatic fixes enabled. Reviewed the Doctor changes against the approved Markdown baseline (496eba1). Checked src/mnv/cli.py, src/mnv/doctor.py, src/mnv/output.py, tests/test_cli_doctor.py and tests/test_doctor.py against ONB-002, CFG-003 and SRC-012.

One warning fixed in 0fd384e. The unread Markdown notice passed its full message to diagnostic(). A one-letter match in the advice replaced the entire message. The renderer now masks matching spans first and checks the variable text again before printing.

Re-review found no open issues. Both collision fixtures retained the provider failure and endpoint. The new offline cases retained the notice and store failure. All 54 Doctor tests passed. The dispatcher calls run_doctor once and the shared output guard stays outside the Doctor path.
