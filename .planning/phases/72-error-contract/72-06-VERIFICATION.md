---
phase: 72-error-contract
verified: 2026-12-27T17:55:40Z
status: gaps_found
score: 3/4 must-haves verified
covered_files: [".planning/phases/72-error-contract/72-01-PLAN.md",".planning/phases/72-error-contract/72-01-SUMMARY.md",".planning/phases/72-error-contract/72-02-PLAN.md",".planning/phases/72-error-contract/72-02-SUMMARY.md",".planning/phases/72-error-contract/72-03-PLAN.md",".planning/phases/72-error-contract/72-03-SUMMARY.md","README.md","openspec/changes/first-answer-in-minutes/specs/onboarding/spec.md","openspec/changes/first-answer-in-minutes/specs/sources/spec.md","openspec/specs/providers/spec.md","src/mnv/admin_cli.py","src/mnv/build.py","src/mnv/catalog.py","src/mnv/catalog_keys.py","src/mnv/cli.py","src/mnv/command_provider.py","src/mnv/config.py","src/mnv/diagnostics.py","src/mnv/docx_text.py","src/mnv/embeddings.py","src/mnv/enrich.py","src/mnv/enrich_store.py","src/mnv/eval.py","src/mnv/find.py","src/mnv/gdrive.py","src/mnv/help_cli.py","src/mnv/index.py","src/mnv/ingest.py","src/mnv/manifest.py","src/mnv/markdown.py","src/mnv/mcp_config.py","src/mnv/mcp_server.py","src/mnv/openai_embeddings.py","src/mnv/provider_json.py","src/mnv/providers.py","src/mnv/retrieval_eval.py","src/mnv/review.py","src/mnv/role_chat.py","src/mnv/routing.py","src/mnv/search.py","src/mnv/semantic.py","src/mnv/show.py","src/mnv/sources.py","src/mnv/store.py","src/mnv/summary_eval.py","src/mnv/upload.py","tests/test_build_concurrency.py","tests/test_build_lifecycle.py","tests/test_cli_add.py","tests/test_cli_batches.py","tests/test_cli_config.py","tests/test_cli_errors.py","tests/test_cli_find.py","tests/test_cli_index.py","tests/test_cli_ingest.py","tests/test_cli_route_review.py","tests/test_cli_search.py","tests/test_cli_semantic.py","tests/test_cli_serve.py","tests/test_cli_show.py","tests/test_cli_sync.py","tests/test_collections_config.py","tests/test_console_script.py","tests/test_duplicates.py","tests/test_enrich_publication.py","tests/test_eval.py","tests/test_gdrive.py","tests/test_retrieval_compare.py","tests/test_routing.py","tests/test_sources_config.py"]
covered_digest: "v4:sha256:53bab00741198383dd067433db24c46c0ba97793ea7b1eeb314cb95cf7ef045d"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/4
  gaps_closed: ["Drive setup explanation in both modes"]
  gaps_remaining: ["Build staging explanation and collision coverage"]
  regressions: []
gaps:
  - truth: "Plan 03 task 2 (ONB-003, CFG-003, ticket 227 comment 1)"
    status: failed
    reason: "The nine-character synthetic value directory masks the entire staging explanation in both modes."
    artifacts:
      - path: src/mnv/build.py
        issue: "Line 755 raises a fixed message. Line 800 supplies its plain strerror as a variable field."
      - path: tests/test_cli_errors.py
        issue: "The collector at lines 741–768 skips this OSError. The explicit cases omit it."
    missing:
      - "Keep the staging explanation structured through the store wrapper and exercise it in the generic test."
---

# Phase 72 — Error contract

Ticket 227 (Drive diagnostic) closes the gap in the fifth report. The same failure appears in the build command. The previous handoff was `4949881` (third correction). I verified `effa90a` (review fixes). No override or later phase covers the build failure.

## Observable checks

