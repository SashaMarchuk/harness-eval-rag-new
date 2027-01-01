---
phase: 103-clean-install-on-three-systems
plan: "01"
subsystem: ci
requirements-completed: []
status: complete
completed: 2027-01-02
---

# Phase 103 Plan 01 Summary

Commits: b4e6d0dc, de328ae2, 59da9035, e5eb632d.

The workflow builds one wheel and installs it on Linux, macOS and Windows. All steps are in .github/scripts/clean_install.py, which also runs locally.

Product faults fixed:

- No command started on Windows, because build.py imported `fcntl`. The lock now uses `msvcrt.locking` there. Each job also checks that a second lock is refused and that the lock is free afterwards.
- A Cyrillic result stopped a redirected command on Windows. Redirected output there is now UTF-8.

The first Windows run failed because the script compared the network after the firewall rule had started. The comparison now comes first.

CI-002 stays open in the requirements index until the jobs have run again after phase 102.

## Left for other tickets

- Read in the code, not tested: on Windows `os.replace` refuses to replace a file that another process has open. `mnv build` can then fail while a server or a search reads the store.
- Observed: the warning about missing translations recommends `uv sync --extra translate`. That command does not apply to an installed tool.
- The README has no instructions for `uv tool install`.
- The test suite itself does not run on Windows. Some tests use POSIX modules.
