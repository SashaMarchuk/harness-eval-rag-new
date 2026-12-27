---
phase: 72-error-contract
verified: 2026-12-27T20:50:51Z
status: gaps_found
score: 3/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md",".planning/phases/72-error-contract/72-03-PLAN.md",".planning/phases/72-error-contract/72-03-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/providers/spec.md","src/mnv/admin_cli.py","src/mnv/build.py","src/mnv/catalog.py","src/mnv/catalog_keys.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/doctor.py","src/mnv/docx_text.py","src/mnv/embeddings.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/gdrive.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/manifest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/provider_presets.py","src/mnv/providers.py","src/mnv/retrieval_eval.py","src/mnv/review.py","src/mnv/role_chat.py","src/mnv/routing.py","src/mnv/search.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/summary_eval.py","src/mnv/upload.py","tests/fixtures/provider_presets.json","tests/test_build_concurrency.py","tests/test_build_lifecycle.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_route_review.py","tests/test_cli_search.py","tests/test_cli_semantic.py","tests/test_cli_serve.py","tests/test_cli_show.py","tests/test_cli_sync.py","tests/test_collections_config.py","tests/test_console_script.py","tests/test_duplicates.py","tests/test_enrich_publication.py","tests/test_eval.py","tests/test_gdrive.py","tests/test_ingest_markdown.py","tests/test_provider_presets.py","tests/test_retrieval_compare.py","tests/test_routing.py","tests/test_sources_config.py"]
covered_digest: "v4:sha256:90287d96b39d6190da8edba91f1b3ec4cb72838d23a90841e61cc1dd327543cd"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 4/4
  gaps_closed: []
  gaps_remaining: [CFG-003]
  regressions: [CFG-003]
gaps:
  - truth: CFG-003
    status: failed
    reason: The debug trace exposed a synthetic credential spanning a frame name and the following exception label.
    artifacts:
      - path: src/mnv/cli.py
        issue: Lines 186–193 join independently filtered lines.
      - path: src/mnv/diagnostics.py
        issue: Line 100 checks one frame at a time.
    missing:
      - Check mixed matches across the assembled trace and cover the index failure in both modes.
---

# Phase 72 — Error contract

I verified ticket 227 (Drive diagnostics) at `f65123d` (latest review). The Drive checks passed. The index debug trace exposed a synthetic credential.

| Check | Result | Evidence |
| --- | --- | --- |
| Plans 01–03, ONB-003 | Verified | The 28 approved rows passed in both modes. The parser inventory and four index cases passed. |
| Plan 01, SRC-003, ENR-002, COL-006 | Verified | Twelve mixed batch cases passed. Tests checked failure counts, retained work and warnings. |
| Plans 02–03, ONB-003 | Verified | The offline Drive probes and 636 generic cases passed. No short-value masking warnings appeared. |
| Plans 02–03, CFG-003 | Failed | The 13 configuration checks passed. The independent index probe found a match across two trace lines. |

## Reproduction

I ran `env HF_HUB_OFFLINE=1 uv run --offline python -I -c` with this script in a temporary directory. This uses the real index handler.

```python
import os, tempfile, io, contextlib
from mnv import cli
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    open("mnv.yaml","w").write("models: {embed: {type: hash}}\n")
    os.environ.clear()
    os.environ.update(MNV_MODELS__ANSWER__API_KEY_ENV="TEST_KEY",TEST_KEY="index_folder\nIndexBuildError")
    for args in (["index","missing"],["--debug","index","missing"]):
        err,out=io.StringIO(),io.StringIO()
        with contextlib.redirect_stderr(err),contextlib.redirect_stdout(out):
            code=cli.main(args)
        print(args,code,len(out.getvalue()),os.environ["TEST_KEY"] in err.getvalue(),err.getvalue().splitlines()[-1])

```

Both calls returned 1 and zero stdout bytes. Both ended with `mnv: error: not a folder: missing. Check the input path and file permissions.` The stderr membership check returned False in default mode and True in debug mode.

