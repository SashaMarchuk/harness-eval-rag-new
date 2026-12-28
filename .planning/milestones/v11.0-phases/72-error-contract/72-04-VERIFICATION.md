---
phase: 72-error-contract
verified: 2026-12-27T11:06:49Z
status: gaps_found
score: 3/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md","README.md","src/mnv/admin_cli.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/docx_text.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/providers.py","src/mnv/routing.py","src/mnv/sources.py","src/mnv/upload.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_sync.py"]
covered_digest: "v4:sha256:18ce69d830ae9f6aa477d3be03c788250ddb4ba794984ff2bd2d2bec41ac39cc"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed: ["Malformed Whisper JSON in add and sync"]
  gaps_remaining: ["Provider explanation lost during classification"]
  regressions: []
gaps:
  - truth: "Plan 02 check 2 (ONB-003, CFG-003, ticket 225 comment 1)"
    status: failed
    reason: "The classify provider explanation disappears in route --dry-run in both modes."
    artifacts:
      - path: src/mnv/routing.py
        issue: "Lines 102–104 convert a structured provider exception to one variable string."
    missing:
      - "Preserve the fixed provider text when filtering the first line and cover both modes."
---

# Phase 72 — Error contract

The missing-folder and reader checks passed. Classification still hides a fixed provider explanation. The lead resolved the rule in ticket 225 comment 1. No human decision is pending.

## Evidence

| Check | Result | Evidence |
| --- | --- | --- |
| Plan 01 check 1 (ONB-003) | Verified | All 56 table cases passed. The parser inventory covered every registered command. |
| Plan 01 check 2 (SRC-003, COL-006, ENR-002) | Verified | All 12 batch cases passed. The tests checked warnings, output, retained records and successful work. |
| Plan 02 check 1 (ONB-003) | Verified | Four index cases passed. The separate CLI probe confirmed both modes and the exit code. |
| Plan 02 check 2 (CFG-003, ticket 225 comment 1) | Failed | All 24 reader cases passed. Both routing modes lost the fixed provider explanation. |

## Independent CLI checks

I ran `uv run --offline python -I -c` with `mnv.cli.main`, an empty environment, the hash embedder and temporary files. I captured both streams. I checked each line, including the traceback frame paths and function names.

I set `MNV_MODELS__ANSWER__API_KEY_ENV=TEST_KEY`. Seven synthetic values matched the repair text, error kind, prefix, reader explanation or frame names. I ran three cases in both modes for each value. All 42 returned 1 with empty stdout. Default printed one stderr line. Debug added the traceback header, frames and exception type. The variable fields contained no configured value.

With the synthetic value `Check`, `index missing` and `index Check` produced these respective lines in both modes.

```text
mnv: error: not a folder: missing. Check the input path and file permissions.
mnv: error: not a folder: <redacted>. Check the input path and file permissions.
```

For `add probe.json --format whisper`, I wrote a single opening brace. Both modes kept the exact explanation when it matched the synthetic value.

```text
mnv: error: cannot read probe.json: cannot read the file as Whisper JSON. Check the input path and file permissions.
```

### Blocking probe

I configured a folder source, a collection with a description and an OpenAI classify role with `api_key_env: TEST_KEY` and zero retries. I wrote `Anna: hello` to `src/meeting.txt`, ran `sync` and replaced `OpenAIProvider._send` with a local stub returning `(None, False)`. I ran `route --dry-run` with and without `--debug`. Both returned 1. With an unrelated synthetic value, both printed this diagnostic.

```text
mnv: error: meeting: classify failed: classify chat/completions: request failed. Check the meeting and configuration.
```

With `TEST_KEY=request`, both printed the following line. The matching word came from the fixed template in `providers.py:187`. The stub supplied no provider message.

```text
mnv: error: meeting: classify failed: <redacted>. Check the meeting and configuration.
```

Stdout reported a held meeting with a redacted reason. Debug added the handling point, traceback header, one frame and `RuntimeError`. No variable field exposed the synthetic value. The failure is the missing explanation.

## Wiring and scope

GSD verified all five artifact entries. Its link checker missed Python module imports. Direct inspection confirmed `test_cli_errors.py:9,169` calls `cli.main`. The CLI imports and calls `register_admin_commands` at lines 39 and 313. Lines 49 and 159–161 connect to `config.py:511`. The README example at line 539 matches the first row.

`index.py:149` passes a template and folder to the CLI. The reader now preserves its template through `ingest.py:906` and `sources.py:88–89`. The CLI renders fields at line 226. The trace helper masks frame paths and names individually. In routing, line 102 flattens the provider template before line 104 wraps it as a field. The CLI then masks the whole field.

I found no unresolved debt markers or declared shell probes. No later phase covers this gap. The earlier evidence and approved Markdown specification survived integration.

### Decision coverage

The GSD decision checker could not parse the context format. I checked all three decisions manually. The batch tests cover individual failures and preserved work. The index and routing probes cover original frames and the labeled handling point. The parser inventory test checks every registered command.

### Test quality audit

| Test file | Linked requirements | Active | Skipped | Circular | Assertion level | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| tests/test_cli_errors.py | ONB-003, CFG-003 | Yes | 0 | 0 | Literal output, status and trace fields | Verified for tested paths |
| tests/test_cli_batches.py | ONB-003, SRC-003, COL-006, ENR-002 | Yes | 0 | 0 | Output and persisted results | Verified |
| tests/test_cli_config.py | CFG-003 | Yes | 0 | 0 | Exact output and synthetic values | Verified for tested paths |

No disabled tests or circular expectations surfaced. The provider test at `test_cli_errors.py:255` exercises a direct index failure. The routing probe exposed a gap in coverage.

### Advisory findings

None.

## Commands

- `uv run --offline pytest -q tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_parse_collision tests/test_cli_errors.py::test_every_registered_command_has_an_error_case tests/test_cli_batches.py` passed 97 cases.
- `uv run --offline pytest -q tests/test_cli*.py tests/test*config*.py tests/test_command_provider.py tests/test_console_script.py` passed 939 tests.
- `uv run --offline pytest -q` with the six named tests in `tests/test_cli_errors.py` passed 34 cases. I selected `test_provider_explanation_collision`, `test_provider_message_collision`, `test_trace_fields`, `test_diagnostic_fields`, `test_empty_transcript_collision` and `test_control_character_in_filename`.
- `env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q` passed 2,921 tests in 318.42 seconds. The default filter deselected five model tests. One test had an expected failure.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 25 items.
- `git diff --check 3fb8809 HEAD` passed. Python `ast.dump` matched all 28 rows in `ERRORS` against `git show 917e865:tests/test_cli_errors.py`.
- `git diff --exit-code 92f812c HEAD -- openspec .planning/phases/75-markdown-transcripts` returned zero for the approved Markdown opt-in specification (SRC-012).
- `git diff --exit-code ec9795f HEAD -- .planning/phases/72-error-contract openspec` returned zero for the previous evidence and specifications.
- `git diff --exit-code 917e865 HEAD -- .planning/phases/72-error-contract ':!.planning/phases/72-error-contract/72-02-*' ':!.planning/phases/72-error-contract/72-03-*'` returned zero for the original evidence and screenshots.
