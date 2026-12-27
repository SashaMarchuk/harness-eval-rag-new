---
phase: 71-doctor
verified: 2026-12-27T04:41:05Z
status: gaps_found
score: 4/5 must-haves verified
covered_files: [
    ".planning/phases/71-doctor/71-01-PLAN.md",
    ".planning/phases/71-doctor/71-01-SUMMARY.md",
    "README.md",
    "src/mnv/cli.py",
    "src/mnv/doctor.py",
    "src/mnv/output.py",
    "tests/test_cli_doctor.py"
  ]
covered_digest: "v4:sha256:ad521d8ea86f999a5f94f7d66ef7ee7a2ec0974b1e190203af4e3ed515661633"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 5/5
  gaps_closed: []
  gaps_remaining: []
  regressions:
    - "ONB-002 plan item 4 loses status or remedy text when masking a matching line."
gaps:
  - truth: "ONB-002 plan item 4"
    status: failed
    reason: "Two synthetic fixtures replace a complete status or fix line with a marker."
    artifacts:
      - path: src/mnv/output.py
        issue: "Line masking removes the complete row at lines 14–17."
      - path: tests/test_cli_doctor.py
        issue: "The collision cases at lines 218–233 omit the affected rows from assertions."
    missing:
      - "Preserve the check name, status and fix prefix in both reproductions while protecting credentials under CFG-003."
---

# Phase 71 Doctor verification

I verified the five checks in plan 71-01 against ONB-002 (Doctor) at revision 3070b11, which added surrogate handling. The three named scenarios passed. The shared output guard failed plan item 4 in two additional cases.

## Observable truths

| Plan item | Status | Evidence |
| --- | --- | --- |
| 1 | Verified | The default configuration produced three successes and two warnings. Each warning had one fix. The CLI returned 0. |
| 2 | Verified | The CLI printed `fail configuration` followed by `fix: Correct your configuration: unknown key models.embed.typo` and returned 1. |
| 3 | Verified | The CLI printed `fail provider summarize` followed by `fix: Check the endpoint http://127.0.0.1:61081/v1, model and API key.` It returned 1. Both streams passed the synthetic credential check. |
| 4 | Failed | The helper at tests/test_cli_doctor.py:27–41 validated normal output. Two cases outside that helper lost a status or a remedy. See the reproduction below. |
| 5 | Verified | The transport counter observed three attempts for four roles in each replay. Two roles shared one endpoint and credential. The offline test rejected provider construction. The offline CLI run with the same endpoint omitted provider output and returned 0. |

## Artifacts and links

The GSD `verify.artifacts` check passed all four planned files. The CLI registers Doctor at src/mnv/cli.py:344–345 and dispatches it at lines 448–451. The config command at line 466 and Doctor at src/mnv/doctor.py:161–167 call the same validator. The provider probe at lines 120–136 sets zero retries. The tests invoke the CLI entry point. README.md:94–100 explains usage, the offline flag, remedies and exit codes.

The automated key-link check reported two unresolved paths. Python imports use dotted names. Direct inspection and a Python identity check confirmed both links. The CLI imports the same validator defined by Doctor. Doctor imports the same OpenAIProvider class defined by the provider module. Named tests exercised the calls.

## Data flow

| Source | Evidence |
| --- | --- |
| Configuration and filesystem | src/mnv/doctor.py:29–35,60–69 reads environment and path state. |
| Store | Lines 72–85 open guarded readers and query meetings. |
| Cache and MCP | Lines 88–117 select the embedder, request local files and inspect registered tools. |
| Providers | Lines 120–158 use executable lookup and client responses. |
| Output | Lines 46–53 and 161–172 pass the results to src/mnv/output.py:8–27 for final masking. |

## Behavioral spot checks

Each command used the prefix `HF_HUB_OFFLINE=1 uv run --offline pytest -q tests/test_cli_doctor.py::`.

| Test | Result |
| --- | --- |
| test_healthy_offline | 1 passed |
| test_unknown_key | 1 passed |
| test_unreachable_provider | 1 passed |
| test_one_request_per_provider | 2 passed |
| test_skip_provider_construction | 1 passed |
| test_doctor_guards_rendered_output | 4 passed. The assertions cover credential removal and two unaffected rows. |

The installed `uv run --offline mnv doctor --help` command displayed the offline option. The plan uses Python tests for probes. No shell probes were declared.

The installed CLI ran in a temporary directory with an empty model cache. `mnv ingest sample.txt --embedder hash` indexed one synthetic utterance. I ran `mnv doctor --offline` with defaults, then `mnv doctor` with the unknown key. I replaced the file with a summarize configuration and ran `mnv doctor` against a bound loopback socket with no listener. The final `mnv doctor --offline` used the same file. All four runs had empty stderr.

### Reproduction of the format gap

I used `uv run --offline python` to invoke the installed CLI in a temporary directory with the same indexed sample and summarize configuration as `configure_provider` in tests/test_cli_doctor.py. I set the test variable in memory to the first two synthetic fixture values at lines 219–220, in separate runs. Both `mnv doctor --offline` calls returned 0 with empty stderr. Neither stream contained the fixture value.

| Fixture | Observed consecutive stdout lines | Missing evidence |
| --- | --- | --- |
| First | `ok configuration`, `<redacted>`, then the data-folder fix | Data-folder status and name |
| Second | `warn data folder`, `<redacted>`, then `ok store` | Remedy beginning with `fix:` |

The guard in src/mnv/output.py:14–17 replaces each matching row in full. The plan requires a named status and adjacent remedy for this warning. The tests at lines 224–233 only check unrelated rows and confidentiality. Both cases need format assertions alongside the existing CFG-003 (Secrets) protection.

## Repository checks

| Command | Result |
| --- | --- |
| `HF_HUB_OFFLINE=1 uv run --offline pytest -q` | 2711 passed, 5 deselected, 1 expected failure in 361.49 seconds |
| `uv run --offline ruff check .` | Passed |
| `openspec validate --all --strict` | 25 passed |
| `git diff --stat 36ceb9a..HEAD` | The four planned files, shared output guard and planning records changed since the plan commit. |

## Coverage and findings

Plan 71-01 covers ONB-002 (Doctor) in the onboarding delta. The deliverables contain no unresolved debt markers or stub implementations. The format gap blocks this phase. No later phase owns it. No human checks remain.
