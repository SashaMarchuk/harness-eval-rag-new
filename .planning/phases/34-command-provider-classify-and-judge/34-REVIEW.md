---
phase: 34
depth: standard
status: clean
findings_fixed: 4
findings_declined: 2
findings_open: 0
---

# Phase 34 code review

Reviewed the changes from planning commit `38c60b6` through execution commit `86c9eb0` against the provider delta and the four phase plans. Scope included command execution and cleanup, configuration, JSON validation and correction, classify and judge prompts, offline tests, and README examples.

## Finding and disposition

**WR-01 · Fixed · Multiline credential fragments in command errors.** In `CommandProvider._exit_detail`, masking a multiline value depended on an exact match of its line endings. A child emitting CRLF could expose a component of an LF-delimited value in the final stderr tail. The provider now redacts each retained diagnostic line against both the full configured values and their nonempty components. This also protects fragments at the tail boundary.

The fake-command regression covers LF and CRLF output, checks the exit code and retained diagnostics, and verifies recovery on the next item. Before the fix, only the LF case passed. Re-review found no open findings.

## UTF-8 repair review

Reviewed execution commit `4904297` from the command invocation through shared JSON validation. Both stdout and the designated output file reach the same strict UTF-8 decoder after a successful exit. A decoding failure uses the existing two-attempt loop and adds the decoding diagnostic to the original item's prompt. Each new call starts with its own attempt count. Nonzero exits, timeouts and file-read errors propagate before reply validation.

The four offline fake-command cases cover both sources with a valid or invalid second reply. They check the invocation count, the correction prompt, temporary-directory cleanup and, after two invalid replies, the next item's unmodified prompt and successful result. No findings remain open.

## Launcher timeout review

Reviewed execution commit `fc5cb51` and its fake-command concurrency test against CFG-007. The POSIX test starts a launcher and a child holding a database lock. A queued request acquires that lock after the first request times out.

**WR-02 · Fixed in `c41f1b0` · Windows timeout cleanup could hang.** A missing system directory setting or an unavailable tree cleanup utility bypassed the direct call to kill the launcher. The subprocess context manager could then wait for that launcher indefinitely. Tree cleanup now has a timeout and the provider always attempts to kill the launcher before propagating the original timeout.

Re-review covered both exception paths and the three simulated Windows cleanup failures. The fallback terminates the launcher directly. Descendant cleanup on Windows depends on the operating system utility succeeding. Native Windows execution was not available on the macOS review host.

## Review at `a5610bd`

Reviewed the timeout cleanup changes since the previous review and traced both reply sources through `validated_json_reply`. The stdout and output-file paths return bytes. A successful command with an undecodable reply triggers one correction for the same item. Nonzero exits and timeouts raise a provider error before the correction loop can retry.

The four UTF-8 regression cases record every invocation and inspect its prompt. The timeout tests cover a queued caller, a worker in a separate session, a reparented worker in the launcher's group, and an unrelated session that must survive cleanup. Windows cleanup coverage on this macOS host uses process doubles. As documented in the execution summary, a worker that both creates a separate session and is reparented before inspection can escape discovery.

No new findings. WR-01 and WR-02 remain resolved.

## Review at `3025a36`

**WR-03 · Withdrawn.** The owner confirmed the timeout repair on PR #84 belongs
to ticket 75 in this run. The earlier scope finding was based on the
automated ticket split.

**WR-04 · Fixed · A confirmed exit at the deadline could quarantine a slot.**
After a successful launcher wait, cleanup checked the clock before inspecting
the recorded descendants. When time had run out, even an empty descendant
list caused cleanup to report failure and withhold the slot indefinitely.
Cleanup now checks the recorded workers once after the launcher wait. The
remaining budget limits any subsequent sleep. The regression test advances
the clock to the deadline and confirms that a reaped launcher with no children
releases its slot.

The short command timeout and cleanup budget are independent. An unconfirmed
launcher exit or a worker still running at the deadline continues to withhold
the slot. Review covered the shared semaphore, process cleanup and UTF-8
correction tests. Windows cleanup uses process doubles on this macOS host.
A worker that leaves the process group and is reparented before discovery
remains outside the cleanup helper's documented tracking capability.

