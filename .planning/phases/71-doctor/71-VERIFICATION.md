---
phase: 71-doctor
verified: 2026-12-27T03:19:40Z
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
covered_digest: "v4:sha256:31d2458f44efea64d6b9c8b5992ad8ceb9be9a5359d15ef290bc6245f706b57f"
behavior_unverified: 0
overrides_applied: 0
---

# Phase 71 Doctor verification

Verification covered the five checks in plan 71-01 against ONB-002 (Doctor). The roadmap lists Doctor as the goal. This run checked the code after review.

## Observable truths

| Plan item | Status | Evidence |
| --- | --- | --- |
| 1 | Verified | The default configuration produced three successes and two warnings. Each warning had one fix. The CLI returned 0. |
| 2 | Verified | The CLI printed `fail configuration` followed by `fix: Correct your configuration: unknown key models.embed.typo` and returned 1. |
| 3 | Verified | The CLI printed `fail provider summarize` followed by `fix: Check the endpoint http://127.0.0.1:61930/v1, model and API key.` It returned 1. Both streams passed the synthetic credential check. |
| 4 | Verified | The test helper at tests/test_cli_doctor.py:27–41 checked line order, each remedy, exhaustion of output and exit status. |
| 5 | Verified | The transport counter observed three attempts for four roles in each replay. Two roles shared one endpoint and credential. The offline test rejected provider construction. The offline CLI run with the same endpoint omitted provider output and returned 0. |

## Artifacts and links

The GSD artifact check passed all four files. The CLI registers Doctor at src/mnv/cli.py:366–367 and dispatches it at lines 470–473. The config command at line 488 and Doctor at src/mnv/doctor.py:154–161 call the same validator. The provider probe at lines 112–129 sets zero retries. The tests invoke the CLI entry point. README.md:94–100 explains usage, the offline flag, remedies and exit codes.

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

Each command used the prefix `uv run --offline pytest -q tests/test_cli_doctor.py::`.

| Test | Result |
| --- | --- |
| test_healthy_offline | 1 passed |
| test_unknown_key | 1 passed |
| test_unreachable_provider | 1 passed |
| test_one_request_per_provider | 2 passed |
| test_skip_provider_construction | 1 passed |

The installed `uv run --offline mnv doctor --help` command displayed the offline option. The plan uses Python tests for probes. No shell probes were declared.

The installed CLI ran in a temporary directory with an empty model cache. `mnv ingest sample.txt --embedder hash` indexed one synthetic utterance. I ran `mnv doctor --offline` with defaults, then `mnv doctor` with the unknown key. I replaced the file with a summarize configuration and ran `mnv doctor` against a bound loopback socket with no listener. The final `mnv doctor --offline` used the same file. All four runs had empty stderr.

## Repository checks

| Command | Result |
| --- | --- |
| `HF_HUB_OFFLINE=1 uv run --offline pytest -q` | 2706 passed, 5 deselected, 1 expected failure |
| `uv run --offline ruff check .` | Passed |
| `openspec validate --all --strict` | 25 passed |
| `git diff --stat 36ceb9a..HEAD` | Only the four planned files and planning records changed. |

## Coverage and findings

Plan 71-01 covers ONB-002 (Doctor) in the onboarding delta. The four deliverables contain no unresolved debt markers or stub implementations. No gaps remain.
