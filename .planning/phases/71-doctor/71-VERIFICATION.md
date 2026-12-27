---
phase: 71-doctor
verified: 2026-12-27T22:40:21Z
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
covered_digest: "v4:sha256:613bcfb7b8ff096007ef6597e11e6bcf45e025ae6dff0c8d3915ddd8bd3203ab"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 10/10
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 71 Doctor verification

## Current verification

I verified 786b05f (reviewed integration) against cef8972 (Doctor baseline) and ac842a0 (main). The roadmap adds no checks. I read the three plans, the linked OpenSpec sections and the decisions in ticket 236. All ten plan items passed.

## Launcher results

I ran uv run --offline python -c with the installed mnv launcher, a temporary home, empty HF_HOME and HF_HUB_OFFLINE=1. I captured both streams and exit codes. Every Doctor run had empty stderr. Each warning or failure had one adjacent fix: line. Only runs with a failure returned 1.

- ONB-002 (Doctor), items 01.1, 01.4, 02.2 and 03.1. I ran mnv index data on a synthetic transcript. mnv doctor --offline returned 1 with fail store and fail MCP server. The store remedy read “fix: Check index and rebuild with mnv ingest.” After mnv ingest data --embedder hash, the default offline run returned 0. The five rows were ok configuration, warn data folder, ok store, warn cached weights and ok MCP server. The remedies named mnv sync and mnv ingest respectively. This matches comment 36.
- ONB-002, items 01.2, 02.2 and 03.1. With models.embed.typo the output was fail configuration followed by “fix: Correct your configuration: unknown key models.embed.typo”. Exit 1.
- ONB-002 and CFG-003 (Secrets), items 01.3, 01.5, 02.1, 03.1 and 03.3. I configured summarize with a bound loopback port without a listener. Both UTF-8 and ASCII runs returned 1 with fail provider summarize and the complete /v1 endpoint, model and API key advice. The generated credential exceeded eight characters. It was absent from both streams and generated files. Both offline runs omitted the provider row and exited 0. My first probe assumed the same cache row after changing the configuration. I specified model2vec explicitly to compare the entire output with the default run.
- SRC-012 (Markdown opt-in), item 03.2. With .mnv present and a folder source named team containing notes.md, the run returned 0. It printed exactly one notice, “info: team: add .md to suffixes to read Markdown files”.
- With data_dir set to café, exit 1 followed fail data folder in both encodings. The full remedy read “fix: Set data_dir to a readable directory or repair café.” UTF-8 preserved the name. PYTHONIOENCODING=ascii printed caf\xe9. The remaining lines matched the default run.
- I used git archive main src and switched PYTHONPATH between the two trees with the same launcher. Both config check and find budget received a final argument containing a literal tab between bad and arg. Each exited 2 with empty stdout and identical stderr on both trees. Main now formats the tab as a space. The exact line was “mnv: error: unrecognized arguments: bad arg. Check mnv config --help.” For find it ended with “Check mnv find --help.” The regression test follows this baseline.

## Regression checks

I ran HF_HUB_OFFLINE=1 uv run --offline pytest -q with individual named nodes in tests/test_cli_doctor.py and tests/test_doctor.py. All 33 cases passed.

- test_one_request_per_provider counted three requests for three groups across four roles in both failure cases. test_skip_provider_construction passed with construction forbidden.
- Both test_status_collision parameters passed, as did test_status_collision_configuration_failure and both test_unread_markdown_with_status_collision cases. Short ordinary matches are remarks under comment 1.
- test_credential_equal_to_two_fixed_lines_leaves_output_unchanged passed. I also compared the full launcher output with and without the matching value. The bytes matched. I applied comments 21 and 28 to fixed text and formatting.
- test_masked_path_preserves_unicode_host, test_partial_url_mask, test_combined_url_mask_collisions, test_url_boundary_mask, test_invalid_provider_url and test_provider_line_separator passed. The safe URL parts survived.
- test_render_masks_credential_across_boundaries, test_mask_after_terminal_encoding, test_ascii_path_collision_preserves_remedy, test_missing_folder_preserves_safe_remedy and test_fallback_marker_on_ascii_stdout passed. I found no exposed credential or excessive masking for values of eight or more characters.
- test_missing_folder_terminal_encoding passed three encodings. test_doctor_reports_unread_markdown_once_per_folder and both test_other_command_usage_formats_tab cases passed.

## Artifacts and wiring

GSD verify.artifacts returned 4/4, 2/2 and 2/2. The key-link scanner found run_doctor in plan 03. I verified the other three Python links directly. main calls _dispatch at cli.py:628 and dispatch calls run_doctor at line 644. Invalid configuration reaches configuration_failure at line 626. doctor.py:269 calls OpenAIProvider and client.chat. diagnostic calls redact_diagnostic at lines 52–53. The store query, cache, MCP tools, provider results and folder walk feed the rendered lines. The launcher and request tests exercised those paths.

The onboarding delta matched d66f47d (lead revision). git diff --check cef8972 HEAD and git diff --check passed. No unresolved debt markers, deferred checks or human decisions surfaced.

