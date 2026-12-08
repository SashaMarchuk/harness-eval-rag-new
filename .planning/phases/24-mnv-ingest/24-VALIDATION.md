---
phase: "24"
slug: mnv-ingest
status: complete
nyquist_compliant: true
wave_0_complete: true
created: "2026-12-09"
---

# Phase 24 validation

Use the existing pytest configuration and installed CLI in temporary working directories. The first task creates tests/test_cli_ingest.py and tests/test_store.py and establishes the shared offline fixtures before implementing the tracer. Run each task's automated command after its changes.

| Task | Evidence to collect during execution |
|---|---|
| 24-01-01 | Inspect persisted tables, columns, metadata, typed vectors and links after importing one transcript. |
| 24-01-02 | Capture ordered folder output, sample counts, BM25 bytes, and atomic failure on new and existing stores for invalid inputs. |
| 24-02-01 | Compare full row snapshots across identical runs. Prove unchanged rows bypass writes and a backend mismatch exits before model loading. |
| 24-02-02 | Compare the edited meeting with a clean import and peers with their original rows. Exercise rollback after an earlier change in the batch. |
| 24-02-03 | Invoke the installed command under controlled environment variables. Capture precedence, unknown-name usage errors and single-line cold-cache failures without creating a database. |

Use hash for successful imports. Isolate the cache and set offline mode before starting model failure subprocesses. Run the default pytest suite and Ruff at the end of each wave, as specified in the plans. [Phase verification](24-VERIFICATION.md) records the results for all ten checks.
