---
phase: 71-doctor
verified: 2026-12-27T19:07:27Z
status: passed
score: 10/10 must-haves verified
covered_files: [
    ".planning/phases/71-doctor/71-01-PLAN.md",
    ".planning/phases/71-doctor/71-01-SUMMARY.md",
    ".planning/phases/71-doctor/71-02-PLAN.md",
    ".planning/phases/71-doctor/71-02-SUMMARY.md",
    ".planning/phases/71-doctor/71-03-PLAN.md",
    ".planning/phases/71-doctor/71-03-SUMMARY.md",
    "README.md",
    "src/mnv/cli.py",
    "src/mnv/config.py",
    "src/mnv/doctor.py",
    "src/mnv/output.py",
    "src/mnv/providers.py",
    "src/mnv/sources.py",
    "tests/test_cli_doctor.py",
    "tests/test_doctor.py"
  ]
covered_digest: "v4:sha256:10d13566c1f8050462d169f3d9265d02f846a0641a566b86c780c433b3019686"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 6/6
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 71 Doctor verification

I checked 539f7c4 (reviewed Doctor revision) against dc6809f (handoff). The roadmap lists no extra criteria. I used the three plans, the onboarding and sources deltas, the providers specification and the lead's decisions on tickets 219 and 236. The onboarding delta already includes the clarified wording.

## Observable results

I ran the installed mnv launcher with a temporary home, empty HF_HOME and HF_HUB_OFFLINE=1. I indexed a synthetic transcript with mnv ingest sample.txt --embedder hash and created the default .mnv directory. I captured raw stdout, stderr and exit status for each invocation. Every Doctor run had empty stderr.

| Plan item | Result | Evidence |
| --- | --- | --- |
| 01.1 | Verified | Default mnv doctor --offline exited 0. The exact lines were ok configuration, ok data folder, ok store, warn cached weights, fix: Run mnv ingest online to cache model2vec., ok MCP server. |
| 01.2 | Verified | With models.embed.typo, exit 1. The two lines were fail configuration and fix: Correct your configuration: unknown key models.embed.typo. |
| 01.3 | Verified | A bound loopback port without a listener produced exit 1 and fail provider summarize. The next line matched the complete configured URL including /v1, with the model and API key advice. |
| 01.4 | Verified | tests/test_cli_doctor.py:42–56 checks exact names, order, adjacent remedies, end of output and exit status. The launcher comparisons matched the complete lists. |
| 01.5 | Verified | test_one_request_per_provider passed both timeout and HTTP failure cases. Four roles gave three requests on ports 1, 2, 1. test_skip_provider_construction passed. The configured offline launcher runs omitted the provider and exited 0. |
| 02.1 | Verified | Both test_status_collision cases passed. The fixed labels matched exactly. Variable output preserved the full URL. test_status_collision_configuration_failure covers the configuration path. |
| 02.2 | Verified | The default and unknown-key launcher runs above passed with the lead's interpretation of check lines. |
| 03.1 | Verified | The installed launcher reproduced all three onboarding scenarios. The provider run passed with both ASCII and UTF-8 output. |
| 03.2 | Verified | Adding team/notes.md to a folder source without suffixes added exactly one line, info: team: add .md to suffixes to read Markdown files. Exit 0. test_doctor_reports_unread_markdown_once_per_folder also passed with multiple files and an opted-in folder. |
| 03.3 | Verified | The synthetic environment value was absent from both streams and all files including the index. The full endpoint and advice survived. The suite checked the additional sinks and masking cases below. |

## Terminal comparisons

With data_dir set to café, both runs exited 1. The line after fail data folder was exactly “fix: Set data_dir to a readable directory or repair caf\xe9.” under PYTHONIOENCODING=ascii. UTF-8 printed café in the same position. The remaining lines matched the default run. test_missing_folder_terminal_encoding also exercises mixed Latin-1 and Japanese text.

I extracted main at 7bd6bf6 (comparison baseline) with git archive main src into the temporary directory. I used the same launcher and switched PYTHONPATH between the two source trees. Both config check and find budget with a final argument containing a literal tab between bad and arg matched byte for byte on both streams. Each exited 2 with empty stdout and the tab preserved in stderr.

## Artifacts and wiring

The GSD verify.artifacts checks returned 4/4, 2/2 and 2/2. README.md:116 gives the launcher command. The CLI dispatches to run_doctor at src/mnv/cli.py:496–499 and routes invalid configuration to configuration_failure. The tests invoke main and the installed executable.

The key-link scanner recognized the third plan's run_doctor link. It missed three Python links in the earlier plans. I traced main through _dispatch to run_doctor, the OpenAIProvider import through _probe to client.chat, and the config imports through diagnostic to redact_diagnostic. The launcher and request tests exercised these paths.

The Doctor reads the configured folder, queries the indexed meetings, checks the local model cache and lists MCP tools. The folder walker feeds the notice renderer. Provider grouping uses the normalized URL and credential field. The probe sets retries to zero. The renderer checks the text again after terminal conversion.

## Coverage

- ONB-002 (Doctor), plans 01–03. The launcher checks and the request counts above passed.
- SRC-012 (Markdown opt-in), plan 03. The folder notice passed independently of the check rows.
- CFG-003 (Secrets), plans 02–03. The configuration loader resolves credential names from declared _env fields. test_config_check_secret_sinks checks streams, logs and files. test_http_401_removes_upstream_secret_from_diagnostics checks upstream errors. The Doctor tests cover Unicode hosts, separators, partial URLs, overlapping markers, boundaries and ASCII conversion.

The two status collision cases matched fixed labels. The variable text passed the masking checks. Short matches with ordinary text are remarks under the lead's decision. I found no exposed credential or excessive masking for values of eight or more characters.

## Repository checks

I ran individual pytest nodes for test_one_request_per_provider, test_status_collision, test_skip_provider_construction and test_doctor_reports_unread_markdown_once_per_folder. All six cases passed. The launcher probes used Python subprocesses with no listening service or network model.

uv run --offline pytest -q exited 0 with 2845 passed, 5 model tests deselected and 1 expected failure in 385.03 seconds.

uv run --offline ruff check . passed. openspec validate --all --strict passed all 26 items. git diff --check dc6809f HEAD passed for the changed code and tests. The source diff covered only the CLI, Doctor and CLI regression tests. No unresolved debt markers or human checks surfaced.
