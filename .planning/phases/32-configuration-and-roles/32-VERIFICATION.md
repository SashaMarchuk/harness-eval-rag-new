---
phase: 32-configuration-and-roles
verified: 2026-12-10T13:22:58Z
status: passed
score: 11/11
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 11/11
  gaps_closed: [CFG-001 superseded credential reservations, CFG-003 opaque effective credentials, CFG-001 oversized numeric key identity]
  gaps_remaining: []
  regressions: []
covered_files: [".planning/phases/32-configuration-and-roles/32-01-PLAN.md", ".planning/phases/32-configuration-and-roles/32-01-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-02-PLAN.md", ".planning/phases/32-configuration-and-roles/32-02-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-03-PLAN.md", ".planning/phases/32-configuration-and-roles/32-03-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-04-PLAN.md", ".planning/phases/32-configuration-and-roles/32-04-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-05-PLAN.md", ".planning/phases/32-configuration-and-roles/32-05-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-06-PLAN.md", ".planning/phases/32-configuration-and-roles/32-06-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-07-PLAN.md", ".planning/phases/32-configuration-and-roles/32-07-SUMMARY.md", "AGENTS.md", "README.md", "openspec/config.yaml", "pyproject.toml", "src/mnv/cli.py", "src/mnv/config.py", "tests/test_cli_config.py", "tests/test_cli_index.py", "tests/test_cli_ingest.py", "tests/test_config.py", "tests/test_config_docs.py", "tests/test_console_script.py", "uv.lock"]
covered_digest: "v4:sha256:23b93726cc4eea8a2729146a7ac8f606b8825526236e0aeb97cc851657453727"
---

# Phase 32 verification

Re-verified all eleven checks at `4ea63f9` after the three CFG-001 and CFG-003 failures recorded by the harness validator for `f4c1adf`. The acceptance sources are [task group 1](../../../openspec/changes/add-providers-and-readers/tasks.md) and the [provider spec](../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md).

| Check | Verdict | Observed evidence |
| --- | --- | --- |
| CFG-001 lookup | Verified | `test_config_check_lookup_order` selected the explicit file, environment-selected file and working-directory file. The installed CLI also returned defaults with a clean environment. The index CLI checks explicit, environment and working-directory precedence, rejects invalid config before writing, and leaves the existing index byte-identical. Other command handlers are reached only after configuration validation. |
| CFG-001 scalar overrides | Verified | `test_model_override_without_declared_provider` and `test_timeout_override_and_typo` checked the model string, numeric timeout and exact misspelled path. Replacing a credential reference or its role releases the old name for legitimate scalar overrides. The validator's exact same-role example now applies the integer timeout 30. The two reserved selectors remain excluded. |
| CFG-001 diagnostic | Verified | Installed CLI checks returned 1 and exactly one error line naming `models.summarize.time.out_s` or `models.summarize.time out_s`. Line-break and escape-character variants produced a single safe diagnostic. The scalar regressions preserve the spellings of booleans, nulls, dates and ordinary numeric keys. Two distinct oversized hexadecimal keys kept their original spellings in one-line diagnostics despite the Python decimal conversion limit. Credential matches remain masked. |
| CFG-001 reference | Verified | `test_readme_configuration_table_matches_loader` expanded the README table to individual role/provider fields, rejected duplicates and compared the defaults with the live schema. |
| CFG-002 defaults and disabled roles | Verified | `env -i .venv/bin/mnv config check` exited 0 with model2vec for embed and off for summarize, answer, judge and classify. Omitted-role and disabled-ingest tests passed, including exit 1, a single error naming the role and command, and unchanged storage. |
| CFG-003 secret handling | Verified | The installed CLI and in-process sink tests checked both output streams, captured logs and the full working-directory inventory for disclosure. Configured values used as all or part of a diagnostic key are masked, including credentials declared through overrides and numeric keys. Typed hexadecimal and binary representations and normalized environment override names are redacted. A malformed or reference-shaped effective credential remains opaque across roles and environment orders. Previously displaced references protect diagnostic output and the legacy embedder selector. No credential value was printed. |
| CFG-003 missing variable | Verified | Single-role tests exercised complete and partial declarations. One missing variable produced exit 1 and one diagnostic naming its role and variable. |
| CFG-003 names across roles | Verified | With answer and classify missing and judge present, stdout included each variable name. Stderr identified both missing role/name pairs and the process exited 1. A partial answer declaration with a present variable also reports its name before the completeness error. No configured value appeared in either stream. |
| PyYAML | Verified | `pyproject.toml` pins PyYAML 6.0.4. The loader imported it in the frozen environment. `uv lock --offline --check` exited 0. |
| Offline context | Verified | `git merge-base --is-ancestor e1bf095 HEAD` exited 0. Both context tests passed for optional providers, offline local embedders and the test/CI network-model and download policy. Offline hash ingest passed. |
| Requested regressions | Verified | Fifteen selected cases cover the validator findings and the chained reference and legacy selector issues from independent review. |

## Execution evidence

- Independent GSD Phase 32 verification passed all 142 focused offline tests on source commit `4ea63f9`. The exact validator reproductions passed, and separate spot checks covered chained ownership, the legacy selector and oversized numeric credential redaction.
- The full offline frozen suite passed 824 tests, with four opt-in model tests deselected. Ruff, offline lock consistency, strict OpenSpec validation and the branch whitespace check passed.
- Independent source review was clean at `4ea63f9`. See [the review record](32-REVIEW.md).

## Handoff

Push the reviewed source and evidence to draft PR #79 against `main` before requeuing ticket #73. Leave the PR in draft pending the fresh validator verdict and CI. The dependency files remain identical to the approved revision `d94716d`.
