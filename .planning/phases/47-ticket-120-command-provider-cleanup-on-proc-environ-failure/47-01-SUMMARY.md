---
phase: 47-ticket-120-command-provider-cleanup-on-proc-environ-failure
plan: "01"
status: complete
subsystem: providers
requires: []
provides: [Bounded retry of failed process environment inspection]
key-files:
  modified: [src/mnv/command_cleanup.py, tests/test_command_provider.py]
requirements-completed: [CFG-007]
plan_head_before: c2252898377473dbae3d5a386feedd6fd9e3e5e6
---

# Phase 47 execution summary

## Diagnosis

In psutil 7.2.2 on macOS, the Python implementation of Process.environ calls cext.proc_environ before parsing the returned block. The reported native SystemError escaped the per-PID guard in _invocation_workers and the outer stop_command handlers. When CommandProvider is handling a subprocess timeout, it has already cleared its slot-reuse flag. A second exception from stop_command masks the timeout and causes the finally block to quarantine the semaphore.

To reproduce the application failure, run the focused node below with the regression from commit 9005783 and command_cleanup.py from c225289. All three cases failed at the original environment read on line 56 with the reported “returned a result with an exception set” SystemError. The tests simulate the native exception using process doubles. The native condition that triggered the original incident remains unconfirmed.

## Fix and evidence

Commit 9005783 retries environment reads for surviving candidates after a SystemError. The scan continues to identify other workers in the same pass. Retries use the original cleanup deadline and a capped sleep. On persistent failure, cleanup reports that termination could not be confirmed. A failed read alone never authorizes signalling a candidate.

| Check | Outcome |
|---|---|
| `uv run pytest tests/test_command_provider.py::test_proc_environ_failure_during_cleanup` | All three passed after the fix. Transient failures on a marked worker and an unrelated process recover. With a persistent failure, the marked worker is stopped, the unrelated process survives and cleanup returns false within the simulated deadline. |
| `uv run pytest tests/test_command_provider.py::test_unrelated_orphan_session_does_not_consume_slot` | 1 passed. The original test and its decorator match c225289. |
| `uv run pytest tests/test_command_provider.py` | 60 passed. |
| `UV_OFFLINE=1 uv run pytest` | 2,129 passed, 5 model tests deselected in 178.76 seconds. |
| `uv run ruff check .` | All checks passed. |
