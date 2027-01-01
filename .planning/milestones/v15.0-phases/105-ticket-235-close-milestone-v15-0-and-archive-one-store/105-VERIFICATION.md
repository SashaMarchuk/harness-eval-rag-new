---
phase: 105-ticket-235-close-milestone-v15-0-and-archive-one-store
verified: 2027-01-02
status: passed
score: 4/4
---

# Phase 105 verification

The worker that made the closeout ran these checks. An independent review has not run yet.

| Check | Result |
| --- | --- |
| Scenarios of the ten IDs | The [audit](../../v15.0-MILESTONE-AUDIT.md) names a test for each. The 248 default cases passed. Of the 8 real-model tests 7 passed. test_charged_twice is stale and passes when it names its store. |
| Installed wheel | One run covered import, search, sync, build, enrichment, removal, a second import and rebuild. |
| OpenSpec archive, 60c0c310 | The 10 delta blocks equal the current specs word for word. The other 112 blocks, their order and the text around them equal 30cb0b44. In the archived change only six check marks differ. QLT-002 and the archived `stable-scale-check` are unchanged. |
| GSD archive, 64fabbb8 | All 72 original files of phases 98 to 104 have the same Git blob and mode as at 30cb0b44. All links in the new records resolve. |

## Gate at 64fabbb8

| Command | Result |
| --- | --- |
| The four CI shards, offline | 1,787 + 246 + 492 + 2,564 = 5,089 passed, 8 real-model tests deselected |
| `uv run ruff check .` | Passed |
| `openspec validate --all --strict` | 25 passed, 0 failed. Before the archive it was 26, with the open change. |
| Tracked-path checks | Part of the fourth shard |

The commit with this report changes only planning records. The closeout changes no code, test or workflow.
