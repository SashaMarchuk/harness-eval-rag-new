# Phase 39 deferred items

Out-of-scope findings logged by executors. Not fixed in this phase.

## From plan 39-01

- `tests/test_command_provider.py` is flaky on darwin (psutil `SystemError` / `PermissionError` while it inspects processes). Seen during 39-01 in `test_unrelated_orphan_session_does_not_consume_slot` and `test_command_output_failure_cleanup[timeout-timed out]`, beside the already known `test_short_timeout_releases_slot_for_later_calls` (phase 38 deferred-items.md). Plan 39-01 does not touch `command_provider.py`. The full suite passed on rerun (1866 passed).

## From plan 39-04

- `review_lines` (`src/mnv/review.py`) joins `routing` to `files` without a status filter, as the plan specifies. A held file that a later `mnv sync` marks `removed` stays in the `mnv review` list until the next `mnv route` or `mnv build` drops its routing row. A filter on `files.status != 'removed'` would close the gap; it is not in the plan.

## From plan 39-05

- `route_manifest` (`src/mnv/routing.py`, `_read_file`) detects a Google Doc export only when the title's suffix differs from the `.txt` cache suffix. A Doc whose title ends in `.txt` (for example `2026-01-05 notes.txt`) is parsed with its title as the file name, so the build takes the file-name date `2026-01-05` instead of the Drive created time (resolution 6, SRC-008). Sync itself reads such a Doc without a file name. A fix needs the Drive mime type (or a Doc flag) in the manifest, which is a schema change outside plan 39-05. 39-RESEARCH.md assumption A5 already accepts this case as harmless, and resolution 6 keeps today's behaviour, so it is a known limit, not a plan 39-05 gap.
- Drive labels join raw names with `/` (`src/mnv/gdrive.py`, `label = prefix + name`). A root Drive file named `Meetings/x.vtt` gets the label `Meetings/x.vtt` and matches `folder: "Meetings/"` like a file in the `Meetings` folder. Low impact (the name is chosen by someone with write access to the synced Drive folder); noted for the README rule docs (plan 39-07).