## Re-review of `51d6b9c`

WR-03 is closed. The owner explicitly assigned both repairs to ticket 75
and requested slot recovery after a 1 ms timeout. [Owner decision](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/75#issuecomment-7600897002)

WR-04 is closed. After the launcher has been reaped, the cleanup loop checks
recorded descendants even when the wait used the entire budget. It returns
the slot if that check confirms completion. A live descendant or inspection
error at the deadline still causes the provider to withhold the slot. The
deadline regression exercises a zero remaining wait, and the short-timeout
test makes two later calls through the same role and command configuration.

Both reply sources still feed successful command output into the shared UTF-8
decoder. Nonzero exits and timeouts reach the caller before reply correction.
No additional review findings.

Local gates passed on macOS. The default suite passed 1,094 tests, the
cache-only model suite passed four, and Ruff passed. At review time the PR
checks covered `90879d9`; Linux CI for `51d6b9c` remained pending.

## Timeout cleanup review of `e45b57b`

**WR-05 · Fixed in `b629164`.** The invocation scan discarded a worker if
reading its status raised `AccessDenied` after its environment had already
confirmed membership. Cleanup now retains that worker for termination and
exit confirmation. The focused regression returned an empty list before
the fix and retained the worker after it.

**WR-06 · Open at `e45b57b` · A detached worker can outlive its slot.** In
`src/mnv/command_cleanup.py`, `stop_command` takes one ancestry snapshot at
timeout. For workers already reparented outside the launcher's process group,
`_invocation_workers` relies on the worker retaining a readable invocation
marker. A launcher that passes its model worker an explicit environment
allowlist can omit the marker. If that worker is already detached and
reparented, neither lookup identifies it. Cleanup then treats the empty list
as confirmation and the semaphore admits the queued request.

The offline reparented-session test inherits the environment by default.
It covers that launch pattern. It cannot establish completion for the
allowlisted-environment case. This finding follows from source inspection.
Closing it requires an ownership mechanism that survives those launch
transitions, or reliable evidence of uncertainty that withholds the slot
while preserving recovery for confirmed exits. Treating every unrelated
or inaccessible process as a worker would also withhold healthy slots.

Post-fix macOS gates passed. The default offline suite passed 1,097 tests,
the cache-only model suite passed four, and Ruff and git diff checks passed.

## Re-review of `fb4cbed`

**WR-06 · Declined for ticket 75.** In comment 72 the owner accepted the
case where a worker detaches, is reparented and loses its invocation marker.
The README now tells launcher authors how to preserve the marker when they
construct a child environment. It explains that if ownership is lost, work
may continue after the slot is reused. Ticket 88 tracks broader containment.
The documentation test checks the launcher instructions and ownership limit.

The changes since the last review are confined to the README and its test.
The inherited-marker regression uses a database lock held by the reparented
worker to check termination before the queued request proceeds. A separate
test checks that an unrelated orphan survives. The 1 ms timeout case reuses
the same slot for two subsequent calls. Both reply sources exercise successful
correction and item continuation after a second decoding failure.

WR-01, WR-02, WR-04 and WR-05 are fixed. WR-03 was withdrawn following the
owner's scope clarification. No findings remain open.

Local gates passed on macOS: 1,098 default tests, four cached-model tests,
Ruff and the diff whitespace check. A separate focused run passed 24 command
and documentation cases.

## Successor cleanup review of `3132002`

The change since the previous review touches the timeout worker scan and its
regression test. When inspection finds no live marked worker, the scan takes
another PID snapshot and inspects newly visible PIDs before reporting success.
Each inspection uses the original cleanup deadline. A deadline error reaches
the cleanup failure path, which withholds the concurrency slot.

The regression schedules the parent's exit during inspection, then exposes a
marked successor and an unrelated process in the same snapshot. It checks that
cleanup terminates the successor, confirms completion, and leaves the unrelated
process running. The README requires launchers to forward
`MNV_COMMAND_INVOCATION_ID` unchanged to every worker.

No new findings. The dispositions for WR-01 through WR-06 still apply.

Local gates passed on macOS. The default suite passed 1,099 tests, the
cache-only model suite passed four, and Ruff and the whitespace checks passed.
