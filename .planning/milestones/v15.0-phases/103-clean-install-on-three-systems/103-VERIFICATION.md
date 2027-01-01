---
phase: 103-clean-install-on-three-systems
status: passed
score: 4/4
---

# Phase 103 verification

| Check | Status | Evidence |
| --- | --- | --- |
| Install, demo, import and search on three systems | Verified per system | All three jobs passed in [run 53179769789](https://github.com/SashaMarchuk/harness-eval-rag-new/actions/runs/53179769789) at b5066852. |
| No network after the install | Verified | The program first connected to the package index. With the block, the same address gave `Network is unreachable` on Linux, `Operation not permitted` on macOS and `WinError 10013` on Windows. |
| Time limit | Verified | Linux 5.6 s, macOS 6.8 s, Windows 24.1 s in the same run. The time includes the demo, the network checks and both searches. A test checks that 180.5 s fails. |
| A path that works on one system only | Verified by rule | Tests refuse reserved characters, device names, trailing dots and spaces, paths over 200 characters, and names that differ only in letter case or Unicode form, for tracked files and for the wheel. The Windows checkout accepted the current tree. Its refusal of a bad name was not run. |

## Changes after that run

The review added the name `LPT0`, the path length, a Unix-only reading of a refused lock and a second import after one file changed. The second import checks that the changed text is found, that an untouched meeting stays `unchanged` and that the other answers are the same. It runs after the time is taken. The jobs of the pull request run these steps.

## Remaining limits

- The Windows firewall rule covers the Python program that runs mnv and not other programs. Loopback stays open there.
- The Windows checkout of a bad name was not run. The name rules are tested on the lists of tracked and packaged names.
- The install takes the newest dependency versions that pyproject.toml allows. A faulty new release can fail the job.
- The jobs do not run `mnv build`. They check its lock only. Ticket 281 covers replacing an open store on Windows.
- A macOS job can wait for a hosted runner. In run 53176882796 GitHub found none, so that job did not start.

## Gate at e5eb632d

| Command | Result |
| --- | --- |
| Offline suite, four CI shards | 1,704 + 246 + 463 + 2,143 = 4,556 passed |
| `uv run ruff check .` | passed |
| `openspec validate --all --strict` | 26 passed, 0 failed |

The Scale workflow failed once at 59da9035 (ticket 280): find p95 was 1.1346 s with a limit of 1.1344 s. It also failed on main at dda12d24, with 1.3091 s, before this phase. It passed at b5066852 with 1.0005 s.