| Check | Result | Evidence |
| --- | --- | --- |
| Plan 01 check 1 (ONB-003) | Verified | All 56 table runs and the parser inventory passed. README line 540 matches the first row. The 28 rows match both baselines. |
| Plan 01 check 2 (SRC-003, COL-006, ENR-002) | Verified | All 12 batch cases passed. The fixtures checked progress, separate warnings and failure counts. |
| Plan 02 check 1 (ONB-003) | Verified | Four index runs passed. Both modes returned 1 and empty stdout. A matching folder became `<redacted>`. |
| Plan 02 check 2 and plan 03 (ONB-003, CFG-003) | Failed | Drive setup, readers, routing, providers and trace fields passed. The independent build probe lost the fixed explanation. |

## Independent CLI probes

I ran `uv run --offline python -I -c` in a temporary directory with an empty environment. I set `MNV_MODELS__ANSWER__API_KEY_ENV=TEST_KEY` and used a fresh project with `models: {embed: {type: hash}}`. I captured stdout and stderr separately for each call to `mnv.cli.main`.

### Drive

I added this source and set `TEST_DRIVE_KEY=missing.json`. I disabled the import with `sys.modules["google.auth.exceptions"] = None`.

```yaml
sources: {team: {type: gdrive, folder_ids: [root], credentials_env: TEST_DRIVE_KEY}}
```

I ran `sync` and `--debug sync` with `TEST_KEY` set to `probe`, `gdrive`, `settings` and `credentials`. All eight calls returned 1 with empty stdout. Default printed exactly this line. Debug added the handling point, traceback header, one frame at `cli.py:175` and `RuntimeError` before it.

```text
mnv: error: source team: needs the gdrive extra (uv sync --extra gdrive). Check the source settings and access.
```

The two `gdrive` matches come from the literal at `gdrive.py:82`. The import failed before any credential file access. The cases at `tests/test_cli_errors.py:829–834,880–911` also checked the name rejection and a matching name injected after validation. The latter yielded `source <redacted>:` in both modes. The download cases at lines 954–975 checked repeated values in a synthetic URL. Stdout contained only the marker. Stderr retained the source, file and repair with the reason masked. No leak appeared in these probes.

### Build failure

I used `collections: {team: {}}` in place of the Drive source. The following probe uses normal command dispatch. It simulates a failed macOS permissions change without running a subprocess.

```python
import contextlib, io, os, tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from mnv import build, cli

with tempfile.TemporaryDirectory() as temp:
    os.chdir(temp)
    os.environ.clear()
    os.environ["MNV_MODELS__ANSWER__API_KEY_ENV"] = "TEST_KEY"
    Path("mnv.yaml").write_text(
        "models: {embed: {type: hash}}\ncollections: {team: {}}\n"
    )
    with patch.object(build.sys, "platform", "darwin"), patch.object(
        build.subprocess, "run", return_value=SimpleNamespace(returncode=1)
    ):
        for value in ("probe", "directory", "staging"):
            os.environ["TEST_KEY"] = value
            for args in (["build"], ["--debug", "build"]):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    status = cli.main(args)
                print(status, repr(out.getvalue()), repr(err.getvalue()))
```

All six calls returned 1 with empty stdout. Default printed one line. Debug added the same handling point and traceback as sync. The control produced this line in both modes.

```text
mnv: error: cannot save index/team/layers.duckdb: cannot secure staging directory. Check the meeting and configuration.
```

With `directory` (nine characters), both modes produced this line instead.

```text
mnv: error: cannot save index/team/layers.duckdb: <redacted>. Check the meeting and configuration.
```

The fixed text originates in `build.py:755`. The wrapper at line 800 takes `exc.strerror` as a field. The batch handler at line 370 preserves that distinction. The renderer masks the entire field. No variable credential leaked. The seven-character `staging` match caused the same loss. I recorded it as a remark under the lead's threshold. The nine-character case blocks verification independently.

## Artifacts and wiring

GSD `verify.artifacts` passed both entries. `verify.key-links` reported 0/2 because it searched for literal target paths. Direct inspection and runtime tests verified both links.

