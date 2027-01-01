---
phase: 103-clean-install-on-three-systems
status: human_needed
score: 3/4
---

# Phase 103 verification

| Check | Status | Evidence |
| --- | --- | --- |
| Install, demo, import and search on three systems | Verified per system | Linux and Windows passed in run 53176882796 at 59da9035. macOS passed in run 53175999697 at de328ae2. The two runs differ only in the order of the network comparison. |
| No network after the install | Verified | The program first connected to the package index. With the block, the same address gave `Network is unreachable` on Linux, `Operation not permitted` on macOS and `WinError 10013` on Windows. |
| Time limit | Verified | Linux 6.1 s, macOS 11.0 s, Windows 21.8 s. The time includes the demo, the network checks and both searches. A test checks that 180.5 s fails. |
| A path that works on one system only | Partly verified | Tests refuse reserved characters, device names, trailing dots and spaces, and names that differ only in letter case or Unicode form, for tracked files and for the wheel. The Windows checkout accepted the current tree. Its refusal of a bad name was not run. |

In run 53176882796 the macOS job never started: GitHub reported that no hosted runner acquired it. No step failed.

Open for the operator: the diff under .github needs a person, and the jobs run again after phase 102.

## Gate at e5eb632d

| Command | Result |
| --- | --- |
| Offline suite, four CI shards | 1,704 + 246 + 463 + 2,143 = 4,556 passed |
| `uv run ruff check .` | passed |
| `openspec validate --all --strict` | 26 passed, 0 failed |

The Scale workflow failed in the same pull request run: find p95 was 1.1346 s with a limit of 1.1344 s. It also failed on main at dda12d24, with 1.3091 s, before this phase. It passed at de328ae2.
