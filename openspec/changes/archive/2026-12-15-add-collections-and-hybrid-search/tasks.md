# Tasks

Built through GSD; see `.planning/`. Needs `add-providers-and-readers` (milestone 6) merged and archived first. One ticket per group below, in this order.

## 1. Store format 2, windows and segments
- [x] STO-001, STO-002, LAY-001, LAY-003 (modified), including the `terms` table build of SEM-002 (the STO-002 prefix check on the MCP query paths is open tech debt: see `.planning/milestones/v7.0-MILESTONE-AUDIT.md`)
- [x] LAY-004, LAY-005, LAY-006 (LAY-002 removed)
- [x] Fixtures `tests/fixtures/topics.txt` and a synthetic Ukrainian meeting
- [x] Check that milestone 5's `mnv eval` thresholds still pass on the new store; report the numbers in the PR

## 2. Collections, routing and duplicates
- [x] COL-001 to COL-006, `mnv build`, `mnv route`, `mnv review`
- [x] README: a worked routing example with two collections; which folders to back up

## 3. Keyword and hybrid search
- [x] SEM-001 (modified), SEM-002 ranking, SEM-003 to SEM-005, `mnv find`, `mnv show`
- [x] README: add this milestone's keys to the configuration table (CFG-001)
