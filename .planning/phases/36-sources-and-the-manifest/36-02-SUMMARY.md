---
phase: 36-sources-and-the-manifest
plan: "02"
subsystem: config
tags: [config, env-overrides, credentials, gdrive, readme]

requires:
  - phase: 36-sources-and-the-manifest
    provides: "36-01: `SourceConfig`, `SOURCE_COMMON_FIELDS`, `SOURCE_TYPE_FIELDS`, `source_fields`, `Config.validate_sources`, `mnv sync` for folder sources"
provides:
  - "`MNV_DATA_DIR` and `MNV_SOURCES__<NAME>__<FIELD>` environment overrides with CFG-001 diagnostics"
  - "`gdrive` source fields `folder_ids` (each `[A-Za-z0-9_-]+`) and `credentials_env`; `SourceConfig.folder_ids` and `SourceConfig.credentials_env`"
  - "`sources.*.credentials_env` handled as a credential reference (CFG-003), like `models.*.api_key_env`"
  - "`mnv config check` validates sources after the roles"
  - "README configuration table rows for `data_dir` and `sources.<name>.*`, checked against the loader's schema constants"
affects: [36-03, 36-04, 36-05]

actuals:
  tokens: 5471
  tasks: 3
  commits: 8
plan_head_before: e919bcf42d317fed58cf0bbd03e5c0a773853266
plan_head_after: efaee0fcbd2f8802354b0d70a8c5110b2bdc51ef

tech-stack:
  added: []
  patterns:
    - "Sources are built in three steps: `_file_sources` checks shape and keys and returns raw dicts; `_apply_overrides` merges overrides; `_build_sources` re-checks keys against the effective type, then checks values and applies defaults"
    - "Override field names are checked against every source field (`source_fields(None)`), because a `__TYPE` override sorts after `__PATH` and `__CREDENTIALS_ENV`"
    - "Credential metadata entries are tagged `(section, entry, key)`, so one replay covers `models` and `sources`"

key-files:
  created:
    - tests/test_sources_config.py
    - .planning/phases/36-sources-and-the-manifest/deferred-items.md
  modified:
    - src/mnv/config.py
    - src/mnv/cli.py
    - README.md
    - tests/test_config_docs.py

key-decisions:
  - "A file value that an override replaces is validated only after the merge, as for `models`. So `data_dir: 5` in the file with `MNV_DATA_DIR=store` loads."
  - "`source_fields()` tests membership in the `SOURCE_TYPES` tuple. So an unhashable raw `type`, seen by credential resolution before validation, counts as an unknown type instead of raising `TypeError`."
  - "The credential slot bound adds one slot per distinct source name, from the file or from credential-relevant overrides, times the number of `_env` source fields (one today)."
  - "`mnv sync` on a `gdrive` source is left to plan 36-05. The fix belongs in `sources.py`, outside this plan's files (see deferred-items.md)."
  - "An override source name that holds a credential value is refused with `invalid source name <redacted>`. A valid name is printed by later diagnostics, and the CLI's exact-case redaction misses the lower-cased form."

patterns-established:
  - "Override errors for sources: `invalid source name sources.<name>`, `sources[.<name>[.<field>]] does not accept a scalar override`, `unknown key <path>`, all through `_override_path`, so they get the same redaction as `models` paths"

requirements-completed: [SRC-001]

