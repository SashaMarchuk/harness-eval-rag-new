---
phase: 105-ticket-235-close-milestone-v15-0-and-archive-one-store
reviewed: 2027-01-02
depth: independent review at fe482a66
status: passed with remarks, the fixes are not reviewed
---

# Phase 105 review

| Remark | Fix |
| --- | --- |
| The archive removed the line about language columns from STO-001, Store tables | Restored word for word. The [audit](../../v15.0-MILESTONE-AUDIT.md) compares every modified block with the text before the archive. |
| The audit gave 248 default cases for the named tests | The named tests are 229 cases. The run had 19 more. |
| The origin of the `mnv find --type` fault was not exact | 58ce711d added the lines. b8bb70e9 made the message false. |
| The findings had no tickets | Tickets 289 and 290 |
