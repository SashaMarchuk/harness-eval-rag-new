---
phase: 72-error-contract
verified: 2026-12-27T20:00:23Z
status: passed
score: 4/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md",".planning/phases/72-error-contract/72-03-PLAN.md",".planning/phases/72-error-contract/72-03-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/providers/spec.md","src/mnv/admin_cli.py","src/mnv/build.py","src/mnv/catalog.py","src/mnv/catalog_keys.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/doctor.py","src/mnv/docx_text.py","src/mnv/embeddings.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/gdrive.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/manifest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/provider_presets.py","src/mnv/providers.py","src/mnv/retrieval_eval.py","src/mnv/review.py","src/mnv/role_chat.py","src/mnv/routing.py","src/mnv/search.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/summary_eval.py","src/mnv/upload.py","tests/fixtures/provider_presets.json","tests/test_build_concurrency.py","tests/test_build_lifecycle.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_route_review.py","tests/test_cli_search.py","tests/test_cli_semantic.py","tests/test_cli_serve.py","tests/test_cli_show.py","tests/test_cli_sync.py","tests/test_collections_config.py","tests/test_console_script.py","tests/test_duplicates.py","tests/test_enrich_publication.py","tests/test_eval.py","tests/test_gdrive.py","tests/test_ingest_markdown.py","tests/test_provider_presets.py","tests/test_retrieval_compare.py","tests/test_routing.py","tests/test_sources_config.py"]
covered_digest: "v4:sha256:4437276fc099d202bf2f9d726fa55e6768b366caad0cdd8139161b9eaf3eb464"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: []
  regressions: []
---

# Phase 72 — Error contract

I verified ticket 227 (Drive diagnostics) at `8bfebd5` (configuration and provider fixes). I checked the lead decisions on tickets 225 and 227 against the current code and the previous report, `72-08-VERIFICATION.md`.

| Check | Result | Evidence |
| --- | --- | --- |
| Plan 01, check 1 (ONB-003) | Verified | All 28 approved rows passed twice. The registration inventory and Doctor checks passed. Two independent port checks matched README line 565 and returned 2. |
| Plan 01, check 2 (SRC-003, ENR-002, COL-006) | Verified | All 12 mixed batch cases passed. The tests checked failure counts, successful work and warnings. |
| Plan 02, check 1 (ONB-003) | Verified | Four index checks passed. The matching path became `<redacted>` and the repair survived. |
| Plan 02, check 2 and plan 03 (ONB-003, CFG-003) | Verified | All 636 collision runs passed. The tests checked the expected status, stdout, the full diagnostic and debug frames. No short-value masking remarks appeared. |

## Independent probes

I used `env HF_HUB_OFFLINE=1 uv run --offline python -I -c` with an empty environment, temporary directories and hash embeddings. I set `MNV_MODELS__ANSWER__API_KEY_ENV=TEST_KEY` and `TEST_DRIVE_KEY=missing.json`. The synthetic configuration contained one Drive source named team with folder ID root and `credentials_env: TEST_DRIVE_KEY`.

I set `sys.modules["google.auth.exceptions"] = None`. I ran `cli.main` with `sync` and `--debug sync` for six synthetic values. The controls included a distinct value, a match for the package name and a match for the repair. All 12 runs returned 1 with empty stdout. Default stderr contained exactly this line and a newline.

```text
mnv: error: source team: needs the gdrive extra (uv sync --extra gdrive). Check the source settings and access.
```

Debug added the handling point, traceback header, frame and exception type before the same line. Both package-name matches came from the literal in `gdrive.py:84`. The import failed before the client read any credentials. The separate source-name cases in `tests/test_cli_errors.py:965–995` verified masking during validation and after injection into sync.

For 12 more runs I supplied a fake Drive service and one text file. The actual download wrapper caught an OSError with a control character and a URL containing the synthetic value twice. All returned 1. Stdout contained only `<redacted>` and a newline. Stderr contained this diagnostic, plus the trace in debug mode.

```text
mnv: error: source team: notes.txt: <redacted>. Check the source file and retry.
```

I checked captured logs, frame fields and generated files for each synthetic value. No variable leak appeared. The independent parser probes ran `serve --port 65536` in both modes with a match for a word in the explanation. Both matched the README and retained the help command.

## Artifacts and wiring

