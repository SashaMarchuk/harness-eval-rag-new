---
phase: 100-ingest-folders-into-the-default-store
iteration: 2
findings_in_scope: 1
fixed: 0
skipped: 1
status: complete
---

## WR-01 withdrawn

The earlier proposal to merge file links with their targets broke both discovery audits. The lead confirmed separate IDs. Kept the discovery checks and added `test_file_link_and_target_keep_separate_ids`. The lead also approved recording a missing path hash on unchanged imports.
