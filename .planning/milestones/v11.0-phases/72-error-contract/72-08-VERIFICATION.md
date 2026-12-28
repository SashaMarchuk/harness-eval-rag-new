---
phase: 72-error-contract
verified: 2026-12-27T19:04:36Z
status: passed
score: 4/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md",".planning/phases/72-error-contract/72-03-PLAN.md",".planning/phases/72-error-contract/72-03-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/providers/spec.md","src/mnv/admin_cli.py","src/mnv/build.py","src/mnv/catalog.py","src/mnv/catalog_keys.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/docx_text.py","src/mnv/embeddings.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/gdrive.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/manifest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/providers.py","src/mnv/retrieval_eval.py","src/mnv/review.py","src/mnv/role_chat.py","src/mnv/routing.py","src/mnv/search.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/summary_eval.py","src/mnv/upload.py","tests/test_build_concurrency.py","tests/test_build_lifecycle.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_route_review.py","tests/test_cli_search.py","tests/test_cli_semantic.py","tests/test_cli_serve.py","tests/test_cli_show.py","tests/test_cli_sync.py","tests/test_collections_config.py","tests/test_console_script.py","tests/test_duplicates.py","tests/test_enrich_publication.py","tests/test_eval.py","tests/test_gdrive.py","tests/test_retrieval_compare.py","tests/test_routing.py","tests/test_sources_config.py"]
covered_digest: "v4:sha256:53347667c878b3691c49b2a90f4c7528d21d2984c890e61692cce291bf2a5531"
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

I verified ticket 227 (Drive diagnostic) at `23b3248` (download cleanup). This report follows `72-07-VERIFICATION.md`. I read the lead decision on ticket 225 (fixed text and variable fields) and the threshold in ticket 227. I checked the correction against the actual CLI.

## Observable checks

| Check | Result | Evidence |
| --- | --- | --- |
| Plan 01, check 1 (ONB-003) | Verified | All 28 rows passed in both modes. The parser inventory passed. Two independent console runs matched README line 540 and returned 2. |
| Plan 01, check 2 (SRC-003, ENR-002, COL-006) | Verified | All 12 mixed batch cases passed in `test_cli_batches.py`. The tests covered sync failures, unreadable meetings and failed enrichment. |
| Plan 02, check 1 (ONB-003) | Verified | Four index cases passed. The folder field became `<redacted>` and the repair survived. |
| Plan 02, check 2 and plan 03 (ONB-003, CFG-003) | Verified | All 602 collision runs passed. The missing package, staging and simulated transport calls passed independently. No variable leaks or short masking remarks appeared. |

## Independent probes

I used `uv run --offline python -I -c` with temporary directories, an empty environment and a hash embedder. I set `MNV_MODELS__ANSWER__API_KEY_ENV=TEST_KEY` and `TEST_DRIVE_KEY=missing.json`. For the Drive runs I captured stdout, stderr and logs separately and checked the generated files for each synthetic value.

```yaml
models: {embed: {type: hash}}
sources: {team: {type: gdrive, folder_ids: [root], credentials_env: TEST_DRIVE_KEY}}
```

I blocked `google.auth.exceptions` by setting its `sys.modules` entry to None. For each of `probe`, `gdrive`, `credentials`, `settings`, `key` and `download`, I called `cli.main` with `sync` and `--debug sync`. All 12 calls returned 1 with empty stdout. The default stderr contained this line alone.

```text
mnv: error: source team: needs the gdrive extra (uv sync --extra gdrive). Check the source settings and access.
```

Debug printed four extra lines before the same message. I verified the handling point, traceback header, frame and exception type. The two occurrences of `gdrive` came from the literal at `gdrive.py:84`. The import failed before the client read any credentials or contacted Drive.

For another 12 calls I replaced the client and listing with a fake service and one text file. I let the real download wrapper handle an OSError containing an escape character and a URL with the synthetic value twice. All returned 1. Stdout held only `<redacted>` and a newline. Stderr contained this single diagnostic with the same additional trace in debug.

```text
mnv: error: source team: notes.txt: <redacted>. Check the source file and retry.
```

The log stream, trace and generated files contained no synthetic value in these 24 checks. The new `drive-control-character` case in `tests/test_cli_errors.py:988–1006` also passed without a matching value in the external reason. The visible reason changed from an escape sequence to `request [31m failed` on both streams.

I ran six build probes with `collections: {team: {}}`, simulated macOS and forced the staging command to return 1. The values `probe`, `directory` and `staging` each produced status 1, empty stdout and the following diagnostic in both modes. Debug added the same handling trace.

```text
mnv: error: cannot save index/team/layers.duckdb: cannot secure staging directory. Check the meeting and configuration.
```

Eight additional parser probes checked `review notes`, an empty host, an invalid port and an empty find query. I used `collection`, `empty`, `between` and `blank` respectively. All returned 2 and empty stdout. The full diagnostic matched in both modes with the trace only in debug.

## Artifacts, links and data flow

The GSD `verify.artifacts` checks passed 3/3, 2/2 and 2/2 for plans 01 through 03. The `verify.key-links` path matcher missed all six Python links. I verified them by following imports, calls and output.