## Repository checks

The coordinating worker ran uv run --offline ruff check . and openspec validate --all --strict. Ruff passed and all 26 OpenSpec items passed.

The coordinating worker ran uv run pytest -q with the default offline selection. Exit 0 in 391.63 seconds. 3745 passed, 5 model tests deselected and 1 expected failure.

## Prior verification at 52810e5 (Doctor review)

I verified 52810e5 (reviewed Doctor tree) against cef8972 (execution baseline). Only the review changed. The roadmap adds no criteria. I read the three plans, the linked specs and the lead's decisions in ticket 236. I reran all ten checks.

I used uv run --offline python -c with the installed mnv launcher, an isolated temporary home, empty HF_HOME and HF_HUB_OFFLINE=1. Each Doctor run returned empty stderr. I checked every remedy against the preceding status and compared the exit codes.

- ONB-002 (Doctor), items 01.1, 01.4, 02.2 and 03.1. I put one synthetic transcript in data. After mnv index data, mnv doctor --offline exited 1 with fail store and fail MCP server. The store remedy named mnv ingest. After mnv ingest data --embedder hash, the same command exited 0. The status rows were ok configuration, warn data folder, ok store, warn cached weights and ok MCP server. The cache remedy was exactly “fix: Run mnv ingest online to cache model2vec.” Creating the default .mnv folder changed its warning to ok and removed its remedy. This matches the lead's decision in comment 36.
- ONB-002, items 01.2 and 03.1. With models.embed.typo, the launcher returned fail configuration and “fix: Correct your configuration: unknown key models.embed.typo” with exit 1.
- ONB-002 and CFG-003 (Secrets), items 01.3, 01.5, 02.1, 03.1 and 03.3. A bound loopback port without a listener produced fail provider summarize, the complete endpoint including /v1 and the model and API key advice. Exit 1 under ASCII and UTF-8. The synthetic credential exceeded eight characters. Both streams and all generated files were clear. The offline runs skipped the provider and exited 0 in both encodings.
- SRC-012 (Markdown opt-in), item 03.2. With .mnv present, team/notes.md and a team folder source added exactly “info: team: add .md to suffixes to read Markdown files” to the previous output. Exit 0. The first probe had omitted .mnv and returned 1 with a configured source. I supplied the readable default folder for the notice comparison.
- With data_dir set to café, both runs exited 1. The full remedy retained café under UTF-8 and printed caf\xe9 under PYTHONIOENCODING=ascii. Both matched Python backslashreplace.
- The shipping check compared the installed launcher against the current main branch and the handoff base using git archive and PYTHONPATH. For config check and find budget, a final argument containing a literal tab produced identical output on both streams and exit 2. Standard output was empty. The error replaced the tab with a space. The older baseline printed a literal tab and a usage line.

I ran uv run --offline pytest -q with named nodes in tests/test_cli_doctor.py and tests/test_doctor.py. All 15 cases passed.

- test_credential_equal_to_two_fixed_lines_leaves_output_unchanged compared the complete output against the baseline. I applied comments 21 and 28 to fixed text and formatting.
- test_one_request_per_provider recorded three requests for three groups across four roles in both failure cases. test_skip_provider_construction passed with construction forbidden.
- test_status_collision passed both parameters. test_status_collision_configuration_failure passed. Short ordinary matches are remarks. test_masked_path_preserves_unicode_host kept the host and masked the path. All four test_render_masks_credential_across_boundaries cases passed.
- test_missing_folder_terminal_encoding passed three encodings. test_doctor_reports_unread_markdown_once_per_folder counted one notice across multiple files.

GSD verify.artifacts returned 4/4, 2/2 and 2/2. The link scanner found run_doctor in plan 03. I traced the other three links directly. main calls _dispatch at cli.py:448 and dispatch calls run_doctor at line 499. The config error path calls configuration_failure at line 445. doctor.py:269 calls OpenAIProvider and client.chat. diagnostic uses redact_diagnostic at lines 52–53. The store reader, cache, MCP tools and folder walk feed _render. The CLI probes exercised those connections. The fingerprint matched the previous report. No debt markers or deferred human checks surfaced.

git diff --check cef8972 HEAD and git diff --check passed. The onboarding delta matched d66f47d (lead revision). uv run --offline ruff check . passed. openspec validate --all --strict passed 26 items.

HF_HUB_OFFLINE=1 uv run --offline pytest -q exited 0 in 372.29 seconds. 2913 passed, 5 model tests deselected and 1 expected failure. The suite covered safe URLs, partial and combined masks, ASCII markers, provider line separators and the configuration and upstream diagnostic sinks. I observed no credential leak or excessive masking for values of eight or more characters.

## Earlier evidence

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

The shipping check compared the installed launcher against the current main branch and the handoff base using git archive and PYTHONPATH. For config check and find budget, a final argument containing a literal tab produced identical output on both streams and exit 2. Standard output was empty. The error replaced the tab with a space. The older baseline printed a literal tab and a usage line.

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
