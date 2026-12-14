# Phase 39 deferred items

Out-of-scope findings logged by executors. Not fixed in this phase.

## From plan 39-01

- `tests/test_command_provider.py` is flaky on darwin (psutil `SystemError` / `PermissionError` while it inspects processes). Seen during 39-01 in `test_unrelated_orphan_session_does_not_consume_slot` and `test_command_output_failure_cleanup[timeout-timed out]`, beside the already known `test_short_timeout_releases_slot_for_later_calls` (phase 38 deferred-items.md). Plan 39-01 does not touch `command_provider.py`. The full suite passed on rerun (1866 passed).

## From plan 39-04

- `review_lines` (`src/mnv/review.py`) joins `routing` to `files` without a status filter, as the plan specifies. A held file that a later `mnv sync` marks `removed` stays in the `mnv review` list until the next `mnv route` or `mnv build` drops its routing row. A filter on `files.status != 'removed'` would close the gap; it is not in the plan.
