---
phase: 72-error-contract
reviewed: 2026-12-27T20:39:04.983Z
depth: standard
files_reviewed: 60
files_reviewed_list:
  - src/mnv/admin_cli.py
  - src/mnv/build.py
  - src/mnv/catalog.py
  - src/mnv/catalog_keys.py
  - src/mnv/cli.py
  - src/mnv/command_provider.py
  - src/mnv/config.py
  - src/mnv/diagnostics.py
  - src/mnv/docx_text.py
  - src/mnv/embeddings.py
  - src/mnv/enrich.py
  - src/mnv/enrich_store.py
  - src/mnv/eval.py
  - src/mnv/find.py
  - src/mnv/gdrive.py
  - src/mnv/help_cli.py
  - src/mnv/index.py
  - src/mnv/ingest.py
  - src/mnv/manifest.py
  - src/mnv/markdown.py
  - src/mnv/mcp_config.py
  - src/mnv/mcp_server.py
  - src/mnv/openai_embeddings.py
  - src/mnv/provider_json.py
  - src/mnv/providers.py
  - src/mnv/retrieval_eval.py
  - src/mnv/review.py
  - src/mnv/role_chat.py
  - src/mnv/routing.py
  - src/mnv/search.py
  - src/mnv/semantic.py
  - src/mnv/show.py
  - src/mnv/sources.py
  - src/mnv/store.py
  - src/mnv/summary_eval.py
  - src/mnv/upload.py
  - tests/test_build_concurrency.py
  - tests/test_build_lifecycle.py
  - tests/test_cli_add.py
  - tests/test_cli_batches.py
  - tests/test_cli_config.py
  - tests/test_cli_errors.py
  - tests/test_cli_find.py
  - tests/test_cli_index.py
  - tests/test_cli_ingest.py
  - tests/test_cli_route_review.py
  - tests/test_cli_search.py
  - tests/test_cli_semantic.py
  - tests/test_cli_serve.py
  - tests/test_cli_show.py
  - tests/test_cli_sync.py
  - tests/test_collections_config.py
  - tests/test_console_script.py
  - tests/test_duplicates.py
  - tests/test_enrich_publication.py
  - tests/test_eval.py
  - tests/test_gdrive.py
  - tests/test_retrieval_compare.py
  - tests/test_routing.py
  - tests/test_sources_config.py
findings:
  critical: 0
  warning: 0
  info: 0
  total: 0
  necessity: 0
status: clean
---

# Phase 72 code review

## Ticket 227 (mixed diagnostic matches)

Reviewed the four changed files in b048815 against ONB-003 and CFG-003. The nested Drive explanation and installation command stay fixed. The selected provider preset is a variable. The 28 approved rows match the handoff.

### CR-03 — Replacement text formed a second credential (fixed)

The renderer in src/mnv/cli.py replaced a field once. A synthetic credential spanning the source label and the first replacement marker appeared in both modes. Both regression cases failed before the fix. The shared renderer in src/mnv/diagnostics.py now checks each replacement against the full line. It advances through the available markers and can omit the field.

### CR-04 — Traceback labels joined unmasked filenames (fixed)

The trace formatter checked the filename alone. A match starting in the file label and ending in the filename escaped the check. Both CLI and client configuration traces now use the same boundary check. The debug regression exercises the CLI with a synthetic filename.

The re-review checked nested fields, marker exhaustion and fixed-only matches. No open findings remain.

## Review of the parser and provider follow-up

I compared the diagnostic changes since the verified handoff with ONB-003 and CFG-003. The GSD scope resolver used the phase range because task commit rows were missing. I used the phase 72 source and test list and checked the later parser and provider changes against it. The Drive setup exception retains its template through the source wrapper. The download path keeps the external reason in a variable field.

## Resolved findings

### CR-02: A fixed collection label hides the unknown key

**File:** `src/mnv/config.py:553-560,666`

**Issue:** With a synthetic credential of `collections` and `collections: {team: {typo: true}}`, both CLI modes returned 1 and printed `unknown key <redacted>`. The parent has a field for the collection name. This makes the fixed prefix length zero and hides the whole path. The matching schema label has 11 characters.

**Fixed:** The path check counts the fixed prefix before the first field. Four collection and source cases failed before the fix. Both modes now preserve the fixed labels and mask credentials crossing into a variable field.

### WR-02: Provider tests substitute the operation under review

**File:** `tests/test_cli_errors.py:1007-1032,1128-1140`

**Issue:** The matrix uses a chat operation for configuration failures and constructs the final validation exception directly. I changed the operation label to a variable in memory for configuration and nested validation failures. All 40 selected provider cases passed. The test missed both regressions.

