---
phase: 71-doctor
verified: 2026-12-27T06:07:34Z
status: gaps_found
score: 3/5 must-haves verified
covered_files: [
    ".planning/phases/71-doctor/71-01-PLAN.md",
    ".planning/phases/71-doctor/71-01-SUMMARY.md",
    "README.md",
    "src/mnv/cli.py",
    "src/mnv/doctor.py",
    "src/mnv/output.py",
    "tests/test_cli_doctor.py"
  ]
covered_digest: "v4:sha256:4fe1d8445386c555db45c171c7805a40d0ea3ab3b56f8675d3d41a9218df17c2"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 4/5
  gaps_closed:
    - "The two earlier collisions with the data folder label and remedy prefix passed."
  gaps_remaining:
    - "A status collision still hides the provider check and its URL."
  regressions:
    - "The shortest remedy prefix also matches the fixed failure status."
gaps:
  - truth: "ONB-002 plan items 3 and 4"
    status: failed
    reason: "A collision with the failure status hid the check and removed the endpoint from the remedy."
    artifacts:
      - path: src/mnv/doctor.py
        issue: "Lines 70–75 retain a conflicting row. The next candidate then fails the cumulative check."
      - path: src/mnv/output.py
        issue: "Lines 14–17 mask the entire status row."
    missing:
      - "Resolve the status collision and test the closed port with this input."
  - truth: "CFG-003 credential handling during ONB-002 plan item 3"
    status: failed
    reason: "The shortest remedy prefix matched the fixed failure status outside the approved prefix."
    artifacts:
      - path: src/mnv/doctor.py
        issue: "Lines 64 and 83 exclude prefix matches from the final guard across all rows."
    missing:
      - "Resolve the failure status conflict and test the shortest prefix on a failing check."
---

# Phase 71 Doctor verification

I checked the Doctor prefix change at d6cae2e. The three named tests passed. Two additional closed-port runs exposed failures. The lead decision in ticket 166 applies to the remedy prefix. Both findings concern the separate status field.

## Observable checks

| Plan item | Result | Evidence |
| --- | --- | --- |
| 1 | Verified | Default configuration with one indexed sample produced three successes and two warnings with adjacent remedies. Exit 0. |
| 2 | Verified | The unknown key run printed `fail configuration` followed by `fix: Correct your configuration: unknown key models.embed.typo`. Exit 1. |
| 3 | Failed | The ordinary closed-port run passed. Two credential variants failed as shown below. |
| 4 | Failed | The format assertions passed in the existing tests. The status collision removed a named check in the installed command. |
| 5 | Verified | Both transport tests observed three requests across four roles. The configured offline run omitted all provider checks. |

## Installed CLI

I used `HF_HUB_OFFLINE=1 uv run --offline python -c` with a temporary directory, an empty cache and an isolated environment. I indexed one synthetic utterance with `mnv ingest sample.txt --embedder hash`. I invoked the installed command with `subprocess.run` and captured both streams. All runs had empty stderr.

The initial `mnv doctor --offline` reported configuration, store and MCP successes. The data folder and cached weights each produced a warning and one remedy. I added the unknown key to mnv.yaml and ran `mnv doctor`. I then replaced the file with an OpenAI summarize role pointing to a bound loopback socket without a listener. The ordinary run used a random synthetic credential. Neither stream contained it. The output ended with these lines.

```text
fail provider summarize
fix: Check the endpoint http://127.0.0.1:59963/v1, model and API key.
```

The command exited 1. The configured offline run exited 0 with no provider line. My first script compared the entire offline outputs. The cached weights result differed after changing the configuration. I reran the checks with a specific assertion for provider omission.

### Closed-port variations

I repeated the indexed setup with a fresh bound port for each run. I changed only the credential for each provider check. I counted matches in memory after removing the fixed prefix from each remedy. Both runs exited 1.

| Synthetic input | Observation |
| --- | --- |
| First character of the remedy prefix | One match remained outside the prefix in the failure status. A direct call to `configuration_failure` confirmed the same status collision. |
| Failure token followed by one space | The provider line became `<redacted>`. The next line retained its prefix but used the generic remedy. The URL assertion failed. A second run confirmed the missing URL. |

The first case bypasses the final guard because `output_secrets` excludes every prefix match. The second case defeats both label choices because the status is common to both. The shared guard masks the row. The cumulative check also selects the alternate remedy even though the URL itself is safe.

## Artifacts and wiring

The GSD `roadmap.get-phase 71` query returned Doctor without separate success criteria. Plan 71-01 supplies the five checks. The `verify.artifacts` query passed all four declared files. The `verify.key-links` query missed both dotted Python imports. Direct source inspection and the CLI runs confirmed both links.

| File | Evidence |
| --- | --- |
| src/mnv/cli.py | Lines 344–345 register the command last. Lines 394–400 and 448–451 route configuration errors and dispatch Doctor. Line 466 shares the validation function. |
| src/mnv/doctor.py | Lines 29–35 and 192–203 call shared validation and collect checks. Lines 91–149 read directory permissions, query the store, load cached weights and inspect MCP tools. Lines 151–190 group providers and use OpenAIProvider or OpenAIEmbedder without retries. |
| tests/test_cli_doctor.py | Lines 12–43 exercise the CLI with a temporary index and validate all rows and exit codes. Lines 122–177 use a mock transport and verify requests. |
| README.md | Lines 94–100 cover command usage, configuration selection, offline mode, provider behavior, remedies and exit codes. |

## Behavioral evidence

I ran `HF_HUB_OFFLINE=1 uv run --offline pytest -q tests/test_cli_doctor.py::NAME` for each of these checks.

| Test | Result |
| --- | --- |
| test_healthy_offline | 1 passed |
| test_unknown_key | 1 passed |
| test_unreachable_provider | 1 passed |
| test_doctor_guards_rendered_output | 7 passed |
| test_remedy_prefix_survives_redaction | 5 passed |
| test_one_request_per_provider | 2 passed |
| test_skip_provider_construction | 1 passed |

The prefix cases check descriptions and the literal prefix. The shortest prefix fixture uses a warning. The transport tests observed ports 1, 2, 1 for both timeout and HTTP 503. No shell probes were declared.

## Repository checks

| Command | Result |
| --- | --- |
| `HF_HUB_OFFLINE=1 uv run --offline pytest -q` | 2719 passed, 5 deselected, 1 expected failure in 335.93 seconds |
| `uv run --offline ruff check .` | Passed |
| `openspec validate --all --strict` | 25 passed |
| `git diff --stat 36ceb9a..HEAD` | The Doctor plan changes cover the four declared files, the output guard and planning records. |

## Coverage and findings

ONB-002 (Doctor) is the only requirement mapped to phase 71. I checked the onboarding delta and CFG-003 (Secrets) in the providers specification. The scan found no unresolved debt markers or stubs. No later phase covers the status collisions. There are no human verification items or advisory findings.
