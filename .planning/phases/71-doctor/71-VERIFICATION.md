---
phase: 71-doctor
verified: 2026-12-27T02:56:31Z
status: passed
score: 5/5 must-haves verified
covered_files: [
    ".planning/phases/71-doctor/71-01-PLAN.md",
    ".planning/phases/71-doctor/71-01-SUMMARY.md",
    "README.md",
    "src/mnv/cli.py",
    "src/mnv/doctor.py",
    "tests/test_cli_doctor.py"
  ]
covered_digest: "v4:sha256:0e84a92c4b409ba516f000977c2eea047111f0f2c92d18425011d0d035d682cd"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 71 Doctor verification

Initial verification covered the five checks in plan 71-01 against ONB-002 (Doctor). The roadmap lists Doctor as the goal.

## Observable truths

| Plan item | Status | Evidence |
| --- | --- | --- |
| 1 | Verified | The synthetic indexed folder produced four successes and one warning. The CLI returned 0. |
| 2 | Verified | The configuration failure named the unknown key and returned 1. |
| 3 | Verified | The simulated refusal produced a failure with the loopback URL. The synthetic credential was absent from both streams. |
| 4 | Verified | The test helper at tests/test_cli_doctor.py:27–41 checked line order, each remedy, exhaustion of output and exit status. |
| 5 | Verified | The transport counter observed three attempts for four roles in each replay. The offline run omitted provider output. |

## Artifacts and links

The GSD artifact check passed all four files. The CLI registers Doctor at src/mnv/cli.py:366–367 and dispatches it at lines 470–473. The command uses the shared validator at src/mnv/doctor.py:26–32 and the provider client at lines 112–129. The tests invoke the CLI entry point. README.md:94–100 includes usage and examples.

The automated key-link check reported two unresolved paths. Python imports use dotted names. Direct inspection and a Python identity check confirmed both links. The CLI imports the same validator defined by Doctor. Doctor imports the same OpenAIProvider class defined by the provider module. Named tests exercised the calls.

## Data flow

| Source | Evidence |
| --- | --- |
| Configuration and filesystem | src/mnv/doctor.py:26–32,52–62 reads environment and path state. |
| Store | Lines 64–78 open guarded readers and query meetings. |
| Cache and MCP | Lines 81–109 select the embedder, request local files and inspect registered tools. |
| Providers | Lines 112–151 use executable lookup and client responses. |
| Output | Lines 40–49,154–165 render the results with redaction. |

## Behavioral spot checks

Each command used the prefix `uv run pytest -q tests/test_cli_doctor.py::`.

| Test | Result |
| --- | --- |
| test_healthy_offline | 1 passed |
| test_unknown_key | 1 passed |
| test_unreachable_provider | 1 passed |
| test_one_request_per_provider | 2 passed |
| test_skip_provider_construction | 1 passed |

The installed `uv run mnv doctor --help` command displayed the offline option. The plan uses Python tests for probes. No shell probes were declared.

## Coverage and findings

Plan 71-01 covers ONB-002 (Doctor) in the onboarding delta. The four deliverables contain no unresolved debt markers or stub implementations. No gaps remain.