coverage:
  - id: D1
    description: "`MNV_SOURCES__TEAM__PATH=other` makes `mnv sync` read `other/`; `MNV_DATA_DIR=store` puts the manifest at `store/manifest.sqlite` and creates no `.mnv/`; overrides can create an undeclared source"
    requirement: SRC-001
    verification:
      - kind: integration
        ref: "tests/test_sources_config.py#test_source_path_override_reaches_sync"
        status: pass
      - kind: integration
        ref: "tests/test_sources_config.py#test_data_dir_override_moves_the_manifest"
        status: pass
      - kind: unit
        ref: "tests/test_sources_config.py#test_override_creates_an_undeclared_source"
        status: pass
    human_judgment: false
  - id: D2
    description: "Bad overrides give one error line that names the key: typo, scalar on `suffixes`, `folder_ids` or a mapping, bad source name, bad value, non-scalar value, bad type, extra path parts, empty or numeric `MNV_DATA_DIR`, `MNV_DATA_DIR__X`"
    requirement: SRC-001
    verification:
      - kind: unit
        ref: "tests/test_sources_config.py#test_invalid_source_override_names_the_key"
        status: pass
    human_judgment: false
  - id: D3
    description: "`gdrive` sources load `folder_ids` and `credentials_env`; invalid file values and cross-type keys name the key; the source name rule rejects `Team`, `a/b`, `a__b` and others; defaults are `{}`, `.mnv` and DEFAULT_SUFFIXES"
    requirement: SRC-001
    verification:
      - kind: unit
        ref: "tests/test_sources_config.py#test_drive_source_fields_load"
        status: pass
      - kind: unit
        ref: "tests/test_sources_config.py#test_invalid_source_values_name_the_key"
        status: pass
      - kind: unit
        ref: "tests/test_sources_config.py#test_source_name_rule"
        status: pass
      - kind: unit
        ref: "tests/test_sources_config.py#test_source_defaults"
        status: pass
    human_judgment: false
  - id: D4
    description: "`credentials_env` is a credential: an `MNV_`-named variable is not parsed as an override, its value is redacted from `mnv config check` errors, and a superseded reference releases the scalar override it shadowed"
    requirement: SRC-001
    verification:
      - kind: unit
        ref: "tests/test_sources_config.py#test_drive_source_fields_load"
        status: pass
      - kind: integration
        ref: "tests/test_sources_config.py#test_drive_credential_value_is_redacted"
        status: pass
      - kind: unit
        ref: "tests/test_sources_config.py#test_superseded_source_credential_reference_releases_scalar_override"
        status: pass
      - kind: unit
        ref: "tests/test_sources_config.py#test_source_name_holding_a_credential_is_redacted"
        status: pass
    human_judgment: false
  - id: D5
    description: "`validate_sources()` reports a missing `type`, `path`, `folder_ids` or `credentials_env`; `mnv config check` prints the five role lines, then exactly `mnv: error: missing required key sources.team.path`, and exits 1"
    requirement: SRC-001
    verification:
      - kind: unit
        ref: "tests/test_sources_config.py#test_validate_sources_reports_missing_keys"
        status: pass
      - kind: integration
        ref: "tests/test_sources_config.py#test_config_check_reports_incomplete_source"
        status: pass
      - kind: integration
        ref: "tests/test_cli_config.py#test_config_check_defaults"
        status: pass
    human_judgment: false
  - id: D6
    description: "The README configuration table lists `data_dir`, `sources` and every `sources.<name>.*` key with its default; the docs test derives those rows from DATA_DIR_DEFAULT, SOURCE_COMMON_FIELDS and SOURCE_TYPE_FIELDS"
    requirement: SRC-001
    verification:
      - kind: unit
        ref: "tests/test_config_docs.py#test_readme_configuration_table_matches_loader"
        status: pass
    human_judgment: false
  - id: D7
    description: "The README paragraph reads as plain English, in short sentences"
    verification: []
    human_judgment: true
    rationale: "Prose quality is a reading judgment; the docs test checks only the table rows"

duration: 15min
completed: 2026-12-13
status: complete
---

# Phase 36 Plan 02: Source and data folder configuration Summary

**`MNV_DATA_DIR` and `MNV_SOURCES__<NAME>__<FIELD>` now override the file, and `gdrive` sources take `folder_ids` and `credentials_env`. The variable that `credentials_env` names is treated as a credential everywhere. `mnv config check` reports an incomplete source in one line, and the README table documents every new key.**

## Performance

