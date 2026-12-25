# Phase 47 implementation notes

The lockfile selects psutil 7.2.2. In src/mnv/command_cleanup.py, _invocation_workers reads each candidate's environment before checking whether it is still working. Its membership guard handles NoSuchProcess and AccessDenied. SystemError escapes that guard and the outer cleanup handlers. In CommandProvider, the timeout path clears reusable before calling stop_command. An escaping cleanup exception therefore replaces the timeout and leaves the slot quarantined.

The ticket supplies the native exception text. It does not establish which PID, OS error, or native branch produced it. A controlled Process.environ failure can establish the application-level cause without inspecting real process environments. Record native attribution separately if supporting evidence becomes available.

Use the mock process table in test_cleanup_follows_marked_successor_before_confirming_exit as a fixture pattern. The existing orphan-session regression exercises the timeout, the queued request and the unrelated process through the provider.