The frame name comes from `code.co_name` in `diagnostics.py:91–100`. The real handler at `index.py:140–154` raises the exception. The newline and exception label are fixed. The frame name is a variable field. The lead's decisions in comments 22 and 27 cover fixed-only matches. This match includes the variable name. The eight-character threshold applies to excess masking only.

## Drive probes

I used the same isolated Python command and environment setup. I added `sources: {team: {type: gdrive, folder_ids: [root], credentials_env: TEST_DRIVE_KEY}}` to the hash configuration, set `TEST_DRIVE_KEY=missing.json` and set `sys.modules["google.auth.exceptions"] = None`. I ran `sync` and `--debug sync` with four synthetic values. All eight calls returned 1 with empty stdout.

The `gdrive` and `uv sync --extra gdrive` matches came entirely from fixed text. Both modes ended with this line.

```text
mnv: error: source team: needs the gdrive extra (uv sync --extra gdrive). Check the source settings and access.
```

For `source team` and `team: needs`, both modes replaced `team` with `<redacted>`. Neither credential appeared in stderr. The tests at `tests/test_cli_errors.py:930–953,995–1050` checked exact default stderr and the extra debug frames. The collector at lines 807–862 selects words from the source templates. The tests covered 318 cases twice.

## Artifacts and wiring

GSD `verify.artifacts` returned 3/3, 2/2 and 2/2. The `verify.key-links` matcher missed six Python references. Direct inspection confirmed each link.

- All three plans use `tests/test_cli_errors.py:174` to call `cli.main`. The inventory at line 154 checks commands registered by `cli.py:39,324`. The table at line 184 checks each expected exit code and message.
- `cli.py:49,159–161` calls `config.py:512` for field masking. `diagnostics.py:43–89` preserves nested fields and checks boundaries within each line.
- `gdrive.py:84` supplies the fixed explanation. `sources.py:481–482` nests the exception with the configured source name. `cli.py:217–242` renders the message and repair. The download path at `gdrive.py:195` uses a variable field for the external reason.

No unresolved debt markers, declared shell probes, overrides, new advisories or pending human checks surfaced.

## Checks

I ran `env HF_HUB_OFFLINE=1 uv run --offline pytest -q` with these arguments.

- `tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_every_registered_command_has_an_error_case tests/test_cli_errors.py::test_route_provider_collision tests/test_cli_batches.py` — 75 passed.
- `tests/test_cli_errors.py tests/test_gdrive.py -k 'test_parse_collision or test_empty_transcript_collision or test_provider_explanation_collision or test_provider_message_collision or test_trace_fields or test_diagnostic_fields or test_control_character_in_filename or test_drive_without_extra_is_one_error_line'` — 63 passed.
- `tests/test_cli_errors.py -k fixed_diagnostic` — 636 passed.
- `tests/test_cli_sync.py tests/test_ingest_markdown.py -k markdown` — 56 passed.
- `tests/test_cli_config.py -k 'secret or missing'` — 13 passed.
- `tests/test_cli_errors.py -k "drive or marker_collision or trace_boundary_collision or variable_diagnostic_collision"` — 45 passed.

The verification worker ran these checks.

- `env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q` — 3679 passed, 5 deselected, 1 xfailed in 362.67s.
- `env HF_HUB_OFFLINE=1 uv run --offline ruff check .` — passed.
- `env OPENSPEC_TELEMETRY=0 openspec validate --all --strict` — 26 passed.

I compared the syntax trees of `ERRORS` with `917e865` (approved table) and `4949881` (handoff). All 28 entries matched both revisions. These commands returned zero.

- `git diff --check 2f1ba49 HEAD`
- `git diff --exit-code 1a2fe22 HEAD -- .planning/phases/72-error-contract/*VERIFICATION.md`
- `git diff --exit-code 4949881 HEAD -- src/mnv/markdown.py tests/test_ingest_markdown.py .planning/phases/75-markdown-transcripts`
- `git diff --exit-code 8f1ea68 HEAD -- openspec`

_Verifier: gsd-verifier_