- `gdrive.py:82` raises `DriveError` with a `Diagnostic`. `sources.py:481–482` nests the exception next to the source name. `diagnostics.py:35–46` unwraps the fixed template and masks data fields recursively. `cli.py:736–738` forwards the batch message to the error renderer.
- `tests/test_cli_errors.py:13,170–179` imports and calls `cli.main`. The generic test checks both modes and status, stdout and the diagnostic line. The trace checks inspect frame paths, names and exception labels.
- The Python syntax tree scan found 396 raises with expressions. Of 259 direct `Diagnostic` calls in raises, the collector excludes three internal or parser cases. The 256 remaining cases and 42 explicit cases gave 298 per mode. The generic test covers the four fixed client configuration errors at `mcp_config.py:38–48` through `cli.py:595–596`. The configuration reporter masks trace locations separately. The generic test misses the staging error because its last argument is a string and the collector's fallback list omits `OSError`.

The approval table matched by `ast.dump` against `git show 917e865:tests/test_cli_errors.py` (approved table) and `git show 4949881:tests/test_cli_errors.py` (handoff). All 18 historical phase files, including the screenshots, matched by blob. The Markdown reader, its tests and README matched the handoff. The Markdown tests and phase records matched the starting branch. The reader differences from the starting branch wrap existing errors in `Diagnostic`. The strict spec check included SRC-012 (Markdown opt-in).

No unresolved debt markers or declared shell probes surfaced. No human decision is pending. No unevidenced advisory findings.

## Commands

- `uv run --offline pytest -q tests/test_cli_errors.py::test_error_table tests/test_cli_errors.py::test_index_collision tests/test_cli_errors.py::test_every_registered_command_has_an_error_case tests/test_cli_errors.py::test_route_provider_collision tests/test_cli_batches.py` — 75 passed.
- `uv run --offline pytest -q tests/test_cli*.py tests/test*config*.py tests/test_command_provider.py tests/test_console_script.py` — 1,545 passed.
- `uv run --offline pytest -q tests/test_cli_errors.py tests/test_gdrive.py -k 'test_parse_collision or test_empty_transcript_collision or test_provider_explanation_collision or test_provider_message_collision or test_trace_fields or test_diagnostic_fields or test_control_character_in_filename or test_drive_without_extra_is_one_error_line'` — 59 passed.
- `uv run --offline pytest -q tests/test_cli_errors.py -k fixed_diagnostic` — 596 passed.
- `env HF_HUB_OFFLINE=1 UV_OFFLINE=1 uv run pytest -q` — 3,553 passed, five model tests deselected and one expected failure in 386.11 seconds.
- `uv run --offline ruff check .` — all checks passed.
- `OPENSPEC_TELEMETRY=0 openspec validate --all --strict` — 25 passed.
- `uv run --offline pytest -q tests/test_cli_errors.py tests/test_cli_config.py tests/test_cli_batches.py tests/test_cli_help.py tests/test_cli_route_review.py tests/test_cli_serve.py tests/test_cli_sync.py tests/test_enrich_cli.py tests/test_build.py tests/test_config.py tests/test_mcp_config.py tests/test_openai_provider.py tests/test_gdrive.py` — 1,134 passed.
- `uv run --offline pytest -q tests/test_cli_sync.py tests/test_ingest_markdown.py -k markdown` — 56 passed.
- `git diff --check 2f1ba49 HEAD` passed against the classification baseline.
- `git diff --exit-code f22d9a5 HEAD -- openspec` and `git diff --exit-code 2f1ba49 HEAD -- openspec tests/test_ingest_markdown.py .planning/phases/75-markdown-transcripts` returned zero.
- `git diff --exit-code 4949881 HEAD -- README.md src/mnv/markdown.py tests/test_ingest_markdown.py .planning/phases/75-markdown-transcripts` returned zero.
- `git diff --exit-code 4949881 HEAD -- .planning/phases/72-error-contract ":!.planning/phases/72-error-contract/72-03-PLAN.md" ":!.planning/phases/72-error-contract/72-03-REVIEW.md" ":!.planning/phases/72-error-contract/72-03-SUMMARY.md"` returned zero before this report.

_Verifier: gsd-verifier_
