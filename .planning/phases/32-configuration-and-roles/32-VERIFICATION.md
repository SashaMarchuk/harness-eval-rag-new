---
phase: 32-configuration-and-roles
verified: 2026-12-10T13:07:14Z
status: passed
score: 11/11
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 11/11
  gaps_closed: [CFG-001 global CLI config validation, CFG-001 printable YAML scalar key identity]
  gaps_remaining: []
  regressions: []
covered_files: [".planning/phases/32-configuration-and-roles/32-01-PLAN.md", ".planning/phases/32-configuration-and-roles/32-01-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-02-PLAN.md", ".planning/phases/32-configuration-and-roles/32-02-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-03-PLAN.md", ".planning/phases/32-configuration-and-roles/32-03-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-04-PLAN.md", ".planning/phases/32-configuration-and-roles/32-04-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-05-PLAN.md", ".planning/phases/32-configuration-and-roles/32-05-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-06-PLAN.md", ".planning/phases/32-configuration-and-roles/32-06-SUMMARY.md", "AGENTS.md", "README.md", "openspec/config.yaml", "pyproject.toml", "src/mnv/cli.py", "src/mnv/config.py", "tests/test_cli_config.py", "tests/test_cli_index.py", "tests/test_cli_ingest.py", "tests/test_config.py", "tests/test_config_docs.py", "tests/test_console_script.py", "uv.lock"]
covered_digest: "v4:sha256:c3af4744fb7345255f753c29921209e843cc6466fda8a7091bc562db8a4fdf2d"
---

# Phase 32 verification

Re-verified all eleven checks at `468f007` after the two CFG-001 failures recorded by the harness validator for `f8125a4`. The acceptance sources are [task group 1](../../../openspec/changes/add-providers-and-readers/tasks.md) and the [provider spec](../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md).

| Check | Verdict | Observed evidence |
| --- | --- | --- |
| CFG-001 lookup | Verified | `test_config_check_lookup_order` selected the explicit file, environment-selected file and working-directory file. The installed CLI also returned defaults with a clean environment. The index CLI checks explicit, environment and working-directory precedence, rejects invalid config before writing, and leaves the existing index byte-identical. Other command handlers are reached only after configuration validation. |
| CFG-001 scalar overrides | Verified | `test_model_override_without_declared_provider` and `test_timeout_override_and_typo` checked the model string, numeric timeout and exact misspelled path. The override loop explicitly excludes `MNV_CONFIG` and `MNV_EMBEDDER`. |
| CFG-001 diagnostic | Verified | Installed CLI checks returned 1 and exactly one error line naming `models.summarize.time.out_s` or `models.summarize.time out_s`. Line-break and escape-character variants produced a single safe diagnostic. The scalar regressions preserve the spellings of booleans, nulls, dates and ordinary numeric keys. An oversized hexadecimal key returns one diagnostic with no traceback. |
| CFG-001 reference | Verified | `test_readme_configuration_table_matches_loader` expanded the README table to individual role/provider fields, rejected duplicates and compared the defaults with the live schema. |
| CFG-002 defaults and disabled roles | Verified | `env -i .venv/bin/mnv config check` exited 0 with model2vec for embed and off for summarize, answer, judge and classify. Omitted-role and disabled-ingest tests passed, including exit 1, a single error naming the role and command, and unchanged storage. |
| CFG-003 secret handling | Verified | The installed CLI and in-process sink tests checked both output streams, captured logs and the full working-directory inventory for disclosure. Configured values used as all or part of a diagnostic key are masked, including credentials declared through overrides and numeric keys. Typed hexadecimal and binary representations and normalized environment override names are redacted. The tests also guarded against provider calls and subprocess launches. |
| CFG-003 missing variable | Verified | Single-role tests exercised complete and partial declarations. One missing variable produced exit 1 and one diagnostic naming its role and variable. |
| CFG-003 names across roles | Verified | With answer and classify missing and judge present, stdout included each variable name. Stderr identified both missing role/name pairs and the process exited 1. A partial answer declaration with a present variable also reports its name before the completeness error. No configured value appeared in either stream. |
| PyYAML | Verified | `pyproject.toml` pins PyYAML 6.0.4. The loader imported it in the frozen environment. `uv lock --offline --check` exited 0. |
| Offline context | Verified | `git merge-base --is-ancestor e1bf095 HEAD` exited 0. Both context tests passed for optional providers, offline local embedders and the test/CI network-model and download policy. Offline hash ingest passed. |
| Requested regressions | Verified | The final focused regression selection passed 20 cases covering the two validator findings and the encoded credential cases from the independent code review. |

## Execution evidence

- Independent GSD phase verification passed all 128 focused offline tests at `468f007`.
- The full offline frozen suite passed 810 tests, with four opt-in model tests deselected. Ruff, offline lock consistency, strict OpenSpec validation and branch whitespace checks passed.
- The separate GSD code reviewer re-reviewed exact source commit `468f007` and found no open issues. See [the review record](32-REVIEW.md).

## Handoff

Update draft PR #79 with this source tree and rerun independent harness validation. The protected dependency files match the owner's approval at `d94716d`. The owner controls the merge.
