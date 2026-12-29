---
phase: 100-ingest-folders-into-the-default-store
iteration: 1
findings_in_scope: 1
fixed: 1
skipped: 0
status: all_fixed
---

## WR-01 Edited transcripts duplicate legacy meetings

Commit 4dc6392c uses the stored filename for top-level matches in legacy stores. Nested matches still require the original digest. Legacy stores lack absolute path information, so two top-level files with identical names are indistinguishable until an edit records a fingerprint.

The regression test failed with both the old and updated rows before the fix. It passed after the fix with only the updated row and an unchanged result on repeat import.