- **Duration:** about 15 min
- **Started:** 2026-12-13T15:41:43Z
- **Completed:** 2026-12-13T15:56:50Z
- **Tasks:** 3
- **Files modified:** 6 (2 created, 4 modified)

## Accomplishments

- Environment overrides reach `data_dir` and every scalar source field. They use the same YAML-scalar parsing, `_key_path` display and redaction as `models`. An override for an undeclared source creates it, and `validate_sources()` checks completeness later.
- File values and override values go through one `_build_sources` step. It re-checks keys against the effective type, then checks values, applies defaults and turns lists into tuples. A `__TYPE` override therefore works whatever its place in name order.
- `gdrive` sources accept `folder_ids` and `credentials_env`. Each folder id must fully match `[A-Za-z0-9_-]+`, so a quote cannot reach the Drive query in 36-05 (T-36-06).
- `sources.*.credentials_env` takes part in credential resolution: the file scan, the override metadata, the replay and the slot bound. A key-file variable named `MNV_DRIVE_KEY` is therefore not read as an override. Its value is redacted by `_print_output` and `_command_error` (T-36-05, T-36-08).
- An override whose source name holds a credential value is refused with `invalid source name <redacted>`. Without this guard, `MNV_SOURCES__SYNTHETIC_CREDENTIAL__TYPE=s3` printed the lower-cased credential value in the type error.
- `mnv config check` calls `validate_sources()` after `validate_complete()`. The five role lines do not change.
- The README `## Configuration` section has eight new rows and one paragraph. `tests/test_config_docs.py` builds the expected source rows from the loader's constants. A mutation check confirmed it: deleting the `credentials_env` row made the test fail.

## Task Commits

1. **Task 1: Override a source and the data folder from the environment** (tracer): `ad6f529` (feat)
2. **Task 2: Drive source fields, credentials_env as a credential, config check for sources** (TDD):
   - RED `c5d07c2` (test)
   - GREEN `b59c8bc` (feat)
3. **Task 3: Document data_dir and sources in the README reference table**: `38657e0` (docs)
4. **Final review follow-up** (after the first SUMMARY):
   - RED `836b2c4` (test): the `folder_ids` scalar-override case, and a source name holding a credential
   - GREEN `efaee0f` (fix): refuse that source name

Plan metadata: `7f2130d` (first SUMMARY) and `fab1bb9` (STATE and ROADMAP). No refactor commit was needed.

## Test Counts (observed)

- Task 1 RED, before the implementation: `tests/test_sources_config.py` gave 12 failed and 3 passed. The 3 that passed were `PTH`, `PATH__X` and `DATA_DIR__X`. The old generic `unknown key` path already gave those messages.
- Task 1 verify: `test_sources_config.py`, `test_config.py` and `test_cli_sync.py` gave 51 passed. `test_cli_config.py` and `test_config_docs.py` gave 100 passed.
- Task 2 RED: `tests/test_sources_config.py` gave 12 failed and 38 passed.
- Task 2 GREEN: the four-file verify gave 177 passed.
- Task 3: `tests/test_config_docs.py` gave 9 passed.
- Follow-up RED: `tests/test_sources_config.py` gave 2 failed (both cases of the credential-name test) and 51 passed. The new `folder_ids` case passed at once, because Task 1 already checks the `scalar` flag.
- Follow-up GREEN: the five config and sync test files gave 189 passed.
- Wave gate on HEAD `efaee0f`: `uv run --offline --frozen pytest` gave 1166 passed and 4 deselected (the `model` tests). `tests/test_no_local_paths.py` passed. `uv run --offline --frozen ruff check .` passed.

## TDD Gate Compliance

