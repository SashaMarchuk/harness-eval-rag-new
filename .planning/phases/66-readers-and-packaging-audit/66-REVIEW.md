---
phase: 66-readers-and-packaging-audit
reviewed: 2026-12-26T13:10:00Z
depth: standard
files_reviewed: 43
files_reviewed_list:
  - bench/candidates/packaging/current.py
  - bench/candidates/packaging/pex.py
  - bench/candidates/packaging/pipx.py
  - bench/candidates/packaging/uv_tool.py
  - bench/candidates/readers/captions.py
  - bench/candidates/readers/current.py
  - bench/candidates/readers/pysrt.py
  - bench/candidates/readers/srt.py
  - bench/candidates/readers/webvtt.py
  - bench/packaging.py
  - bench/packaging_report.py
  - bench/readers.py
  - bench/readers_report.py
  - bench/results/packaging/current.json
  - bench/results/packaging/install-Darwin-current.json
  - bench/results/packaging/install-Darwin-pex.json
  - bench/results/packaging/install-Darwin-pipx.json
  - bench/results/packaging/install-Darwin-uv_tool.json
  - bench/results/packaging/install-Linux-current.json
  - bench/results/packaging/install-Linux-pex.json
  - bench/results/packaging/install-Linux-pipx.json
  - bench/results/packaging/install-Linux-uv_tool.json
  - bench/results/packaging/manifest.json
  - bench/results/packaging/pex.json
  - bench/results/packaging/pipx.json
  - bench/results/packaging/uv_tool.json
  - bench/results/readers/comparison.json
  - bench/results/readers/current.json
  - bench/results/readers/manifest.json
  - bench/results/readers/pysrt.json
  - bench/results/readers/srt.json
  - bench/results/readers/timings.json
  - bench/results/readers/webvtt.json
  - bench/test_packaging.py
  - bench/test_readers.py
  - docs/audit/packaging.md
  - docs/audit/readers.md
  - tests/fixtures/exports/expected.json
  - tests/fixtures/exports/fireflies.srt
  - tests/fixtures/exports/otter.srt
  - tests/fixtures/exports/teams.vtt
  - tests/fixtures/exports/webex.vtt
  - tests/fixtures/exports/zoom.vtt
findings:
  critical: 0
  warning: 2
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 66 Code Review

## Summary

The audit covers both platforms and five exports. Two reporting defects affect the reproducibility of BEN-004.

## Narrative Findings (AI reviewer)

## Warnings

### WR-01: Source revision stays fixed across checkouts

**File:** `bench/packaging.py:19,49-51,119`

**Issue:** The script copies the live project but always labels the record with the planning commit. A later change to the installed code would still produce the old revision. The current inputs match that commit.

**Fix:** Resolve the checkout revision at runtime. Mark unavailable or modified sources explicitly. Test with an alternate revision and a source copy without Git metadata.

### WR-02: Timing description includes an import outside the timer

**File:** `bench/readers_report.py:46`

**Issue:** The report claims each reader includes its first parser import. The adapter loads before timing at `bench/readers.py:77-78`. The current reader imports its parser at module load. The alternatives import their libraries inside the timed call.

**Fix:** Describe the actual timing boundary and regenerate the report. Preserve the recorded measurements.
