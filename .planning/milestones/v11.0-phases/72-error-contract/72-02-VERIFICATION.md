---
phase: 72-error-contract
verified: 2026-12-27T10:21:56Z
status: gaps_found
score: 3/4 must-haves verified
covered_files: [
    ".planning/phases/72-error-contract/72-01-PLAN.md",
    ".planning/phases/72-error-contract/72-01-SUMMARY.md",
    ".planning/phases/72-error-contract/72-02-PLAN.md",
    ".planning/phases/72-error-contract/72-02-SUMMARY.md",
    "README.md",
    "src/mnv/admin_cli.py",
    "src/mnv/cli.py",
    "src/mnv/config.py",
    "src/mnv/diagnostics.py",
    "src/mnv/index.py",
    "src/mnv/ingest.py",
    "src/mnv/openai_embeddings.py",
    "src/mnv/provider_json.py",
    "src/mnv/sources.py",
    "tests/test_cli_batches.py",
    "tests/test_cli_config.py",
    "tests/test_cli_errors.py",
    "tests/test_cli_sync.py"
]
covered_digest: "v4:sha256:b012d1868d91351519bb998327a7b062032f6b6a6cfc7ba0bd33050bceecfd10"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 2/2
  gaps_closed: []
  gaps_remaining: []
  regressions: []
gaps:
  - truth: "Plan 02, check 2 (CFG-003, ticket 225 comment 1)"
    status: failed
    reason: "Both modes replaced the fixed empty-transcript explanation with a marker."
    artifacts:
      - path: src/mnv/sources.py
        issue: "The parse reason becomes plain text at lines 79–84 and 431."
      - path: src/mnv/cli.py
        issue: "The sync handler treats the entire reason as one variable at lines 719–720."
      - path: src/mnv/upload.py
        issue: "The add handler passes the same reason as a variable at line 73."
    missing:
      - "Retain the fixed parse explanation through both handlers and exercise the collision in both modes."
---

# Phase 72 — Error contract

The missing-folder checks passed. Two other commands lost their explanation in both modes. This blocks ticket 225 under the lead's decision in comment 1.

## Evidence

| Check | Result | Evidence |
| --- | --- | --- |
| Plan 01, check 1 (ONB-003) | Verified | All 56 cases matched the approved codes, diagnostic lines and debug origins. The parser inventory matched all 24 commands. |
| Plan 01, check 2 (SRC-003, ENR-002, COL-006) | Verified | The batch tests exercised mixed results in both modes. The good sync record, saved meeting data, warnings and successful enrichment survived other failures. |
| Plan 02, check 1 (ONB-003) | Verified | Four index cases passed independently and in `test_index_collision`. The matrix and registration check passed again. |
| Plan 02, check 2 (CFG-003, comment 1) | Failed | The index, parser, collection, URL, provider and frame tests passed. The empty-file checks below lost fixed text. |

## Independent CLI checks

I used `uv run --offline --frozen python -c` with `cli.main` in a temporary directory. I selected the hash embedder and configured the answer role with a synthetic environment variable. I captured both streams and inspected every line. The following output uses `[fixed]` to show where a code constant matched the synthetic value.

- `index missing` returned 1 with empty stdout. Stderr ended with `mnv: error: not a folder: missing. [fixed] the input path and file permissions.`
- I repeated the command with a folder name equal to the configured value. The folder alone became `<redacted>`. The rest of the line and exit code matched. Each default run printed one line. Each debug run added the traceback header, four frames and exception type. No variable match appeared in those lines.
- For `sync`, I configured a folder source named `team` and added an empty `empty.txt`. For `add empty.txt`, I used an empty file in the working directory. I set the synthetic value to the last word of the explanation at `src/mnv/ingest.py:119`. Both commands returned 1 with one default line. Debug added four lines for sync and six for add. The last line in each mode matched the default line.
- Sync printed `mnv: error: source team: empty.txt: <redacted>. Check the source file and retry.` Add printed `mnv: error: cannot read empty.txt: <redacted>. Check the input path and file permissions.` The expected text at `tests/test_cli_sync.py:691` and `tests/test_cli_add.py:236` includes the full parse explanation. The same loss occurred when the first word matched. A filename collision alone masked the filename and retained the explanation. The captured streams showed no exposed variable value.

## Wiring and scope

The GSD artifact checks passed all three paths in plan 01 and both paths in plan 02. The link checker missed Python module imports. Direct inspection confirmed `tests/test_cli_errors.py:9,169` calls `cli.main`. The CLI imports and invokes `register_admin_commands` at lines 39 and 313. The call to `redact_diagnostic` at lines 159–161 reaches `config.py:511`. The README example at lines 534–542 matches the matrix.

The index path retains its template at `index.py:149`. The CLI renders it at `cli.py:219–230`. The trace helper masks paths and function names separately. In contrast, the empty-file exception reaches `parse_error_reason` as a fixed string. Sync then flattens it into a tab-separated record. Both handlers mask that whole reason as a field.

The approved matrix matched the Python syntax tree from the earlier correction at `917e865`. The original phase files and screenshots matched that revision. The approved Markdown opt-in specification (SRC-012) and phase 75 evidence matched the planning revision `92f812c`. The integration merge already contained those files. I found no unresolved debt markers or declared shell probes.

## Commands

- `uv run --offline --frozen pytest -q tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_every_registered_command_has_an_error_case` passed 57 tests.
- `uv run --offline --frozen pytest -q tests/test_cli_errors.py tests/test_cli_config.py tests/test_cli_batches.py tests/test_cli_help.py tests/test_cli_route_review.py tests/test_cli_serve.py tests/test_cli_sync.py tests/test_enrich_cli.py tests/test_build.py tests/test_config.py tests/test_mcp_config.py tests/test_openai_provider.py` passed 455 tests.
- `uv run --offline --frozen pytest -q tests/test_cli_errors.py::test_index_collision` passed four cases. `uv run --offline --frozen pytest -q tests/test_cli_add.py::test_add_file_without_utterances_is_refused` passed two cases with a temporary-directory cleanup warning.
- `uv run --offline --frozen pytest -q` passed 2,893 tests in 339.68 seconds. The default filter deselected five model tests. One test had an expected failure.
- `uv run --offline --frozen ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 25 items.
- `git diff --check 917e865 HEAD` passed. `git diff --exit-code 92f812c HEAD -- openspec .planning/phases/75-markdown-transcripts` returned 0. The original phase comparison used `git diff --exit-code 917e865 HEAD -- .planning/phases/72-error-contract ':!.planning/phases/72-error-contract/72-02-*'` and returned 0.

No human decision is pending. The lead already resolved the collision rule.
