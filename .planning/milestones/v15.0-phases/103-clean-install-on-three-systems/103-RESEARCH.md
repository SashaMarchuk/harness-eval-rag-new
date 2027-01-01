# Phase 103 research

Requirement: CI-002 in openspec/changes/one-store/specs/ci/spec.md. The job does not use rebuild (phase 102), so it is built before that phase and repeated after it.

- cli.py imports BuildError from build.py, and build.py imported `fcntl`. Windows has no such module, so every command stopped at the import.
- Python writes redirected output on Windows in the system code page. With cp1252, `mnv find` stopped with UnicodeEncodeError on a Cyrillic result.
- tests/test_ci_workflow.py fixes the actions and triggers of ci.yml. The job therefore has its own workflow file.
- `uv tool install` reads no lock file. It resolves the newest versions that pyproject.toml allows, as it does for a new user.
- `mnv demo` reads cached weights only. An empty home has none, so the demo uses keyword search.

## What each system can prove about the network

| System | Block | What it proves |
| --- | --- | --- |
| Linux | New network namespace (`unshare --net`) with no connected interface | No process started inside can reach any host. The kernel enforces it for child processes too. |
| macOS | `sandbox-exec` profile with `deny network*` | The same for the command and its children. The profile also refuses local sockets. |
| Windows | Outbound firewall rule for the Python program that runs mnv | That program reaches no host. The rule does not cover another program that mnv might start, and the firewall exempts loopback. The demo, import and search start no other program. |

On each system the same program first connects to the package index without the block. The same address must then fail with it. A block that has no effect fails the job.