- **RED (Task 2):** the target was `test_config_check_reports_incomplete_source`, run from a pytest JUnit XML report. `gsd-tools check tdd-red-evidence` returned `RED_EVIDENCE_OK` (`target_test_failed`): 50 tests, 12 failing, exit 1.
- **Semantic assessment:** the target failed on its planned assertion. stderr was `''`, but the test expects `mnv: error: missing required key sources.team.path\n`. This is because `_run_config_check` did not call `validate_sources()` yet. There was no import, collection or fixture fault.
- **Tests already green at RED:** the folder-source cases of `test_invalid_source_values_name_the_key`, all of `test_source_name_rule`, and the `type` and `path` cases of `test_validate_sources_reports_missing_keys`. Plan 36-01 and Task 1 already specify that behaviour. Task 1 was not cut back to force them red.
- **GREEN:** `b59c8bc` descends from RED `c5d07c2`.
- **Task 1** is `type="tracer"` with no `tdd` flag, so it has one feat commit. Its tests were written first and failed: 12 failed, 3 passed.
- **Tracer gate:** the mode is `end-of-phase`, auto-advance is off, and the verify is automated only. The verify was re-run after the Task 1 implementation and passed, so the plan moved to Task 2 without a checkpoint.

## Files Created/Modified

- `src/mnv/config.py`: `_DRIVE_ID`, `_drive_ids`, `_env_name`, `SOURCE_TYPE_FIELDS["gdrive"]`, `SourceConfig.folder_ids`, `SourceConfig.credentials_env`, `_check_source_keys`, `_build_sources`, `_scalar_override`, `_model_override`, `_source_override`, `_override_path` and `_credential_metadata`. It also extends `_file_sources`, `_declared_credentials`, `_resolve_credentials`, `_apply_overrides` and `load_config`.
- `src/mnv/cli.py`: `_run_config_check` calls `config.validate_sources()`.
- `tests/test_sources_config.py` (new): the 12 tests named in Tasks 1 and 2, and `test_source_name_holding_a_credential_is_redacted`. That makes 13 tests and 53 cases.
- `README.md`: one paragraph and eight table rows.
- `tests/test_config_docs.py`: `_documented_default`, plus source rows derived from the schema constants. The models rows use the same helper with the same output.
- `.planning/phases/36-sources-and-the-manifest/deferred-items.md` (new): the `gdrive` sync gap for 36-05.

## Decisions Made

- **Validate after the merge.** A file value that an override replaces is checked only after the merge, as `_build_role` does for models. CFG-001 says the environment wins over the file.
- **Unhashable raw `type`.** `source_fields()` now tests membership in the `SOURCE_TYPES` tuple, not in the dict. Credential resolution reads the raw file before it is validated. A `type: [x]` there would otherwise raise `TypeError` instead of the normal `has an invalid type` error.
- **Slot bound.** One slot is added per distinct source name, from the file or from credential-relevant overrides, times the `_env` field count in `source_fields(None)`.
- **`Config.missing_environment` stays roles-only**, as the plan says. 36-05 reports an unset Drive variable at sync time.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] `source_fields()` raised `TypeError` on an unhashable raw type**
- **Found during:** Task 1 (design review before the edit)
- **Issue:** Credential resolution (Task 2) calls `source_fields()` on raw, unvalidated file values. With `type: [x]`, the old `source_type in SOURCE_TYPE_FIELDS` raised `TypeError: unhashable type`.
- **Fix:** The membership test now uses the `SOURCE_TYPES` tuple. Its behaviour is the same for every hashable value.
- **Files modified:** `src/mnv/config.py`
- **Verification:** the full suite passes. `type: s3` still gives `sources.team.type has an invalid type`.
- **Committed in:** `ad6f529`

**2. [Rule 2 - Security] An override source name could print a lower-cased credential value**
- **Found during:** the final review, after the first SUMMARY commit
- **Issue:** Override names are lower-cased. A valid source name such as `synthetic_credential` passes the override checks. The type error and the missing-key error then print it, and the CLI redacts only the exact-case value `SYNTHETIC_CREDENTIAL`. The models equivalent (`test_config_check_redacts_credentials_from_unknown_key_diagnostics`, case `override-key`) gives `unknown key <redacted>`.
- **Fix:** `_apply_overrides` refuses a sources override whose name segment holds a credential value. The error is `invalid source name <redacted>`.
- **Files modified:** `src/mnv/config.py`, `tests/test_sources_config.py`
- **Verification:** `test_source_name_holding_a_credential_is_redacted` (`folder` and `s3`) and a CLI probe. A file-declared name was probed as well and was already safe: a YAML key keeps its case, so exact-case redaction covers it, and an upper-case credential cannot be a valid source name.
- **Committed in:** `836b2c4` (test), `efaee0f` (fix)

