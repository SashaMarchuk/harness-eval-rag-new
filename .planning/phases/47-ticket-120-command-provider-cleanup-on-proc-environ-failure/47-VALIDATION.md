---
phase: "47"
status: draft
nyquist_compliant: false
wave_0_complete: true
---

# Phase 47 validation

| Task | Evidence to collect during execution |
|---|---|
| 1 | Same focused test on baseline and fix. Record the failing call and the passing result. Assert observable cleanup of a marked worker and survival of an unrelated candidate. |
| 2 | Existing orphan-session test, command-provider module, full offline pytest and Ruff. Record each outcome in the execution summary. |

The existing pytest module provides the process doubles and POSIX integration fixtures. The focused simulation must run without real process inspection, downloads, or scheduling races.
