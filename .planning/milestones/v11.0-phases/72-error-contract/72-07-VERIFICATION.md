---
phase: 72-error-contract
verified: 2026-12-27T18:12:48Z
status: passed
score: 4/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md",".planning/phases/72-error-contract/72-03-PLAN.md",".planning/phases/72-error-contract/72-03-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/providers/spec.md","src/mnv/admin_cli.py","src/mnv/build.py","src/mnv/catalog.py","src/mnv/catalog_keys.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/docx_text.py","src/mnv/embeddings.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/gdrive.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/manifest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/providers.py","src/mnv/retrieval_eval.py","src/mnv/review.py","src/mnv/role_chat.py","src/mnv/routing.py","src/mnv/search.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/summary_eval.py","src/mnv/upload.py","tests/test_build_concurrency.py","tests/test_build_lifecycle.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_route_review.py","tests/test_cli_search.py","tests/test_cli_semantic.py","tests/test_cli_serve.py","tests/test_cli_show.py","tests/test_cli_sync.py","tests/test_collections_config.py","tests/test_console_script.py","tests/test_duplicates.py","tests/test_enrich_publication.py","tests/test_eval.py","tests/test_gdrive.py","tests/test_retrieval_compare.py","tests/test_routing.py","tests/test_sources_config.py"]
covered_digest: "v4:sha256:1e360181630cc424c0f4cf1cfb301d74959381872c94595bd5ee17423b6d55ab"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed: ["Staging failure at build.py:756 and its collision coverage"]
  gaps_remaining: []
  regressions: []
---

# Phase 72 — Error contract

I verified ticket 227 (Drive diagnostic) at `b545373` (staging fix). This report follows `72-06-VERIFICATION.md`. The earlier Drive fix passed again. The staging failure also passed in both modes.

## Observable checks

| Check | Result | Evidence |
| --- | --- | --- |
| Plan 01, check 1 (ONB-003) | Verified | The 28 rows ran twice. The parser inventory passed. The first row matches README line 540. |
| Plan 01, check 2 (SRC-003, COL-006, ENR-002) | Verified | All 12 cases in `test_cli_batches.py` passed. |
| Plan 02, check 1 (ONB-003) | Verified | Four index cases passed. The matching folder became `<redacted>`. |
| Plan 02, check 2 and plan 03 (ONB-003, CFG-003) | Verified | The 600 collision runs and 14 independent calls passed. The staging explanation survived the nine-character collision. |

## Independent CLI probes

I ran `uv run --offline python -I -c` with a temporary working directory and an empty environment. I set `MNV_MODELS__ANSWER__API_KEY_ENV=TEST_KEY` and used `models: {embed: {type: hash}}` in `mnv.yaml`. I captured both streams separately around `cli.main`.

For `sync` I used this fixture and set `TEST_DRIVE_KEY=missing.json`. I set `sys.modules["google.auth.exceptions"] = None` before dispatch. The import failed before the client could open a file or contact Drive.

```yaml
sources: {team: {type: gdrive, folder_ids: [root], credentials_env: TEST_DRIVE_KEY}}
```

I set `TEST_KEY` to each of `probe`, `gdrive`, `settings` and `credentials`. All eight calls returned 1 and empty stdout. Each default run printed this single stderr line.

```text
mnv: error: source team: needs the gdrive extra (uv sync --extra gdrive). Check the source settings and access.
```

The two literal `gdrive` tokens came from the template at `gdrive.py:82`. The debug runs added four lines before the same diagnostic. I saw the handling point, traceback header, frame at `cli.py:175` and `RuntimeError`. The frame contained no configured value.

For `build` I replaced the source with `collections: {team: {}}`. I patched `build.sys.platform` to `darwin` and `build.subprocess.run` to return `SimpleNamespace(returncode=1)`. I repeated the previous probe with `probe`, `directory` and `staging`. All six calls returned 1 with empty stdout. Debug added the same four trace lines. The final line matched the control each time.

```text
mnv: error: cannot save index/team/layers.duckdb: cannot secure staging directory. Check the meeting and configuration.
```

## Artifacts and wiring

The GSD artifact check passed 2/2. The path matcher reported 0/2 links. I verified both through Python imports and runtime calls.

