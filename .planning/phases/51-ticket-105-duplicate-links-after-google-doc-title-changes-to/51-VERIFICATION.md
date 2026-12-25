---
phase: 51-ticket-105-duplicate-links-after-google-doc-title-changes-to
verified: 2026-12-25T11:25:31Z
status: passed
score: 3/3
covered_files: [".planning/phases/51-ticket-105-duplicate-links-after-google-doc-title-changes-to/51-01-PLAN.md", ".planning/phases/51-ticket-105-duplicate-links-after-google-doc-title-changes-to/51-01-SUMMARY.md", "src/mnv/build.py", "src/mnv/manifest.py", "src/mnv/routing.py", "src/mnv/sources.py", "tests/test_gdrive.py"]
covered_digest: "v4:sha256:c5e98edc735686eee327496baff426e940ec6c0e6d693d53b7170d1beb61fcbf"
behavior_unverified: 0
overrides_applied: 0
decision_coverage: {honored: 0, total: 0, not_honored: []}
---

# Phase 51 verification of Google Doc renames and duplicate links

Initial verification passed for ticket #105 at review commit `ec97f3c`. The archived phase 39.1 override does not apply here.

## Observed results

| Plan check | Status | Evidence from the offline Drive probe P9 |
| --- | --- | --- |
| 1. Retained Doc and display-date prohibition | VERIFIED | In `test_p9_undated_doc_retitled_as_txt[unchanged]`, the fixture omitted `createdTime`. Sync reported unchanged after adding `.txt` to `2026-11-03 agenda`. Routing returned no date. Before and after, the detector received no Doc date and a peer date of 2026-11-03. DuckDB showed 2026-11-03 for the Doc, both links stayed null and SQLite had no review pairs. |
| 1. Unreadable variant | VERIFIED | The `unreadable` case injected invalid UTF-8 after sync. Build reported the affected meeting and exited nonzero. It still removed the unrelated meeting. Both retained utterance sets, detection dates, links and review pairs matched the readable case. |
| 2. Positive controls | VERIFIED | In `test_p9_dated_pair_keeps_link`, the `filename` case used a real text/plain file. The `header` case used a Doc dated 2026-11-03 with a 2026-11-04 title. After renaming each to `2026-11-05 renamed.txt`, both cases retained 2026-11-03 and the original primary and duplicate. |
| 3. Older stores | VERIFIED | The `legacy` case removed only the new SQLite table after populating both stores. Build and reopen preserved the dates and links with an empty table. Unchanged sync recorded Doc flag 1 and peer flag 0. The next build retained both original IDs and utterances, with no link. |

The `new-creation-time` case also passed. Routing returned 2026-11-30, while the retained Doc still had no detection date. This covers the creation-time mismatch found during review.

## Artifacts, wiring and data flow

GSD found both planned artifacts. Its static key-link scan reported “Target not referenced in source” for all three links. Direct inspection and the passing integration tests confirmed all three connections.

| Connection | Status | Observed path |
| --- | --- | --- |
| Drive to SQLite | WIRED | `src/mnv/sources.py:472,509–526,305,257–270` passes the MIME result through `_record` to `record_entry`. It binds both identity keys and the flag before commit. `src/mnv/manifest.py:45–50,114` creates the table on open. |
| SQLite to routing | WIRED | `src/mnv/routing.py:230–240,155–170` joins both keys and passes no filename for a Doc. Only a missing flag invokes the previous suffix check. |
| Stored content to duplicate links | WIRED | `src/mnv/build.py:243–263,484–564` joins the same keys and reconstructs dates from stored rows. The resulting members reach `find_links` at lines 315 and 442. `src/mnv/duplicates.py:114–138` excludes null dates from similarity buckets. Build writes review pairs at lines 629–631 and links at lines 811–821. |

## Requirements coverage

Plan 51-01 covers [SRC-008](../../../openspec/specs/sources/spec.md) through the date observations in checks 1 and 2. The link and store observations in all three checks cover [COL-004, COL-005 and COL-006](../../../openspec/specs/collections/spec.md). Check 3 exercises [STO-001](../../../openspec/specs/store/spec.md) against the existing DuckDB layout. The roadmap lists the same five IDs. No additional phase 51 mappings appeared in REQUIREMENTS.md.

## Test quality and decision coverage

All six P9 cases in `tests/test_gdrive.py:815–939` ran. The recording wrapper forwards inputs to the real detector. Explicit dates and link maps provide independent expectations. The tests query both stores after a forced removal. No skipped cases, circular expectations, weak assertions, unresolved debt markers or stubs surfaced. This phase has no CONTEXT.md.

## Checks

- **Baseline reproduction.** Loaded the four changed Python modules in memory using `git show 8384859:<path>` from the planning baseline. Ran pytest with `tests/test_gdrive.py -k 'p9 and (unchanged or unreadable)'`. Both cases failed at line 910. The detector received 2026-11-03 for the undated Doc and linked the peer.
- `uv run --offline pytest tests/test_gdrive.py -k p9 -v` passed all six cases in 3.72 seconds.
- `uv run --offline pytest -q tests/test_gdrive.py tests/test_duplicates.py tests/test_manifest.py tests/test_build*.py tests/test_cli_sync.py tests/test_cli_add.py tests/test_sources_config.py tests/test_ingest_header.py tests/test_routing*.py tests/test_store.py` passed 396 tests in 48.47 seconds.
- The verification worker ran `uv run --offline ruff check .`. All checks passed.
- `uv run --offline pytest -q` passed 2,233 tests in 238.76 seconds. The default marker excluded five model tests.

No acceptance gaps or human checks remain.
