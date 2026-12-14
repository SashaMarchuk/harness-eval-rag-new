# Phase 38 deferred items

Out-of-scope findings logged during execution. They are not fixed here.

| Found in | Item | Evidence |
|----------|------|----------|
| 38-01 | `tests/test_command_provider.py::test_timed_out_invocation_preserves_other_active_slot` failed once in one full `uv run pytest -q` run (1716 passed). It passed 5 of 5 times alone, and the whole file passed 57 of 57. It imports no store, layer or MCP code, so it looks like a timing flake under full-suite load. A later full run did not reproduce it. | 38-01-SUMMARY.md "Issues Encountered" |
| 38-08 | The same timing flake recurred in two full `uv run pytest -q` runs, in two other tests of the same file: `test_timeout_stops_launcher_work_before_queued_command[reparented-group]` and `test_short_timeout_releases_slot_for_later_calls`. Each passed alone (the first 3 of 3 times), the whole file passed 57 of 57, and the third full run passed (1826 passed). These tests give a Python subprocess a 1-second limit; the machine load average was about 4 during the runs. Plan 38-08 changed only tests that import no command-provider code. | 38-08-SUMMARY.md "Issues Encountered" |
