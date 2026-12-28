---
phase: 84-measure-both-modes-set-the-default
reviewed: 2026-12-28T19:59:57Z
depth: standard
files_reviewed: 48
files_reviewed_list:
  - .github/workflows/ci.yml
  - README.md
  - bench/language_modes.py
  - bench/results/language-modes/replies.jsonl
  - bench/scale.py
  - bench/test_run.py
  - docs/audit/language-modes.json
  - docs/audit/language-modes.md
  - docs/ui-209-search.png
  - openspec/changes/translate-to-english/design.md
  - openspec/changes/translate-to-english/specs/translation/spec.md
  - src/mnv/api.py
  - src/mnv/build.py
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/doctor.py
  - src/mnv/enrich.py
  - src/mnv/find.py
  - src/mnv/http_server.py
  - src/mnv/local_translation.py
  - src/mnv/mcp_search.py
  - src/mnv/mcp_server.py
  - src/mnv/retrieval_eval.py
  - src/mnv/store.py
  - src/mnv/translation.py
  - tests/conftest.py
  - tests/test_benchmark.py
  - tests/test_build_lifecycle.py
  - tests/test_cli_doctor.py
  - tests/test_cli_find.py
  - tests/test_cli_ingest.py
  - tests/test_cli_semantic.py
  - tests/test_cli_show.py
  - tests/test_config_docs.py
  - tests/test_demo.py
  - tests/test_enrich_cli.py
  - tests/test_eval.py
  - tests/test_eval_ci.py
  - tests/test_gdrive.py
  - tests/test_http_answer.py
  - tests/test_language_modes.py
  - tests/test_question_answer.py
  - tests/test_question_mcp.py
  - tests/test_question_web.py
  - tests/test_retrieval_eval.py
  - tests/test_store.py
  - tests/test_translation_groups.py
  - tests/test_translation_ingest.py
findings:
  critical: 2
  warning: 2
  info: 0
  total: 4
  necessity: 0
status: resolved
---

# Phase 84 Code Review

## Summary

Reviewed the language mode changes from e524068 through b0818e6. The review covers store selection, translation retries, evaluation, replay, CI and the audit. Findings refer to the execution commit before review fixes.

## Narrative Findings (AI reviewer)

### CR-01: BLOCKER — Multiple collections bypass the mode check

**File:** `src/mnv/find.py:164`, `src/mnv/http_server.py:82`, `src/mnv/mcp_search.py:195`

**Issue:** Selecting a second collection clears the explicit mode. A search across an English store and a multilingual store with English configured can therefore call the provider and return results. The same request for the multilingual store alone fails. The mixed-search fixtures in `tests/test_question_web.py:170` and `tests/test_question_mcp.py:102` encode this bypass. See TRN-005 and D5.

**Fix:** Pass the requested mode to every selected store reference. Keep mixed-success tests with the setting absent. Add a multi-store mismatch test and check that no provider runs.

### CR-02: BLOCKER — Doctor reports a missing dependency as healthy

**File:** `src/mnv/doctor.py:237,333`, `tests/test_cli_doctor.py:163`

**Issue:** The missing-package branch produces an OK message. The check runs even when every effective store is multilingual. The test expects both behaviors. See TRN-006 and the lead decision in comment 10.

**Fix:** Gate the check on effective English mode across the selected stores. Emit a warning with the install hint and explain when the extra is needed. Test the exit code and the absence of package output for multilingual stores.

### WR-01: WARNING — The audit omits the milestone 14 follow-up

**File:** `docs/audit/language-modes.md:29,46`, `bench/language_modes.py:166`

**Issue:** Both runs show a loss for the 19 time questions. The report leaves out the lead's milestone 14 decision. A manual edit alone would fail the report comparison in `tests/test_language_modes.py:153`.

**Fix:** Include the time-tag sentence in the renderer and regenerate the Markdown from the recorded report.

### WR-02: WARNING — Phase progress disagrees with completed plans

**File:** `.planning/ROADMAP.md:66-74`

**Issue:** The counter shows zero completed plans despite eight checkmarks and eight summaries.

**Fix:** Under the shared planning lock, reconcile only the phase 84 count with its summaries.

## Resolution

- CR-01 fixed. CLI, web, HTTP and MCP check each selected store. Mixed searches use an unset mode. Regression tests cover explicit mismatches before translation.
- CR-02 fixed. Doctor checks the package once for English stores. Tests cover missing and installed packages, exit codes and multilingual output.
- WR-01 fixed. The renderer and recorded report identify the time tag for milestone 14.
- WR-02 fixed. The planning lock protected the update after checking eight summaries and eight completed plans.
- The web app now keeps its configuration when a store appears after startup. A regression test covers this case.