GSD `verify.artifacts` passed 3/3, 2/2 and 2/2. The `verify.key-links` matcher missed all six Python links. I confirmed all six directly.

- `tests/test_cli_errors.py:174` calls `cli.main` for all three plans. `cli.py:39,317` imports and calls `register_admin_commands`. The parser inventory at test line 154 checks those registrations.
- `cli.py:49,159–161` uses `config.py:511` for field masking. `cli.py:171–192` filters trace metadata. The tests at lines 437–473 and 562–577 check the frame fields and exception chains.
- `sources.py:481–482` catches the Drive exception and passes it into the source template. `diagnostics.py:35–46` handles nested fields. `cli.py:217–235,716–738` renders the diagnostic and repair. The download branch at `gdrive.py:195` passes the external reason as a field. Both streams are checked at test lines 1081–1114.

## Inventory and scope

I counted 397 raises with expressions under `src/mnv` using Python's syntax tree. The collector at `tests/test_cli_errors.py:807` includes 258 of 261 direct diagnostic raises. It excludes two budget stops and a mutually exclusive parser guard. The collector also adds 22 parser and provider cases. Another 38 explicit cases cover readers, wrappers and boundary checks. All 318 cases ran in both modes.

The CLI checks include configuration prefixes and matches across field boundaries, parser errors, provider corrections, reader errors, batch failures and trace fields. The provider factories retain nested diagnostics. The reader adapters translate internal errors before CLI dispatch. HTTP and tool responses use separate handlers. The threshold helper at test line 862 permits a warning only for a short match in known fixed text. It still requires exact masking of variable fields.

The 28 entries in `ERRORS` matched the syntax trees at `917e865` (approved table) and `4949881` (handoff). All eight earlier verification reports matched `eedf00f` (previous verification). Of 18 handoff phase files, only the two review files changed. The later screenshots matched `34c383d` (UI review). The Markdown reader, tests, phase records and source specification matched the handoff. README changes covered provider presets. OpenSpec matched `8f1ea68` (Doctor update).

The debt scan found no unresolved markers. No declared shell probes, overrides, advisory findings or pending human checks appeared.

## Commands

I ran `env HF_HUB_OFFLINE=1 uv run --offline pytest -q` with these arguments.

- `tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_every_registered_command_has_an_error_case tests/test_cli_errors.py::test_route_provider_collision tests/test_cli_batches.py` — 75 passed.
- `tests/test_cli_errors.py tests/test_gdrive.py -k 'test_parse_collision or test_empty_transcript_collision or test_provider_explanation_collision or test_provider_message_collision or test_trace_fields or test_diagnostic_fields or test_control_character_in_filename or test_drive_without_extra_is_one_error_line'` — 63 passed.
- `tests/test_cli_errors.py -k fixed_diagnostic` — 636 passed.
- `tests/test_cli_sync.py tests/test_ingest_markdown.py -k markdown` — 56 passed.
- `tests/test_cli*.py tests/test*config*.py tests/test_command_provider.py tests/test_console_script.py` — 1589 passed.
- `tests/test_cli_errors.py tests/test_cli_config.py tests/test_cli_batches.py tests/test_cli_help.py tests/test_cli_route_review.py tests/test_cli_serve.py tests/test_cli_sync.py tests/test_enrich_cli.py tests/test_build.py tests/test_config.py tests/test_mcp_config.py tests/test_openai_provider.py tests/test_gdrive.py` — 1178 passed.

The orchestrator ran the full suite, lint and strict specification checks in parallel with this verification.

- `env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q` — 3,664 passed, five deselected and one expected failure in 338.58 seconds.
- `env HF_HUB_OFFLINE=1 uv run --offline ruff check .` — passed.
- `env OPENSPEC_TELEMETRY=0 openspec validate --all --strict` — 26 passed.
- `git diff --check 2f1ba49 HEAD` — clean.
- `git diff --exit-code 8f1ea68 HEAD -- openspec` — clean.
- `git diff --exit-code 4949881 HEAD -- src/mnv/markdown.py tests/test_ingest_markdown.py .planning/phases/75-markdown-transcripts` — clean.
- `git diff --exit-code eedf00f HEAD -- .planning/phases/72-error-contract/*VERIFICATION.md` — clean.

_Verifier: gsd-verifier_
