---
phase: 72-error-contract
verified: 2026-12-27T21:20:10Z
status: passed
score: 4/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md",".planning/phases/72-error-contract/72-03-PLAN.md",".planning/phases/72-error-contract/72-03-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/providers/spec.md","src/mnv/admin_cli.py","src/mnv/build.py","src/mnv/catalog.py","src/mnv/catalog_keys.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/doctor.py","src/mnv/docx_text.py","src/mnv/embeddings.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/gdrive.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/manifest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/provider_presets.py","src/mnv/providers.py","src/mnv/retrieval_eval.py","src/mnv/review.py","src/mnv/role_chat.py","src/mnv/routing.py","src/mnv/search.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/summary_eval.py","src/mnv/upload.py","tests/fixtures/provider_presets.json","tests/test_build_concurrency.py","tests/test_build_lifecycle.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_route_review.py","tests/test_cli_search.py","tests/test_cli_semantic.py","tests/test_cli_serve.py","tests/test_cli_show.py","tests/test_cli_sync.py","tests/test_collections_config.py","tests/test_console_script.py","tests/test_duplicates.py","tests/test_enrich_publication.py","tests/test_eval.py","tests/test_gdrive.py","tests/test_ingest_markdown.py","tests/test_provider_presets.py","tests/test_retrieval_compare.py","tests/test_routing.py","tests/test_sources_config.py"]
covered_digest: "v4:sha256:90287d96b39d6190da8edba91f1b3ec4cb72838d23a90841e61cc1dd327543cd"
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

I verified ticket 227 (Drive diagnostics) at `2380f02` (fixed source name ruling). The diff from `f65123d` (code review) adds only the previous verification record. I repeated the checks against the current code.

| Plans | References | Result | Evidence |
| --- | --- | --- | --- |
| 01–03 | ONB-003 | Verified | All 28 rows ran twice. The parser inventory, index and routing regressions passed. |
| 01 | SRC-003, ENR-002, COL-006 | Verified | Twelve mixed batch cases checked counts, retained work and warnings. |
| 02–03 | ONB-003 | Verified | Fourteen Drive calls and all 636 generic cases passed. |
| 02–03 | CFG-003 | Verified | The field, trace, configuration and generated file checks passed. |

## Independent probes

I ran `env HF_HUB_OFFLINE=1 uv run --offline python -I -c` with a fresh temporary directory per call. I cleared the environment and set `MNV_MODELS__ANSWER__API_KEY_ENV=TEST_KEY` and `TEST_DRIVE_KEY=missing.json`. I used a hash embedder and the synthetic source below.

```yaml
models: {embed: {type: hash}}
sources: {team: {type: gdrive, folder_ids: [root], credentials_env: TEST_DRIVE_KEY}}
```

I set `sys.modules["google.auth.exceptions"] = None` and called `cli.main` with `sync` and `--debug sync`. Each call returned 1 and wrote zero stdout bytes. Default stderr held one line. Debug stderr held four trace lines and the same diagnostic.

```text
mnv: error: source team: needs the gdrive extra (uv sync --extra gdrive). Check the source settings and access.
```

I compared both streams with the control. The values `gdrive` and `uv sync --extra gdrive` left stderr byte-identical. The values `source team`, `team: needs`, `e team` and `team: n` changed only the source field to `<redacted>`. None of those mixed matches survived. I scanned all files written by the calls, including the SQLite manifest. No synthetic value appeared. The initial scan also included my input YAML. It matched the fixed source type there. I repeated the scan on generated files only.

I repeated the previous index probe without the Drive source. The four calls used `index missing` and `--debug index missing` with a control and the synthetic value `index_folder\nIndexBuildError`. All returned 1 with empty stdout. Both modes produced byte-identical stderr across values. Only debug contained the match. The function name and exception class come from `index.py:140,33`. The formatter adds the newline. The folder argument appears separately. The lead decisions in comments 22 and 27 cover this fixed match.

## Artifacts and wiring

GSD `roadmap.get-phase 72` returned the error contract. The `verify.artifacts` checks passed 3/3, 2/2 and 2/2. The `verify.key-links` matcher missed all six Python references. Direct inspection and execution confirmed them.

- `tests/test_cli_errors.py:154,172–200` checks the parser and invokes `cli.main` in all three plans. `cli.py:39,324` imports and calls `register_admin_commands`. The examples appear in `README.md:565–568`.
- `gdrive.py:84` raises a structured explanation. `sources.py:481–482` nests it with the source name. `cli.py:217–242,744` adds the repair. `diagnostics.py:43–89` retains the fields and rechecks boundaries. `cli.py:49,159–161` calls `config.py:512`.
- `gdrive.py:195` treats the remote error as a field. `tests/test_cli_errors.py:1131–1165` exercises the download path and checks both streams.
- The collector at `tests/test_cli_errors.py:807–862` yielded 280 cases. The matrix at lines 953–1267 adds 38 explicit cases. It covers parser, configuration, provider, reader, batch, store and Drive paths. It supplies a word from each diagnostic and exercises both modes. The comparison at lines 862–900 checks the diagnostic and trace separately. Short fixed collisions can trigger a warning. No such warning appeared.
- The trace checks at lines 437–474 and 913–926 use synthetic filenames, names and external exceptions. The marker test at lines 904–910 checks a second replacement. The configuration checks include file and output sinks at `tests/test_cli_config.py:200`.

No unresolved debt markers, declared shell probes, pending human checks or new advisories surfaced.

## Commands

I ran `env HF_HUB_OFFLINE=1 uv run --offline pytest -q` with these arguments.

- `tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_every_registered_command_has_an_error_case tests/test_cli_errors.py::test_route_provider_collision tests/test_cli_batches.py` — 75 passed.
- `tests/test_cli_errors.py tests/test_gdrive.py -k 'test_parse_collision or test_empty_transcript_collision or test_provider_explanation_collision or test_provider_message_collision or test_trace_fields or test_diagnostic_fields or test_control_character_in_filename or test_drive_without_extra_is_one_error_line'` — 63 passed.
- `tests/test_cli_errors.py -k fixed_diagnostic` — 636 passed.
- `tests/test_cli_sync.py tests/test_ingest_markdown.py -k markdown` — 56 passed.
- `tests/test_cli_config.py -k 'secret or missing'` — 13 passed.
- `tests/test_cli_errors.py -k 'drive or marker_collision or trace_boundary_collision or variable_diagnostic_collision'` — 45 passed.

- `env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q` — 3,679 passed, 5 deselected, 1 xfailed in 346.63 seconds.
- `env HF_HUB_OFFLINE=1 uv run --offline ruff check .` — passed.
- `env OPENSPEC_TELEMETRY=0 openspec validate --all --strict` — 26 passed.

I compared the Python syntax tree of `ERRORS` using `git show` and `ast.dump`. All 28 rows matched `917e865` (approved table) and `4949881` (handoff). The following checks returned zero.

- `git diff --check 2f1ba49 HEAD`
- `git diff --exit-code f65123d HEAD -- src tests openspec README.md`
- `git diff --exit-code 4949881 HEAD -- '*markdown*' '*Markdown*' .planning/phases/75-markdown-transcripts`
- `git diff --exit-code 8f1ea68 HEAD -- openspec`

The path comparison against the handoff showed only additions for verification records 06–10. All earlier records matched. The phase-local report uses its own path. The shared planning slot covers state, roadmap and requirements changes.

_Verifier: gsd-verifier_
