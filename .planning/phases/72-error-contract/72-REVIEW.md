---
phase: 72-error-contract
depth: standard
reviewed: 2026-12-27T07:28:54Z
files_reviewed: 5
files_reviewed_list:
  - README.md
  - src/mnv/cli.py
  - src/mnv/help_cli.py
  - src/mnv/mcp_config.py
  - tests/test_cli_errors.py
findings:
  necessity: 0
  critical: 0
  warning: 0
  info: 0
  total: 0
status: clean
---

# Phase 72 code review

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
