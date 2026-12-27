---
phase: 72-error-contract
verified: 2026-12-27T10:41:42.129Z
status: gaps_found
score: 3/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md","README.md","src/mnv/admin_cli.py","src/mnv/cli.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/mcp_config.py","src/mnv/sources.py","src/mnv/upload.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_sync.py"]
covered_digest: "v4:sha256:c0096a44ed06163b4e9d0e44a53dadd42c08ebb1a184c2d94a7840e7b2a2384c"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed: ["Empty transcript explanation in add and sync"]
  gaps_remaining: ["Fixed parse explanation lost for malformed Whisper JSON"]
  regressions: []
gaps:
  - truth: "Plan 02 check 2 (CFG-003, ONB-003, ticket 225 comment 1)"
    status: failed
    reason: "Both modes replace the fixed Whisper explanation with a marker."
    artifacts:
      - path: src/mnv/ingest.py
        issue: "Line 905 raises a plain ValueError."
      - path: src/mnv/sources.py
        issue: "Line 90 flattens the reason before upload.py:73 treats it as a field."
    missing:
      - "Preserve the fixed reader explanation and test both modes."
---

# Phase 72 — Error contract

The missing-folder collision passed. The malformed Whisper input failed in both modes. The lead resolved the rule in ticket 225 comment 1. No human decision is pending.

## Evidence

| Check | Result | Evidence |
| --- | --- | --- |
| Plan 01, check 1 (ONB-003) | Verified | All 28 rows matched the earlier Python syntax tree. Both modes passed all 56 cases. The parser registration test passed. |
| Plan 01, check 2 (SRC-003, COL-006, ENR-002) | Verified | The batch tests checked each error, separate warnings, retained records and successful output. |
| Plan 02, check 1 (ONB-003) | Verified | The four index cases passed in the regression test and a separate CLI probe. |
| Plan 02, check 2 (CFG-003, comment 1) | Failed | Four empty transcript cases passed. A different fixed reader message still disappears. |

## Independent CLI probe

I ran `uv run --offline python -I -c` with `mnv.cli.main` in a temporary directory. I cleared the environment, selected the hash embedder and set `MNV_MODELS__ANSWER__API_KEY_ENV=TEST_KEY`. I captured both streams and checked every line. Each run returned 1 with empty stdout. Default stderr had one line. Debug added the traceback header, four frames and exception type. I found no synthetic value in those six lines.

For `index missing`, the synthetic value matched the fixed word `Check`. The final line in both modes was

```text
mnv: error: not a folder: missing. Check the input path and file permissions.
```

I then supplied the same value as the folder name. Both modes printed

```text
mnv: error: not a folder: <redacted>. Check the input path and file permissions.
```

For `add probe.json --format whisper`, I wrote a single opening brace to the file. With an unrelated synthetic value, both modes printed

```text
mnv: error: cannot read probe.json: cannot read the file as Whisper JSON. Check the input path and file permissions.
```

I set the synthetic value to the exact fixed explanation at `ingest.py:905`. The filename and next step survived. Both modes printed

```text
mnv: error: cannot read probe.json: <redacted>. Check the input path and file permissions.
```

## Wiring and scope

GSD verified all five artifact entries. Its link checker missed Python module imports. Direct inspection confirmed the calls from `test_cli_errors.py:9,169` to `cli.main`, from `cli.py:39,313` to `register_admin_commands`, and from `cli.py:159–161` to `config.py:511`. The README example matches the first row.

The index template survives to `cli.py:226`. The trace helper masks paths and names individually. The empty transcript now retains its template through `sources.py:88–89` and the sync handler. For malformed Whisper input, `sources.py:90` returns plain text. The nested field in `upload.py:73` therefore loses the entire reason during rendering.

The decision parser could not parse the context format. I checked the three decisions directly against the batch, trace and inventory tests. I found no disabled tests, circular expected values, unresolved debt markers or declared shell probes. No later phase covers this gap.

## Commands

- `uv run --offline pytest -q tests/test_cli_errors.py::test_error_table` passed 56 cases.
- `uv run --offline pytest -q tests/test_cli_batches.py tests/test_cli_errors.py::test_every_registered_command_has_an_error_case` passed 13 cases.
- `uv run --offline pytest -q tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_empty_transcript_collision` passed eight cases.
- `uv run --offline pytest -q tests/test_cli*.py tests/test*config*.py tests/test_command_provider.py tests/test_console_script.py` passed 915 tests.
- `uv run --offline pytest -q` passed 2,897 tests in 330.08 seconds. The default filter deselected five model tests. One test had an expected failure.
- `uv run --offline ruff check .` passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` passed all 25 items.
- `git diff --check 917e865 HEAD` passed. I compared the `ERRORS` assignments with Python `ast.dump` against `git show 917e865:tests/test_cli_errors.py`. All 28 rows matched.
- `git diff --exit-code 92f812c HEAD -- openspec .planning/phases/75-markdown-transcripts` returned zero. The approved Markdown opt-in specification (SRC-012) survived integration.
- `git diff --exit-code 917e865 HEAD -- .planning/phases/72-error-contract ':!.planning/phases/72-error-contract/72-02-*'` returned zero. The original evidence and screenshots matched.
- `git diff --exit-code c071245 HEAD -- .planning/phases/72-error-contract openspec` returned zero. The previous verification remained intact.
