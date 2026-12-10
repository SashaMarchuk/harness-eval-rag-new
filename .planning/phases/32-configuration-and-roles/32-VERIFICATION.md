---
phase: 32-configuration-and-roles
verified: 2026-12-10T14:19:15Z
status: passed
score: 11/11
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: passed
  previous_score: 11/11
  gaps_closed: [CFG-003 credential disclosure in successful ingest, CFG-001 escaped control-key identity]
  gaps_remaining: []
  regressions: []
covered_files: [".planning/phases/32-configuration-and-roles/32-01-PLAN.md", ".planning/phases/32-configuration-and-roles/32-01-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-02-PLAN.md", ".planning/phases/32-configuration-and-roles/32-02-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-03-PLAN.md", ".planning/phases/32-configuration-and-roles/32-03-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-04-PLAN.md", ".planning/phases/32-configuration-and-roles/32-04-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-05-PLAN.md", ".planning/phases/32-configuration-and-roles/32-05-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-06-PLAN.md", ".planning/phases/32-configuration-and-roles/32-06-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-07-PLAN.md", ".planning/phases/32-configuration-and-roles/32-07-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-08-PLAN.md", ".planning/phases/32-configuration-and-roles/32-08-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-09-PLAN.md", ".planning/phases/32-configuration-and-roles/32-09-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-10-PLAN.md", ".planning/phases/32-configuration-and-roles/32-10-SUMMARY.md", "AGENTS.md", "README.md", "openspec/config.yaml", "pyproject.toml", "src/mnv/cli.py", "src/mnv/config.py", "tests/test_cli_config.py", "tests/test_cli_index.py", "tests/test_cli_ingest.py", "tests/test_cli_search.py", "tests/test_cli_semantic.py", "tests/test_cli_serve.py", "tests/test_config.py", "tests/test_config_docs.py", "tests/test_console_script.py", "uv.lock"]
covered_digest: "v4:sha256:f8875a01e2b29732c367e20433a64c5a935899481a367ae56515e0b1b2381e8c"
---

# Phase 32 verification

Re-verified all eleven checks at `32da82c` after the CFG-001 and CFG-003 findings recorded by the harness validator for `59ad6d8`. The acceptance sources are [task group 1](../../../openspec/changes/add-providers-and-readers/tasks.md) and the [provider spec](../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md).

| Check | Verdict | Observed evidence |
| --- | --- | --- |
| CFG-001 lookup | Verified | `test_config_check_lookup_order` selected the explicit file, environment-selected file and working-directory file. The installed CLI also returned defaults with a clean environment. The index CLI checks explicit, environment and working-directory precedence, rejects invalid config before writing, and leaves the existing index byte-identical. Other command handlers are reached only after configuration validation. |
| CFG-001 scalar overrides | Verified | `test_model_override_without_declared_provider` and `test_timeout_override_and_typo` checked the model string, numeric timeout and exact misspelled path. Replacing a credential reference or its role releases the old name for legitimate scalar overrides. The validator's exact same-role example now applies the integer timeout 30. The two reserved selectors remain excluded. |
| CFG-001 diagnostic | Verified | Printable spellings and oversized numeric keys retain their identity. Unknown string keys containing a tab, a line break, escape, or other control character are identified with one escaped spelling. Configured credentials are redacted before or after escaping. |
| CFG-001 reference | Verified | `test_readme_configuration_table_matches_loader` expanded the README table to individual role/provider fields, rejected duplicates and compared the defaults with the live schema. |
| CFG-002 defaults and disabled roles | Verified | `env -i .venv/bin/mnv config check` exited 0 with model2vec for embed and off for summarize, answer, judge and classify. Omitted-role and disabled-ingest tests passed, including exit 1, a single error naming the role and command, and unchanged storage. |
| CFG-003 secret handling | Verified | Shared CLI formatting protects usage, error and success output. Successful ingest masks a credential-bearing destination while preserving exit 0, the actual file and stored transcript data. The final buffer is checked for credential collisions with markers and line boundaries. |
| CFG-003 missing variable | Verified | Single-role tests exercised complete and partial declarations. One missing variable produced exit 1 and one diagnostic naming its role and variable. |
| CFG-003 names across roles | Verified | With answer and classify missing and judge present, stdout included each variable name. Stderr identified both missing role/name pairs and the process exited 1. A partial answer declaration with a present variable also reports its name before the completeness error. No configured value appeared in either stream. |
| PyYAML | Verified | `pyproject.toml` pins PyYAML 6.0.4. The loader imported it in the frozen environment. `uv lock --offline --check` exited 0. |
| Offline context | Verified | `git merge-base --is-ancestor e1bf095 HEAD` exited 0. Both context tests passed for optional providers, offline local embedders and the test/CI network-model and download policy. Offline hash ingest passed. |
| Requested regressions | Verified | The final targeted selection passed 23 cases covering control keys, successful ingest summaries, unaffected role names and safe redaction markers. |

## Execution evidence

- Independent GSD Phase 32 verification passed all 251 focused offline tests on exact source commit `32da82c`. Direct installed CLI probes confirmed the destination and control-key fixes and the final output-boundary cases.
- The final full offline frozen suite passed 866 tests, with four opt-in model tests deselected. An earlier candidate run hit the MCP queue-timeout assertion while other checks ran. The final run passed it without test or harness changes.
- Ruff, offline lock consistency, strict OpenSpec validation and branch whitespace checks passed.
- Independent source review was clean at `32da82c`, with all 21 tests in the reviewer's targeted selection passing. See [the review record](32-REVIEW.md).

## Handoff

Publish the reviewed tree and verified results to draft PR #79, then requeue #73 for fresh validation. Keep the PR in draft pending validator and CI results. The dependency files remain identical to the approved revision `d94716d`.
