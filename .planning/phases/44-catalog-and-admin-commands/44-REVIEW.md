---
phase: 44
status: issues_found
depth: standard
files_reviewed: 7
findings:
  critical: 0
  warning: 1
  info: 0
---

# Phase 44 code review

### WR-01 — Revocation accepts values outside the catalog ID format

In `src/mnv/catalog_keys.py`, `revoke_key` binds arbitrary text directly to an integer primary key. SQLite numeric affinity can round a fractional input to an existing integer ID. The command can therefore revoke a key even though the supplied value identifies no catalog row. Validate the decimal ID before the update and cover rejected input through the CLI (ACC-004, D-03).
