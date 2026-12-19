---
phase: 47-ticket-120-command-provider-cleanup-on-proc-environ-failure
verified: 2026-12-19T21:34:00Z
status: passed
score: 2/2 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files:
  - .planning/phases/47-ticket-120-command-provider-cleanup-on-proc-environ-failure/47-01-PLAN.md
  - .planning/phases/47-ticket-120-command-provider-cleanup-on-proc-environ-failure/47-01-SUMMARY.md
  - src/mnv/command_cleanup.py
  - src/mnv/command_provider.py
  - tests/test_command_provider.py
covered_digest: "v4:sha256:ba5307091280b85df288c75f5881baa45014166da83ce87b17eb6db44bdf15c7"
---

# Phase 47 verification

Initial verification of ticket 120 at `e75979b`. The applicable specification is [CFG-007](../../../openspec/specs/providers/spec.md#requirement-cfg-007-command-provider).

| Plan check | Verdict | Observed behavior |
|---|---|---|
| CFG-007, timeout and slot reuse | Verified | The real-process orphan-session test received the exact provider timeout error and the queued invocation returned the expected JSON. |
| CFG-007, worker identity | Verified | The real unrelated orphan survived. In all three simulated failure cases the marked worker received one kill and the unrelated candidate received none. |

## Ticket evidence

1. **Diagnosis.** With the current tests and the baseline cleanup module from `c225289` loaded in memory, all three injected cases raised the reported `SystemError` at the environment read on line 56. The installed macOS psutil 7.2.2 wrapper calls `cext.proc_environ(self.pid)`. The old cleanup handlers allowed its exception to replace the provider timeout while the semaphore was marked for quarantine. The [execution summary](47-01-SUMMARY.md) records this application failure and how to reproduce it. The original native trigger remains unknown.
2. **Cleanup behavior.** The handler surrounds only `proc.environ()`. An unreadable candidate stays eligible for another inspection if its PID still exists. A successful invocation-marker match identifies a worker for cleanup. The transient cases returned true after the marked worker exited. The persistent case stopped the identifiable worker and returned false at the simulated two-second deadline. Direct inspection confirmed the provider imports `stop_command`, assigns its return to `reusable`, and uses that value to release or quarantine the semaphore (command_provider.py lines 15, 86 and 96–100). This trace resolves the GSD key-link query's “Target not referenced in source” result.
3. **Regression coverage.** An AST-located source comparison against `c225289` showed the original orphan-session test and decorators are byte-for-byte identical. The new parameterized test injects the exception on the marked worker, on the unrelated candidate, and repeatedly on a surviving candidate. The same tests that failed on baseline passed on the current code. Both plan artifacts passed the GSD artifact check. The changed source and test files contained no unresolved debt markers.

## Checks run

The pytest runs used `UV_OFFLINE=1 HF_HUB_OFFLINE=1` on macOS with Python 3.12.16.

| Command | Result |
|---|---|
| `uv run pytest tests/test_command_provider.py::test_unrelated_orphan_session_does_not_consume_slot tests/test_command_provider.py::test_proc_environ_failure_during_cleanup` | 4 passed in 2.14 s |
| `uv run pytest` | 2,129 passed, 5 model tests deselected in 164.07 s |
| `UV_OFFLINE=1 uv run ruff check .` | All checks passed |

No acceptance gaps or human checks remain.
