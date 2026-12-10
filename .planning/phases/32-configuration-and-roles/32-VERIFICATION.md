---
phase: 32-configuration-and-roles
verified: 2026-12-10T12:24:22Z
status: gaps_found
score: 8/11
re_verification:
  previous_status: gaps_found
  previous_score: 8/10
  gaps_closed: []
  gaps_remaining: [CFG-001 unknown-key diagnostic, CFG-003 role variable names]
  regressions: []
behavior_unverified: 0
overrides_applied: 0
covered_files: [".planning/phases/32-configuration-and-roles/32-01-PLAN.md", ".planning/phases/32-configuration-and-roles/32-01-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-02-PLAN.md", ".planning/phases/32-configuration-and-roles/32-02-SUMMARY.md", ".planning/phases/32-configuration-and-roles/32-03-PLAN.md", ".planning/phases/32-configuration-and-roles/32-03-SUMMARY.md", "AGENTS.md", "README.md", "openspec/config.yaml", "pyproject.toml", "src/mnv/cli.py", "src/mnv/config.py", "tests/test_cli_config.py", "tests/test_cli_ingest.py", "tests/test_config.py", "tests/test_config_docs.py", "tests/test_console_script.py", "uv.lock"]
covered_digest: "v4:sha256:0d34c25cd3c8aa28ac1709503b516b61afb60d4696302178edfdd82dcf005734"
gaps:
  - truth: CFG-001 unknown-key diagnostic
    status: failed
    reason: Two distinct unknown YAML keys produce the same placeholder.
    artifacts:
      - path: src/mnv/config.py
        issue: _key_path replaces printable string keys containing dots or spaces.
    missing: ["A diagnostic identifying the actual unknown key."]
  - truth: CFG-003 role variable names
    status: failed
    reason: A missing variable suppresses the names required by other roles.
    artifacts:
      - path: src/mnv/cli.py
        issue: _run_config_check returns before the role listing.
      - path: src/mnv/config.py
        issue: validate_environment raises on its first missing name.
    missing: ["Visibility of every configured role's required variable names when a variable is unset."]
  - truth: Regression coverage requested on ticket 73
    status: failed
    reason: The test suite has no regression cases for the two key spellings or an earlier missing variable across roles.
    artifacts:
      - path: tests/test_cli_config.py
        issue: The existing diagnostic and missing-variable cases do not exercise these inputs.
    missing: ["Coverage of both printable key spellings and multiple roles with an earlier missing variable."]
---

# Phase 32 verification

Both CLI failures reproduced at `5d63465`. Comparing this commit with the previously tested implementation at `b669eec` showed that only this report had changed. The acceptance source is [group 1](../../../../openspec/changes/add-providers-and-readers/tasks.md) and its [provider spec](../../../../openspec/changes/add-providers-and-readers/specs/providers/spec.md).

| Check | Result | Evidence |
| --- | --- | --- |
| CFG-001 lookup | Verified | Installed CLI test `test_config_check_lookup_order` selected the flag, environment, and working-directory files in turn. |
| CFG-001 typed overrides and ordinary typo | Verified | `test_model_override_without_declared_provider`, `test_timeout_override_and_typo` and the installed diagnostic test exercised the model string, integer timeout and misspelled field. The loader explicitly excludes both reserved variables from ordinary overrides. |
| CFG-001 unknown keys | Failed | Dotted and space-containing keys lose their identity. See reproduction below. |
| CFG-001 reference table | Verified | `test_readme_configuration_table_matches_loader` compared every documented path, role, provider and default against the runtime schema. |
| CFG-002 defaults and disabled roles | Verified | The installed CLI printed model2vec for embed and off for four roles. Tests covered omitted roles, hash ingest and an off-role diagnostic identifying ingest and embed with exit 1 and no store mutation. |
| CFG-003 non-disclosure | Verified for tested sinks | `test_config_check_secret_sinks` checked process output, captured logs, exceptions and the working-directory inventory. Tests covered valid, missing, malformed, inline and environment-override cases. A check with complete declarations prints variable names. |
| CFG-003 missing secret scenario | Verified | The complete and partial single-role cases produced one error naming the role and missing variable and exited 1. |
| CFG-003 names across roles | Failed | The second role and its variable disappear from the output when both variables are unset. See reproduction below. |
| PyYAML dependency | Verified | `pyproject.toml` pins PyYAML 6.0.4, the frozen environment loaded YAML and `uv lock --offline --check` succeeded. |
| Offline context | Verified | Owner commit `e1bf095` is an ancestor of HEAD. Both context tests passed against `AGENTS.md` and `openspec/config.yaml`, including model optionality, local offline execution and model network/download restrictions for CI and tests. |
| Requested regression tests | Failed | The existing cases in `tests/test_config.py` and `tests/test_cli_config.py` omit both printable key spellings and the multi-role missing-variable case. No tests changed after the prior verification. |

## Reproductions

1. Pipe `models: {summarize: {"time.out_s": 30}}` to `env -i .venv/bin/mnv --config /dev/stdin config check`. It exits 1 with `mnv: error: unknown key models.summarize.<invalid key>`. Replacing the dot with a space produces the identical diagnostic.
2. Pass the following YAML to the same command with an empty environment. It exits 1 and prints only `mnv: error: models.answer requires environment variable ANSWER_ENV`. There is no output for judge.

```yaml
models:
  answer: {type: openai, model: example, base_url: local, api_key_env: ANSWER_ENV}
  judge: {type: openai, model: example, base_url: local, api_key_env: JUDGE_ENV}
```

## Execution and wiring

The re-verification invoked the installed CLI with each input above. Both unknown keys produced one stderr line and exit 1, and neither diagnostic included the key. Repeating the two-role check with only the judge variable set still omitted its name. The process returned 1 and disclosed no test value in either stream. No additional advisory or human-verification items arose.

`uv run --offline --frozen pytest -q tests/test_{cli_config,config,config_docs,cli_ingest}.py` passed all 82 tests. Neither failing reproduction appears in that set.

GSD found all seven planned artifacts. Manual inspection resolved the five links its path matcher missed. The installed entry point calls `main`, config check loads the selected YAML and overlays environment scalars, and CLI output iterates the resulting role declarations. Ingest passes the selected embedder to `mnv.store.ingest`. Documentation tests import the schema and read both project context files. The lock check verified the dependency link. No phase probe scripts, unresolved debt markers or deferred human checks were found.

The full offline run (`UV_OFFLINE=1 uv run pytest -q`) passed 780 tests with 4 deselected. `UV_OFFLINE=1 uv run ruff check .` passed.
