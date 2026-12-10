---
phase: 32-configuration-and-roles
verified: 2026-12-10T12:39:00Z
status: passed
score: 11/11
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 8/11
  gaps_closed: [CFG-001 unknown-key diagnostic, CFG-003 role variable names, requested regression coverage]
  gaps_remaining: []
  regressions: []
covered_files: [".planning/phases/32-configuration-and-roles/32-01-PLAN.md", ".planning/phases/32-configuration-and-roles/32-01-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-02-PLAN.md", ".planning/phases/32-configuration-and-roles/32-02-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-03-PLAN.md", ".planning/phases/32-configuration-and-roles/32-03-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-04-PLAN.md", ".planning/phases/32-configuration-and-roles/32-04-SUMMARY.md", "AGENTS.md", "README.md", "openspec/config.yaml", "pyproject.toml", "src/mnv/cli.py", "src/mnv/config.py", "tests/test_cli_config.py", "tests/test_cli_ingest.py", "tests/test_config.py", "tests/test_config_docs.py", "tests/test_console_script.py", "uv.lock"]
covered_digest: "v4:sha256:6b99029aff6da9f80133817c38f6f93f8bc4cfac1c066d83720768f52e7b82ae"
---

# Phase 32 verification

Verified all eleven checks at `a4494b7`, including the corrections in `97aa87d`. The acceptance sources are [task group 1](../../../../openspec/changes/add-providers-and-readers/tasks.md) and the [provider spec](../../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md).

| Check | Verdict | Observed evidence |
| --- | --- | --- |
| CFG-001 lookup | Verified | `test_config_check_lookup_order` selected the explicit file, environment-selected file and working-directory file. The installed CLI also returned defaults with a clean environment. |
| CFG-001 scalar overrides | Verified | `test_model_override_without_declared_provider` and `test_timeout_override_and_typo` checked the model string, numeric timeout and exact misspelled path. The override loop explicitly excludes `MNV_CONFIG` and `MNV_EMBEDDER`. |
| CFG-001 diagnostic | Verified | Installed CLI checks returned 1 and exactly one error line naming `models.summarize.time.out_s` or `models.summarize.time out_s`. Line-break and escape-character variants produced a single safe diagnostic. All four checks compared the entire output and excluded the supplied value. |
| CFG-001 reference | Verified | `test_readme_configuration_table_matches_loader` expanded the README table to individual role/provider fields, rejected duplicates and compared the defaults with the live schema. |
| CFG-002 defaults and disabled roles | Verified | `env -i .venv/bin/mnv config check` exited 0 with model2vec for embed and off for summarize, answer, judge and classify. Omitted-role and disabled-ingest tests passed, including exit 1, a single error naming the role and command, and unchanged storage. |
| CFG-003 secret handling | Verified | The installed CLI and in-process sink tests checked both output streams, captured logs and the full working-directory inventory for disclosure. Config check only tested membership of the named variables. The tests also guarded against provider calls and subprocess launches. |
| CFG-003 missing variable | Verified | Single-role tests exercised complete and partial declarations. One missing variable produced exit 1 and one diagnostic naming its role and variable. |
| CFG-003 names across roles | Verified | With answer and classify missing and judge present, stdout included each variable name. Stderr identified both missing role/name pairs and the process exited 1. The set variable's value appeared in neither stream. |
| PyYAML | Verified | `pyproject.toml` pins PyYAML 6.0.4. The loader imported it in the frozen environment. `uv lock --offline --check` exited 0. |
| Offline context | Verified | `git merge-base --is-ancestor e1bf095 HEAD` exited 0. Both context tests passed for optional providers, offline local embedders and the test/CI network-model and download policy. Offline hash ingest passed. |
| Requested regressions | Verified | The two regression functions in `tests/test_cli_config.py` ran five cases against the console entry point. Both literal key spellings and multiple roles with an earlier missing variable were exercised. |

## Execution evidence

- `uv run --offline --frozen pytest -q tests/test_cli_config.py::test_config_check_keeps_unknown_key_diagnostic_on_one_line tests/test_cli_config.py::test_config_check_reports_all_role_variables_when_earlier_one_is_missing` passed all 5 cases.
- `uv run --offline --frozen pytest -q tests/test_cli_config.py tests/test_config.py tests/test_config_docs.py tests/test_cli_ingest.py` passed all 87 cases.
- GSD verified all eight artifact declarations across four plans. For the five links its path matcher missed, source inspection and the passing checks traced the installed CLI to `load_config`, role declarations to variable presence and output, and the selected embedder to `store.ingest`. The lock check tied the manifest to its resolution. The documentation test imported the runtime schema directly.
- The verification worker also ran `uv run --frozen pytest -q` (785 passed, 4 model tests deselected), `uv run --frozen ruff check .` and `openspec validate add-providers-and-readers --strict`. All exited 0.
- No phase probe scripts, unresolved debt markers, or deferred human checks surfaced. There are no new advisories.

## Notes

Owner review of `pyproject.toml` and `uv.lock` belongs to PR review. The subsequent shipping step owns the PR against `main`, the test results in its description and keeping #73 open through review and merge.