- `sources.py:481–482` catches `gdrive.DriveError` and preserves the nested exception. `diagnostics.py:35–46` renders the fixed templates and masks the source field. `cli.py:736–738` passes the message to the renderer. The source-name cases at `tests/test_cli_errors.py:900–928` checked configuration rejection and injection after validation. The latter produced `source <redacted>:` in both modes.
- `build.py:756` raises `StoreError` with a structured template. The path is its only field. The batch handler at line 370 retains the exception. The test at `tests/test_cli_errors.py:884–898` uses the collision as the index directory. The path became `<redacted>`. Both the nine-character and seven-character cases retained the explanation.
- `tests/test_cli_errors.py:172–180` calls `cli.main` and checks the code and stdout. The cases at lines 970–991 exercised a simulated download error with a repeated value in a URL. Both `key` and `credentials` yielded only `<redacted>` on stdout and a masked reason on stderr. The source, filename and repair survived. The trace checks at lines 433–468 tested frame names, paths and external exception names.
- I counted 396 raises with expressions in `src/mnv` using Python's syntax tree. Of 260 direct diagnostic raises, the collector at lines 742–783 excluded three internal or parser cases. It collected 257 cases, including `build:756`. The 43 explicit cases included the Drive import, provider factories, client configuration and parser paths. The generic test ran all 300 cases in both modes. The assertion at lines 791–822 allows a warning only for short collisions in fixed spans. No warning or variable leak appeared.

### Decision coverage

The GSD decision check could not parse the numbered context entries. I checked them directly. Batch tests covered the first decision. The independent calls and trace tests covered the second. The parser inventory and approved table covered the third.

### Preservation and scope

I compared `ERRORS` with Python's `ast.dump` against `917e865` (approved table) and `4949881` (handoff). Both matched. The 18 handoff phase files matched by Git diff. The README, Markdown reader, tests and phase records also matched the handoff. Two intervening OpenSpec commits covered the store proposal and Doctor output. The OpenSpec tree matched `8f1ea68` (Doctor update) and the Markdown files matched the classification baseline.

I found no unresolved debt markers in changed source and tests, no declared shell probes and no pending human checks. No advisory findings.

## Commands

The targeted runs used `env HF_HUB_OFFLINE=1 uv run --offline pytest -q` with these arguments.

- `tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_every_registered_command_has_an_error_case tests/test_cli_errors.py::test_route_provider_collision tests/test_cli_batches.py` — 75 passed.
- `tests/test_cli_errors.py tests/test_gdrive.py -k 'test_parse_collision or test_empty_transcript_collision or test_provider_explanation_collision or test_provider_message_collision or test_trace_fields or test_diagnostic_fields or test_control_character_in_filename or test_drive_without_extra_is_one_error_line'` — 59 passed.
- `tests/test_cli_errors.py -k fixed_diagnostic` — 600 passed.
- `tests/test_cli_sync.py tests/test_ingest_markdown.py -k markdown` — 56 passed.
- `tests/test_cli*.py tests/test*config*.py tests/test_command_provider.py tests/test_console_script.py` — 1,549 passed.
- `tests/test_cli_errors.py tests/test_cli_config.py tests/test_cli_batches.py tests/test_cli_help.py tests/test_cli_route_review.py tests/test_cli_serve.py tests/test_cli_sync.py tests/test_enrich_cli.py tests/test_build.py tests/test_config.py tests/test_mcp_config.py tests/test_openai_provider.py tests/test_gdrive.py` — 1138 passed.

The worker ran the full checks on the same revision.

- `uv run --offline pytest -q` — 3,557 passed, five deselected and one expected failure in 420.74 seconds.
- `uv run --offline ruff check .` — all checks passed.
- `openspec validate --all --strict` — 26 passed.
- `git diff --check 2f1ba49 HEAD` — clean.
- `git diff --exit-code 8f1ea68 HEAD -- openspec` — clean.
- `git diff --exit-code 4949881 HEAD -- README.md src/mnv/markdown.py tests/test_ingest_markdown.py .planning/phases/75-markdown-transcripts` — clean.
- `git diff --exit-code 4949881 HEAD -- .planning/phases/72-error-contract` with the four new plan, summary, review and verification files excluded — clean before this report.

_Verifier: gsd-verifier_
