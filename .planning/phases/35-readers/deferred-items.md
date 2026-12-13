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

## From the phase 35 code review

- **A third timing-sensitive test in the same file.**
  `tests/test_command_provider.py::test_timed_out_invocation_preserves_other_active_slot`
  failed once in the full run after the review fixes (1 failed, 1504 passed). It also failed once
  in 5 targeted runs of the file and passed in the other 4. This branch does not change
  `src/mnv/command_provider.py` or `tests/test_command_provider.py`. The same candidate ticket
  covers it.
- **Review follow-ups out of this ticket's scope (from 35-REVIEW-FIX.md).** A lone surrogate
  escape in Whisper JSON text fails the whole store ingest without naming the file.
  `huggingface_hub`, `pydantic` and `referencing` are imported in `src/mnv` but not declared.
- **A prose caption line shaped like a broken timing line is still dropped.** After the WR-02
  fix, a line such as `3 --> 2 comeback` still matches the broken-timing rule from plan
  decision 35-D15 and is dropped as syntax. Telling it apart from a damaged timing line needs a
  rule the requirements do not give. Candidate new ticket.
