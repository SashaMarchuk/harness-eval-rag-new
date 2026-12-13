# Phase 35 deferred items

Out-of-scope findings logged during execution. They are not fixed in this phase.

## From plan 35-07

- **Timing-sensitive provider test fails now and then under full-suite load.**
  `tests/test_command_provider.py::test_timeout_stops_launcher_work_before_queued_command[reparented-group]`
  failed once in a full run during plan 35-07 (1 failed, 1477 passed). It passed in 5 of 5
  targeted re-runs (4 parametrized cases each) and in the next two full runs. The test waits on
  real subprocesses with 2 s and 5 s timeouts, so a busy machine can miss a deadline. It is
  provider code, not reader code, and plan 35-07 did not touch it. This is likely the
  unidentified failure seen once during plan 35-06. Candidate new ticket: make the wait in
  this test less sensitive to machine load.
- **A second timing-sensitive test in the same file.**
  `tests/test_command_provider.py::test_short_timeout_releases_slot_for_later_calls` failed
  once in the final full run of plan 35-07 (1 failed, 1477 passed). It passed in 5 of 5
  targeted re-runs and in the next full run (1478 passed). It uses a 0.001 s timeout against a
  child that sleeps 2 s, then needs a free slot within a 1 s timeout. Plan 35-07 did not touch
  provider code. The same candidate ticket covers it.
