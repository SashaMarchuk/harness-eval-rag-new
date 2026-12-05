---
phase: 08
fixed_at: 2026-12-05T23:02:31Z
review_path: 08-REVIEW.md
iteration: 1
findings_in_scope: 3
fixed: 3
skipped: 0
status: all_fixed
---

# Phase 08 Code Review Fix Report

## Fixed Issues

### WR-01: Builds share a temporary file

**Commit:** 773c457f9b1f8c61adcfcdc627767dd86c2cbeab

Each build stages its output in a private temporary file on the destination filesystem. The interleaved-save test verifies that both builds retain their own bytes until replacement and leave a single complete index behind.

### WR-02: Expected input errors bypass the CLI handler

**Commit:** 773c457f9b1f8c61adcfcdc627767dd86c2cbeab

Discovery, reader and serialization errors now produce a clear CLI error before the existing index can be replaced. Regression tests cover failed directory discovery, reader diagnostics and invalid serialized values.

### WR-03: Indexing bypasses the shared transcript reader

**Commit:** 773c457f9b1f8c61adcfcdc627767dd86c2cbeab

The folder build calls `read_transcript` for both supported formats. The CLI regression test exercises that call and the sample data tests cover both readers.

## Skipped Issues

### IN-01: The working brief and phase plan differ on recursion

**Reason:** The finding falls outside the three automatic fixes. The recorded phase decision D-02 defers recursive traversal under the unchanged IDX-001, so the top-level scope remains in effect. The file-selection test covers it.
