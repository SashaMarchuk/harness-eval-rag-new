# Phase 49 — Command provider timeout containment

## User Constraints

Standalone ticket #88. The canonical provider requirement is “CFG-007 Command provider.” [VERIFIED: openspec/specs/providers/spec.md:100-130]

## Summary

The provider bases slot reuse on the boolean returned by cleanup. Cleanup can confirm that the launcher and all identifiable workers have stopped, yet the README documents a case where a worker that lost the invocation marker can remain active. A negative environment scan cannot establish that an independently owned containment mechanism is empty. [VERIFIED: README.md:206-210; src/mnv/command_cleanup.py:91-145; src/mnv/command_provider.py:82-100]

## Architectural Responsibility Map

| Owner | Existing responsibility | Planning implication |
| --- | --- | --- |
| Command provider | Acquires the shared semaphore keyed by `key = (role, self._argv, limit)`, launches the command, releases a confirmed slot and retains a strong reference after unconfirmed cleanup. [VERIFIED: src/mnv/command_provider.py:25-29,45-54,71-100] | Keep the ownership decision and semaphore lifetime consistent across separately constructed providers. |
| Platform cleanup | Captures current descendants, signals the POSIX group or invokes Windows tree cleanup, reaps the launcher and scans for marked workers within a deadline. [VERIFIED: src/mnv/command_cleanup.py:11-34,45-88,91-145] | Evaluate what constitutes positive confirmation on each platform. Define the unconfirmed result where evidence is insufficient. |

## Standard Stack and Architecture Patterns

Reuse the existing Python subprocess, psutil and semaphore interfaces. Keep the invocation marker as supporting evidence for membership. The scanner compares the exact value of `INVOCATION_ENV = "MNV_COMMAND_INVOCATION_ID"`. The Windows helper checks the exit status of the system tree cleanup command. [VERIFIED: src/mnv/command_cleanup.py:3-27,45-74; src/mnv/command_provider.py:71-100]

## Common Pitfalls and Security Domain

- Never infer membership from process age or the absence of a marker. The existing unrelated-process test creates a separate orphan after the command starts and checks its liveness after slot reuse. [VERIFIED: tests/test_command_provider.py:836-878]
- Preserve a bounded failure path. The current cleanup budget is `_CLEANUP_TIMEOUT_S = 2.0` with `_WINDOWS_TREE_TIMEOUT_S = 1.0`. The Windows doubles distinguish a successful termination request from confirmed worker exit. [VERIFIED: src/mnv/command_cleanup.py:11-27,122-145; tests/test_command_provider.py:773-833]

## Validation Architecture

| Offline test evidence | Coverage gap or planning action |
| --- | --- |
| The real local launcher test uses a worker-held SQLite exclusive transaction. The queued call can acquire it only after the previous owner releases it. Its child launches inherit the environment. [VERIFIED: tests/test_command_provider.py:701-770] | Use this lock as the behavioral assertion for slot reuse with a replaced environment. Check the waiter's result as well as the first call's timeout. |
| The POSIX unrelated-orphan test checks survival and successful slot reuse. Independent doubles check a differently marked process remains untouched. [VERIFIED: tests/test_command_provider.py:576-608,836-878] | Verify unrelated work stays alive on the changed cleanup path, including when a slot is quarantined. Use fixture-owned teardown. |
| Windows doubles test tool errors, inaccessible workers, persistent activity and successful cleanup. The failure path recreates the provider and asserts a second launcher never starts. [VERIFIED: tests/test_command_provider.py:773-833] | Exercise insufficient versus affirmative containment evidence on the Windows branch. Record mocked and native results separately. |
| A short deadline with no descendants permits two subsequent calls on the same role and argv. [VERIFIED: tests/test_command_provider.py:678-698] | Retain this control to catch unnecessarily permanent loss of concurrency. |

Focused verification: `uv run pytest tests/test_command_provider.py`. Project gates: `uv run pytest` and `uv run ruff check .`. The tests above were inspected, not executed during this research pass. [VERIFIED: AGENTS.md:7-15]

## Project Constraints (from AGENTS.md)

Use GSD for implementation and OpenSpec for canonical requirements. Scope changes to the ticket, add tests, preserve existing assertions, and run offline with the deterministic default test embedder. Keep tracked paths portable and write PRs and code comments in English. Follow the PR media rule if changing a user-facing page. [VERIFIED: AGENTS.md:7-26]
