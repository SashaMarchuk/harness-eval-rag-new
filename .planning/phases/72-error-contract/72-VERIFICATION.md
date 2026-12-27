---
phase: 72-error-contract
verified: 2026-12-27T08:19:59Z
status: passed
score: 2/2 must-haves verified
covered_files: [
    ".planning/phases/72-error-contract/72-01-PLAN.md",
    ".planning/phases/72-error-contract/72-01-SUMMARY.md",
    "README.md",
    "src/mnv/admin_cli.py",
    "src/mnv/cli.py",
    "src/mnv/demo.py",
    "src/mnv/demo_data/Design review.txt",
    "src/mnv/demo_data/Launch review.txt",
    "src/mnv/demo_data/README.md",
    "src/mnv/demo_data/Support sync.vtt",
    "src/mnv/help_cli.py",
    "src/mnv/mcp_config.py",
    "tests/test_build_concurrency.py",
    "tests/test_build_lifecycle.py",
    "tests/test_cli_add.py",
    "tests/test_cli_batches.py",
    "tests/test_cli_config.py",
    "tests/test_cli_errors.py",
    "tests/test_cli_find.py",
    "tests/test_cli_help.py",
    "tests/test_cli_index.py",
    "tests/test_cli_ingest.py",
    "tests/test_cli_route_review.py",
    "tests/test_cli_search.py",
    "tests/test_cli_semantic.py",
    "tests/test_cli_serve.py",
    "tests/test_cli_show.py",
    "tests/test_cli_sync.py",
    "tests/test_collections_config.py",
    "tests/test_console_script.py",
    "tests/test_demo.py",
    "tests/test_duplicates.py",
    "tests/test_enrich_publication.py",
    "tests/test_eval.py",
    "tests/test_gdrive.py",
    "tests/test_mcp_config.py",
    "tests/test_retrieval_compare.py",
    "tests/test_routing.py",
    "tests/test_sources_config.py"
  ]
covered_digest: "v4:sha256:5bb0175118eb5b833b2412f2840fc353b0dbd4edb9b7b1ce3ef10705a8786674"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: human_needed
  previous_score: 2/2
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 72 — Error contract

I verified plan 72-01 at `406f53f` (previous verification). The roadmap and requirements index link this phase to ONB-003 (command errors). Both automated checks passed. The operator approved the complete table.

## Evidence

| Check | Result | Evidence |
| --- | --- | --- |
| ONB-003, Error table | VERIFIED | `tests/test_cli_errors.py:11–150` contains 28 rows for 24 commands. The parser comparison checks the entire registration set, including hidden commands. The cases include missing.txt, blocked.txt with a simulated permission failure, port 65536, collection nope and absent stores. Lines 161–199 check each exit code (1 or 2), empty stdout and exact stderr with its newline. All 28 default runs excluded Traceback. |
| ONB-003, Debug | VERIFIED | All 28 debug runs matched the expected diagnostic once, the traceback header and the named source file. Lines 202–213 and 394–426 cover flag placement, the option terminator and invalid client options. The synthetic credential marker stayed out of both modes. The separate collision case at lines 359–366 verified the frames and exception type when the header itself required redaction. |
| SRC-003 (sync), ENR-002 (enrichment), COL-006 (collections) | VERIFIED | The 12 cases in `tests/test_cli_batches.py:17–105` compared individual failures and warnings across both modes. They checked the surviving sync row, saved collection and routing data, and the successful enrichment. |
| README | VERIFIED | `README.md:518–528` describes both modes, flag placement and batch reporting. Both port examples returned 2, matched the documented line and left stdout empty. Only the debug example printed a traceback. |
| Design D3 and D4 | VERIFIED | The diff from the previous review shows four rows appended after help. The new command code lives in `demo.py` and `mcp_config.py` with integration in `cli.py`. The source diff from the phase plan lists those modules, bundled demo data, `help_cli.py` and `cli.py`. The matrix fixture uses temporary data and the hash embedder. |

## Artifacts and wiring

The GSD artifact check passed all three paths. The key link checker reported both targets as missing. Python imports use module names. Direct inspection confirmed both calls. `src/mnv/cli.py:40,291` imports and invokes `register_admin_commands`. `tests/test_cli_errors.py:8,168` imports the module and calls `cli.main`. The parser inventory test exercises those registrations.

The CLI routes parser failures through `_main` at lines 486–553 and dispatch failures at lines 569–583. Lines 170–209 walk exception frames, clean the diagnostic and write stderr. The client path at lines 522–529 and 558–566 calls `mcp_config.report_error`, which prints fixed text and debug frames at `src/mnv/mcp_config.py:63–70`. The source and test scan found no unresolved debt markers. The phase declares no shell probes or deferred checks.

## Commands

- `uv run --offline pytest -q tests/test_cli_errors.py tests/test_cli_batches.py tests/test_cli_help.py` passed 114 tests in 3.50 seconds. The two-mode matrix contributed 56 cases. All six help tests passed.
- `uv run --offline mnv serve --port 65536` and `uv run --offline mnv --debug serve --port 65536` matched the README. A subprocess check confirmed status 2 and traceback counts of zero and one.
- `uv run --offline pytest -q` passed 2,823 tests in 328.15 seconds. The default filter deselected five model tests. One test had an expected failure.
- `uv run --offline ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 25 items.
- `git diff --check 31476b8 HEAD -- src tests README.md` passed.

## Human review

SashaMarchuk approved the first 23 messages in ticket 167 (command errors), comment 10. Comment 19 approved all 24 through the help row at `09eb14e` (prior wording review). `git diff 09eb14e HEAD -- tests/test_cli_errors.py` shows the original rows intact. The six help tests also remain unchanged.

In comment 27, SashaMarchuk approved all 28 messages, including the four appended cases. Both `git diff --exit-code e96f6b1 -- tests/test_cli_errors.py` and `git diff --exit-code 406f53f -- tests/test_cli_errors.py` returned zero with empty diffs. The reviewed table matches this run byte for byte.

## Gaps

None.