**Fixed:** The matrix now uses the original operation labels. Nested validation goes through the chat and command wrappers. Treating the operation as a variable in memory failed all four new label checks. The real implementation passed.

The re-review also checked invalid UTF-8, rejected parser inputs containing the synthetic credential and debug traces with at least one frame. The 733 focused checks passed. All 28 approved rows matched the handoff and the approved table by Python syntax tree comparison.

I declined changes to the abbreviated root flag `--deb` on early parser failures. The phase covers the explicit `--debug` flag. Both explicit modes passed the parser probes.

## Ticket 227 (Drive diagnostic)

I reviewed the changes from the classification baseline through the staging fix and checked the earlier review against the current implementation. I traced the fixed text and variable fields through the CLI, batch handlers, configuration and provider wrappers against ONB-003 and CFG-003. The missing Drive package and staging cases retained the explanation and repair in both modes. The 28 approved rows matched the handoff and the approved table by Python syntax tree comparison.

### WR-01 — Drive download errors bypassed stdout cleanup (fixed)

In `src/mnv/sources.py:69`, the structured error used the original detail after computing a cleaned version. A simulated transport failure containing an escape character reached stdout in both modes. The CLI cleaned stderr separately.

The fix in `src/mnv/gdrive.py:55` applies the existing control-character filter when the client error becomes a reason. This preserves the nested diagnostic and field masking. The new case in `tests/test_cli_errors.py` exercises the actual download wrapper with a fake service. Both runs failed before the fix and passed after it. The case checks both streams, the repair and exit status 1.

The automatic re-review found no open issues. All 933 focused tests passed. The earlier review of the provider cases and trace assertions is in `72-03-REVIEW.md`.

## Earlier review

## Summary

Reviewed the integration in 6f2b3c2 against ONB-003. The second pass
confirmed all three fixes. All 96 CLI error tests passed, including
28 table rows in both modes. The original messages remain intact.

## Narrative Findings (AI reviewer)

## Resolved findings

### CR-01: Filesystem failures escape the client configuration handler

**File:** `src/mnv/cli.py:553-558`, `src/mnv/mcp_config.py:44-46`

**Issue:** A config filename longer than the filesystem limit raises
OSError during the file check. The handler catches only ValueError and
runs outside the main exception boundary. The traceback exposes the path.

**Fixed:** The handler catches OSError and uses a fixed message. The new
table row checks the exit code, message and path privacy in both modes.

### WR-03: Demo error handling bypasses the parsed debug setting

**File:** `src/mnv/cli.py:476-482,510-528`

**Issue:** The demo branch returns before restoring the parsed flag.
The accepted abbreviation in `mnv --deb demo --bad` loses the trace.
The rejected option in `mnv demo --debug` enables it.

**Fixed:** The CLI applies the parsed global flag before reporting demo
errors. Tests cover both placements, nested client options and the option
terminator.

### WR-04: Store paths can trigger unrelated configuration advice

**File:** `src/mnv/cli.py:512-520`

**Issue:** `mnv mcp --store config --index-dir x` reports client setup
instructions because the token scan sees the store name as a subcommand.

**Fixed:** The CLI checks the parsed command or adjacent command tokens.
The new table row checks the store conflict and both output modes.

## Earlier review

The review used the commit range from the phase plan through 4e29c66
to include the latest fixes. The range includes
the short help integration. Reviewed the CLI, help module, README and
25 test files, including the configuration changes in 4e29c66.
Checked ONB-003 against parser registration, error handling, batch output,
credential redaction and listener startup.

### WR-01 — Debug mode disagreed with the parser (fixed)

In `src/mnv/cli.py` at lines 454–457, the raw token scan ignores accepted
abbreviations and treats a rejected subcommand argument as a global flag.
`mnv --deb serve --port 65536` omits the trace. `mnv serve --debug --port 65536`
prints one despite rejecting the flag. Use the parsed global setting on both
the usage and dispatch paths. Test both placements.

The first regression run failed on the missing trace. The CLI now uses
the parsed global flag when a command is known and after successful parsing.
The early scan still covers root failures before argparse reaches the flag.
The repeat review checked all three paths in `test_debug_uses_global_parser_options`.
Both diagnostic suites passed with 74 tests in the earlier review.

### WR-02 — Missing port reported as a range error (fixed)

In `src/mnv/cli.py:523–527`, the broad match for `argument --port:`
also caught a missing value. Running `mnv --config absent.yaml serve --port`
reported a range error even though no number was supplied.

The fix matches the missing-value diagnostic first and keeps the range
message for invalid numbers. Both branches use fixed text to protect
arguments when the configuration cannot be read. The new case in
`tests/test_cli_errors.py:303–309` checks both modes. The command now
reports that the port needs a value and identifies the configuration
problem. The focused re-review passed all 10 tests. No findings remain open.
