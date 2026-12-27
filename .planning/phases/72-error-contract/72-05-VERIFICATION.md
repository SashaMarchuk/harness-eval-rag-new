---
phase: 72-error-contract
verified: 2026-12-27T11:28:13Z
status: gaps_found
score: 3/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/providers/spec.md","src/mnv/admin_cli.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/docx_text.py","src/mnv/gdrive.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/providers.py","src/mnv/routing.py","src/mnv/sources.py","src/mnv/upload.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_sync.py","tests/test_gdrive.py"]
covered_digest: "v4:sha256:0f6748b94d5eba261e19d27cb897ca5866fab6b79f155b9c6a18d9afb7796301"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed: ["Classification provider explanation in both modes"]
  gaps_remaining: ["Drive setup explanation in both modes"]
  regressions: []
gaps:
  - truth: "Plan 02 check 2 (ONB-003, CFG-003, ticket 225 comment 1)"
    status: failed
    reason: "A matching synthetic value hides the fixed Drive setup explanation and installation command."
    artifacts:
      - path: src/mnv/gdrive.py
        issue: "Line 82 raises a plain string."
      - path: src/mnv/sources.py
        issue: "Line 480 passes the entire exception as one field."
    missing:
      - "Preserve the fixed Drive setup text and cover the collision in both modes."
---

# Phase 72 — Error contract

The prior routing gap closed. The Drive setup check failed in both modes. The lead's decision in ticket 225 comment 1 resolves the expected result.

| Check | Result | Evidence |
| --- | --- | --- |
| Plan 01 check 1 (ONB-003) | Verified | All 56 table runs passed. The parser inventory passed. The README example matches the first row. |
| Plan 01 check 2 (SRC-003, COL-006, ENR-002) | Verified | All 12 batch cases passed. They checked continued work, separate warnings and failure counts. |
| Plan 02 check 1 (ONB-003) | Verified | All four index cases passed. Both modes returned 1 with empty stdout and the approved stderr line. |
| Plan 02 check 2 (ONB-003, CFG-003) | Failed | The reader, routing, provider and trace tests passed. The independent Drive probe lost fixed text. |

## Independent checks

I ran `uv run --offline python -I -c` with `mnv.cli.main`, a temporary directory, an empty environment and the hash embedder. I captured both streams for each invocation.

For `index`, I set `MNV_MODELS__ANSWER__API_KEY_ENV=TEST_KEY` and used the synthetic value `Check`. The arguments `missing` and `Check` produced these respective lines in both modes.

```text
mnv: error: not a folder: missing. Check the input path and file permissions.
mnv: error: not a folder: <redacted>. Check the input path and file permissions.
```

The paired regression tests checked all four debug frames, the header and the exception type. The default output contained exactly one line.

For `route --dry-run`, the test at `tests/test_cli_errors.py:265` used a local provider stub. Both modes retained the fixed phrase `request failed` and masked the matching meeting name. The test checked stdout and every additional stderr line. The reader tests at lines 336 and 369 passed for add and sync.

### Blocking probe

I wrote this temporary configuration and set `sys.modules["google.auth.exceptions"] = None` to simulate a missing optional package. The probe made no network calls.

```yaml
sources: {team: {type: gdrive, folder_ids: [root1], credentials_env: TEST_KEY}}
```

I ran `sync` and `--debug sync` with two synthetic values. All four calls returned 1 with empty stdout. Default printed one line. Debug added the handling point, traceback header, one frame and `RuntimeError`. I checked each extra line for the synthetic value.

With `TEST_KEY=probe`, both modes printed the expected line.

```text
mnv: error: source team: needs the gdrive extra (uv sync --extra gdrive). Check the source settings and access.
```

With `TEST_KEY=gdrive`, both modes printed this line.

```text
mnv: error: source team: <redacted>. Check the source settings and access.
```

Both occurrences of the matching word came from the literal in `gdrive.py:82`. The import failed before the credentials path was read. The exception entered `sources.py:480` as a field. `diagnostics.py` converted it to a string and `cli.py:226` masked the whole field. The existing test at `tests/test_gdrive.py:718` passed without this collision.

## Wiring and scope

Both GSD artifact checks passed all five entries. The link checker missed Python imports. Direct inspection confirmed `tests/test_cli_errors.py:9,169` calls `cli.main`. The CLI uses `register_admin_commands` at lines 39 and 313, and `redact_diagnostic` at lines 49 and 159–161. The latter resolves to `config.py:511`.

The index producer at `index.py:154` passes the path as a separate field. The routing branch at `routing.py:102–108` preserves the nested diagnostic from `providers.py:187`. The CLI renders it through `diagnostics.py`. The Drive branch above still flattens fixed text. The scan found no unresolved debt markers in the inspected files.

The 28 entries in `ERRORS` matched the baseline Python syntax tree. The approved Markdown change entered through the integrated branch. The source specification matched the approved revision. The earlier reports and screenshots matched their original blobs.

## Commands

- `uv run --offline pytest -q tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_every_registered_command_has_an_error_case tests/test_cli_errors.py::test_route_provider_collision tests/test_cli_batches.py` passed 75 cases.
- `uv run --offline pytest -q tests/test_cli*.py tests/test*config*.py tests/test_command_provider.py tests/test_console_script.py` passed 945 cases.
- `uv run --offline pytest -q` passed 59 cases selected by node ID. I ran `test_parse_collision`, `test_empty_transcript_collision`, `test_provider_explanation_collision`, `test_provider_message_collision`, `test_trace_fields`, `test_diagnostic_fields`, `test_control_character_in_filename` and `test_drive_without_extra_is_one_error_line`.
- `env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q` passed 2,953 tests in 342.58 seconds. The default selection excluded five model tests. One test had an expected failure.
- `uv run --offline ruff check .` passed.
- `openspec validate --all --strict` passed all 25 items.
- `git diff --check 3fb8809 HEAD` passed. Python `ast.dump` matched the 28 rows against `git show 917e865:tests/test_cli_errors.py`.
- `git diff --exit-code f22d9a5 HEAD -- openspec` returned zero for the approved specification including SRC-012.
- `git diff --exit-code 487c0bb HEAD -- .planning/phases/72-error-contract` returned zero for the preceding evidence.
- `git diff --exit-code 917e865 HEAD -- .planning/phases/72-error-contract ':!.planning/phases/72-error-contract/72-02-*' ':!.planning/phases/72-error-contract/72-03-*' ':!.planning/phases/72-error-contract/72-04-*'` returned zero for the original evidence and screenshots.

No human decision is pending. No unevidenced advisory findings.

_Verifier: gsd-verifier_
