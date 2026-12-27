---
phase: 71-doctor
verified: 2026-12-27T05:10:53Z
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
covered_digest: "v4:sha256:7458b3ef8cbe8b6569c18039e0e462dbaa6f763fc06a7ca2fd81fca9c6d53610"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 4/5
  gaps_closed: []
  gaps_remaining:
    - "ONB-002 plan item 4 loses status or remedy text on credential overlap."
  regressions: []
gaps:
  - truth: "ONB-002 plan item 4"
    status: failed
    reason: "The shared guard masks a full row when both descriptions collide with a configured value."
    artifacts:
      - path: src/mnv/doctor.py
        issue: "Lines 46–77 try two descriptions. Both data-folder labels use the same first word."
      - path: src/mnv/output.py
        issue: "Lines 14–17 mask the whole row, including its prefix."
    missing:
      - "Exercise collisions with both labels and the remedy prefix. Resolve the output conflict with CFG-003 (Secrets)."
---

# Phase 71 Doctor verification

I checked revision a71352d, the Doctor output change, against plan 71-01 and the onboarding delta. The earlier two reproductions now pass. Two additional cases still fail plan item 4. The three named scenarios passed.

## Observable checks

| Plan item | Result | Evidence |
| --- | --- | --- |
| 1 | Verified | The installed CLI reported three successes and two warnings with two adjacent remedies. It exited 0. The cached test passed with five checks. |
| 2 | Verified | The CLI printed `fail configuration` and `fix: Correct your configuration: unknown key models.embed.typo`. It exited 1. |
| 3 | Verified | The CLI printed a failed summarize provider check. The adjacent remedy contained the precise loopback URL. It exited 1. Neither stream contained the synthetic value. |
| 4 | Failed | The ordinary and five masking fixtures passed. Two extra runs lost a status or a remedy prefix. See the observations below. |
| 5 | Verified | Two transport tests each recorded ports 1, 2, 1 for four roles grouped into three providers. The timeout and HTTP 503 cases made one attempt per group. The offline run with the same configured endpoint omitted provider output. |

## Artifacts and wiring

GSD `roadmap.get-phase 71` returned Doctor with no separate success criteria. The five checks come from plan 71-01. The `verify.artifacts` query passed all four files. The `verify.key-links` query missed both dotted Python imports. Direct checks confirmed both links.

| Artifact | Evidence |
| --- | --- |
| src/mnv/cli.py | Lines 344–345 register Doctor last. Lines 394–397 handle configuration errors. Lines 448–451 call `run_doctor` with the offline flag. |
| src/mnv/doctor.py | Lines 29–35 and 186–197 run the same validation as config check at cli.py:466. Python confirmed `cli.config_problems is doctor.config_problems` and `doctor.OpenAIProvider is providers.OpenAIProvider`. |
| tests/test_cli_doctor.py | Lines 13–41 use the CLI entry point and a real temporary index. The tests compare the complete output and exit code. |
| README.md | Lines 94–100 include examples, offline usage, remedies and exit codes. |

## Data flow

| Source | Evidence in src/mnv/doctor.py |
| --- | --- |
| Configuration and folder | Lines 29–35 and 85–94 inspect environment, validation results and filesystem permissions. |
| Store | Lines 97–111 open guarded readers and query the meetings table. |
| Cache and MCP | Lines 114–142 use local-only model loading and inspect registered tools. |
| Providers | Lines 145–183 group roles by URL and credential variable, disable retries and inspect probe results or executable availability. Line 195 gates the branch. |
| Output | Lines 59–78 choose the description and pass the report to src/mnv/output.py. The return code follows the original check results. |

## Behavioral checks

I ran each named test with `HF_HUB_OFFLINE=1 uv run --offline pytest -q tests/test_cli_doctor.py::NAME`.

| Test | Result |
| --- | --- |
| test_healthy_offline | 1 passed |
| test_unknown_key | 1 passed |
| test_unreachable_provider | 1 passed |
| test_one_request_per_provider | 2 passed |
| test_skip_provider_construction | 1 passed |
| test_doctor_guards_rendered_output | 5 passed |

The installed `uv run --offline mnv doctor --help` showed the offline flag. No shell probes were declared. I used `HF_HUB_OFFLINE=1 uv run --offline python -c` to run the installed CLI with an empty model cache and a temporary directory. I indexed one synthetic utterance with `mnv ingest sample.txt --embedder hash`. I ran `mnv doctor --offline` with defaults, then `mnv doctor` with the unknown key. I replaced the config with a summarize role pointing to a bound loopback port without a listener. I ran `mnv doctor` with a random synthetic value and compared the full URL in the remedy. All runs had empty stderr.

### Masking observations

I repeated `mnv doctor --offline` with the summarize configuration and one synthetic value at a time in memory. Each run exited 0, printed four successes and kept the synthetic value out of both streams. The counts below cover the other two lines.

| Fixture | Warnings | Remedies | Result |
| --- | --- | --- | --- |
| First two fixtures at tests/test_cli_doctor.py:219–220, separately | 1 | 1 | Both passed |
| Common prefix of both data-folder status lines | 0 | 1 | Missing warning |
| Remedy prefix alone | 1 | 0 | Missing remedy |

The current and alternate folder names share their first word. The fallback changes only the description. The renderer passes the last candidate to the shared guard even when both match. The guard hides the entire row. The remedy prefix case conflicts directly with CFG-003 (Secrets). Printing the literal prefix would expose the matching value.

## Repository checks

| Command | Result |
| --- | --- |
| `HF_HUB_OFFLINE=1 uv run --offline pytest -q` | 2712 passed, 5 deselected, 1 expected failure in 327.01 seconds |
| `uv run --offline ruff check .` | Passed |
| `openspec validate --all --strict` | 25 passed |
| `git diff --stat 36ceb9a..HEAD` | Four planned files, the shared output guard and planning records. |

## Coverage and findings

Plan 71-01 covers ONB-002 (Doctor) in openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md. No other requirement maps to this phase. The scan found no unresolved debt markers or stubs. The observed format gap blocks this phase. No later phase covers it. No human checks remain.