**3. [Rule 2 - Test coverage] Extra cases beyond the plan's minimum**
- **Found during:** Tasks 1 and 2
- **Issue:** The plan lists minimum cases.
- **Fix:** Seven more override cases were added: a bad source name, a bad value, a non-scalar value, a bad type, extra path parts, a numeric `MNV_DATA_DIR`, and `MNV_SOURCES__TEAM__FOLDER_IDS` (must-have truth 6 names `folder_ids`). More file and name-rule cases were added too: `folder_ids: abc`, `credentials_env` on a folder source, `pth`, `a.b`, `-a`, `a-`, `a--b`, an empty name and `1`.
- **Files modified:** `tests/test_sources_config.py`
- **Committed in:** `ad6f529`, `c5d07c2` and `836b2c4`

---

**Total deviations:** 3 auto-fixed (1 Rule 1, 2 Rule 2).
**Impact on plan:** All are small guards inside the planned functions and tests. No scope was added.

## Issues Encountered

- The first RED capture ran the command from a zsh variable without word splitting (exit 127). The report was missing, and the classifier returned `unreadable_record`. It was re-run through `bash -c`, and the new report returned `RED_EVIDENCE_OK`. No GREEN code existed at either run.
- The gsd-tools metadata commit `fab1bb9` has no `Co-Authored-By` trailer. History is not rewritten, so it stays as it is. Every other plan commit carries the trailer.

## Known Stubs

None.

## Known Gaps

- `mnv sync` on a complete `gdrive` source raises an uncaught `TypeError`, because `_sync_folder` calls `Path(None)`. Before this plan, config rejected `type: gdrive`. The fix belongs in `src/mnv/sources.py`, which plan 36-05 changes to add the Drive branch. Details are in `deferred-items.md`.

## Threat Flags

None. The new surface (environment overrides, the `credentials_env` variable, `folder_ids`) is the T-36-05 to T-36-08 surface in the plan's threat model, and each `mitigate` item is implemented and tested.

## User Setup Required

None. No external service configuration is required.

## Next Phase Readiness

- Plan 36-03 can rely on `SourceConfig.suffixes` and the unchanged sync path.
- Plan 36-05 has `SourceConfig.folder_ids`, `SourceConfig.credentials_env` and the credential redaction. Its plan adds "the Drive branch in `src/mnv/sources.py`", which must route `gdrive` sources away from `_sync_folder`.
- SRC-001 (configured sources) stays open in REQUIREMENTS.md. `requirements.ready-ids` reports it blocked, because later plans in this phase also declare it.

## Self-Check: PASSED

- FOUND: `src/mnv/config.py`, `src/mnv/cli.py`, `tests/test_sources_config.py`, `README.md`, `tests/test_config_docs.py`, `deferred-items.md`.
- FOUND commits: `ad6f529`, `c5d07c2`, `b59c8bc`, `38657e0`, `836b2c4`, `efaee0f`. Each is an ancestor of HEAD. `check evaluation-scope --plan 36-02 --commits-only` resolves them from the plan subjects.
- The key-link patterns are present: `validate_sources()` in cli.py, `SOURCE_COMMON_FIELDS` and `SOURCE_TYPE_FIELDS` in test_config_docs.py, and `credentials_env` in config.py. The `credentials_env` names flow into `diagnostic_credential_names`.
- No local user folder path appears in the changed files.
- All acceptance criteria were re-run and pass, and so does the wave gate (pytest and ruff).