- `tests/test_cli_errors.py:14,174` imports and calls `cli.main` for all three plans. `cli.py:39,317` registers the admin commands. The inventory at test line 154 compares registrations with the table and Doctor. The README example matched both console calls.
- `cli.py:49,158–161` uses `config.py:511` for field redaction. `cli.py:217–235` handles the structured exception and prints the repair. The trace code at lines 171–192 filters frame names, paths and external types. The tests at lines 433–468 and 558–572 cover these paths and exception chains.
- `sources.py:481–482` catches `gdrive.DriveError` and passes the exception into the source template. `diagnostics.py:35–46` renders nested fields. `cli.py:716–738` sends the result to stderr. The validation and injected source cases at test lines 901–928 confirmed the matching source name was masked.
- `gdrive.py:55–58,195` cleans the external reason before it reaches `sources.py:506–508`. The structured record reaches stdout via `cli.py:290–309`. The CLI uses its fields for stderr. The repeated URL tests covered both short and long values.
- `build.py:756` passes the path as a field. The batch handler at line 370 retains the nested exception. The test at lines 885–899 masked the path and preserved the staging explanation.
- `tests/test_cli_config.py:200` checks logs and filesystem changes with both streams. The missing-variable tests checked names and exit status. The generic test checks the code, stdout and every stderr line. It accounts for fixed matches separately from fields.

## Inventory and decisions

I counted 396 raises with expressions under `src/mnv` by Python syntax tree. The generic collector at `tests/test_cli_errors.py:742–783` found 260 direct diagnostic raises. It excludes two internal budget stops and one parser setup guard. The 257 remaining cases include the staging and Drive raises. Another 44 explicit cases cover provider factories, reader exceptions, parser messages and boundary checks. All 301 cases ran twice. The helper at lines 791–822 permits a warning for short matches only within expected fixed spans. No warning appeared.

I checked the remaining exception paths directly. The reader rejects empty transcripts before layer construction. The store replaces internal layer failures with a fixed explanation and separate source field. The provider wrappers retain nested details. The API and tool errors stay within their respective handlers. The batch tests, trace assertions and parser inventory covered the three decisions in `72-CONTEXT.md`.

## Preservation

Python `ast.dump` showed all 28 entries in `ERRORS` matched both `917e865` (approved table) and `4949881` (handoff). All 18 handoff phase files matched. The seven earlier verification reports matched `799f131` (previous verification). The Markdown reader, tests, README and phase records matched the handoff. The reader diff against `2f1ba49` (classification baseline) only added structured diagnostics. The Markdown spec, tests and phase records matched that baseline. The OpenSpec tree matched `8f1ea68` (Doctor update).

No unresolved debt markers, declared shell probes, pending human checks or advisory findings appeared. No overrides applied.

## Commands

I used `env HF_HUB_OFFLINE=1 uv run --offline pytest -q` with these arguments.

- `tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_every_registered_command_has_an_error_case tests/test_cli_errors.py::test_route_provider_collision tests/test_cli_batches.py` — 75 passed.
- `tests/test_cli_errors.py tests/test_gdrive.py -k 'test_parse_collision or test_empty_transcript_collision or test_provider_explanation_collision or test_provider_message_collision or test_trace_fields or test_diagnostic_fields or test_control_character_in_filename or test_drive_without_extra_is_one_error_line'` — 59 passed.
- `tests/test_cli_errors.py -k fixed_diagnostic` — 602 passed.
- `tests/test_cli_sync.py tests/test_ingest_markdown.py -k markdown` — 56 passed.
- `tests/test_cli*.py tests/test*config*.py tests/test_command_provider.py tests/test_console_script.py` — 1551 passed.
- `tests/test_cli_errors.py tests/test_cli_config.py tests/test_cli_batches.py tests/test_cli_help.py tests/test_cli_route_review.py tests/test_cli_serve.py tests/test_cli_sync.py tests/test_enrich_cli.py tests/test_build.py tests/test_config.py tests/test_mcp_config.py tests/test_openai_provider.py tests/test_gdrive.py` — 1140 passed.

- `env HF_HUB_OFFLINE=1 uv run --offline pytest -q` — 3,559 passed, five deselected and one expected failure in 394.15 seconds.
- `env HF_HUB_OFFLINE=1 uv run --offline ruff check .` — all checks passed.
- `env OPENSPEC_TELEMETRY=0 openspec validate --all --strict` — 26 passed.
- `git diff --check 2f1ba49 HEAD` — clean.
- `git diff --exit-code 8f1ea68 HEAD -- openspec` — clean.
- `git diff --exit-code 4949881 HEAD -- README.md src/mnv/markdown.py tests/test_ingest_markdown.py .planning/phases/75-markdown-transcripts` — clean.
- `git diff --exit-code 4949881 HEAD -- .planning/phases/72-error-contract` with the six later plan, summary, review and verification files excluded — clean.
- `git diff --exit-code 799f131 HEAD -- .planning/phases/72-error-contract/*VERIFICATION.md` — clean.

_Verifier: gsd-verifier_
