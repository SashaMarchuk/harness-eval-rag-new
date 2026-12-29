---
phase: 100-ingest-folders-into-the-default-store
iteration: 1
findings_in_scope: 1
fixed: 0
skipped: 1
status: partial
---

## WR-01 File links

The proposed fix passed the regression for importing a link and then its folder. The full suite failed test_local_discovery_audit for index and ingest. Both expect separate entries for inside.txt and valid.txt. Reverted the attempted fix and its regression test to preserve the existing tests. The earlier legacy replacement fix is superseded by the lead decision on STO-002.
