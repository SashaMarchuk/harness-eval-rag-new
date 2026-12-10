---
phase: 32-configuration-and-roles
verified: 2026-12-10T12:54:18Z
status: passed
score: 11/11
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 8/11
  gaps_closed: [CFG-003 credential disclosure, CFG-003 incomplete role variable names, CFG-001 numeric keys]
  gaps_remaining: []
  regressions: []
covered_files: [".planning/phases/32-configuration-and-roles/32-01-PLAN.md", ".planning/phases/32-configuration-and-roles/32-01-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-02-PLAN.md", ".planning/phases/32-configuration-and-roles/32-02-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-03-PLAN.md", ".planning/phases/32-configuration-and-roles/32-03-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-04-PLAN.md", ".planning/phases/32-configuration-and-roles/32-04-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-05-PLAN.md", ".planning/phases/32-configuration-and-roles/32-05-SUMMARY.md", "AGENTS.md", "README.md", "openspec/config.yaml", "pyproject.toml", "src/mnv/cli.py", "src/mnv/config.py", "tests/test_cli_config.py", "tests/test_cli_ingest.py", "tests/test_config.py", "tests/test_config_docs.py", "tests/test_console_script.py", "uv.lock"]
covered_digest: "v4:sha256:eefc132c0523d1a1b54bdaa52d6d26d4427d856841ac19df39bf547191b313d3"
---

# Phase 32 verification

Re-verified all eleven checks at `21ac746`, including the second correction in `7df5bb1` and the oversized numeric case in `21ac746`. The acceptance sources are [task group 1](../../../openspec/changes/add-providers-and-readers/tasks.md) and the [provider spec](../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md).

| Check | Verdict | Observed evidence |
| --- | --- | --- |
| CFG-001 lookup | Verified | `test_config_check_lookup_order` selected the explicit file, environment-selected file and working-directory file. The installed CLI also returned defaults with a clean environment. |
| CFG-001 scalar overrides | Verified | `test_model_override_without_declared_provider` and `test_timeout_override_and_typo` checked the model string, numeric timeout and exact misspelled path. The override loop explicitly excludes `MNV_CONFIG` and `MNV_EMBEDDER`. |
| CFG-001 diagnostic | Verified | Installed CLI checks returned 1 and exactly one error line naming `models.summarize.time.out_s` or `models.summarize.time out_s`. Line-break and escape-character variants produced a single safe diagnostic. The numeric regressions name ordinary signed integers and floats. An oversized hexadecimal key returns one diagnostic with no traceback. |
| CFG-001 reference | Verified | `test_readme_configuration_table_matches_loader` expanded the README table to individual role/provider fields, rejected duplicates and compared the defaults with the live schema. |
| CFG-002 defaults and disabled roles | Verified | `env -i .venv/bin/mnv config check` exited 0 with model2vec for embed and off for summarize, answer, judge and classify. Omitted-role and disabled-ingest tests passed, including exit 1, a single error naming the role and command, and unchanged storage. |
| CFG-003 secret handling | Verified | The installed CLI and in-process sink tests checked both output streams, captured logs and the full working-directory inventory for disclosure. Configured values used as all or part of a diagnostic key are masked, including credentials declared through overrides and numeric keys. The tests also guarded against provider calls and subprocess launches. |
| CFG-003 missing variable | Verified | Single-role tests exercised complete and partial declarations. One missing variable produced exit 1 and one diagnostic naming its role and variable. |
| CFG-003 names across roles | Verified | With answer and classify missing and judge present, stdout included each variable name. Stderr identified both missing role/name pairs and the process exited 1. A partial answer declaration with a present variable also reports its name before the completeness error. No configured value appeared in either stream. |
| PyYAML | Verified | `pyproject.toml` pins PyYAML 6.0.4. The loader imported it in the frozen environment. `uv lock --offline --check` exited 0. |
| Offline context | Verified | `git merge-base --is-ancestor e1bf095 HEAD` exited 0. Both context tests passed for optional providers, offline local embedders and the test/CI network-model and download policy. Offline hash ingest passed. |
| Requested regressions | Verified | Nine new installed CLI cases cover secret collisions, numeric keys, incomplete roles and the oversized-key edge. The earlier five CLI regression cases still pass. |

## Execution evidence

- Nine new installed CLI regression cases passed.
- An independent GSD verifier ran the focused offline frozen configuration, documentation and ingest tests. All 96 passed. A separate installed CLI probe reproduced the original oversized input and confirmed exit 1 with empty stdout and one stderr line.
- The full offline frozen suite passed 794 tests, with four opt-in model cases deselected. Ruff, offline lock consistency, strict OpenSpec change validation and the branch whitespace check passed.
- The correction updates the diagnostic formatter and CLI reporting. The OpenSpec delta and dependency files retain their existing ticket revisions.

## Handoff

The draft PR against `main` will carry the actual test results. Ticket #73 proceeds to fresh harness validation after publication. The owner reviews `pyproject.toml` and `uv.lock` and controls the merge.
