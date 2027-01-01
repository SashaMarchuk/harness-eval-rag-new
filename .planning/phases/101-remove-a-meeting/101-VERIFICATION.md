---
phase: 101-remove-a-meeting
verified: 2027-01-02
status: passed
score: 6/6 must-haves verified
covered_files: [
  ".planning/phases/101-remove-a-meeting/101-01-PLAN.md",
  ".planning/phases/101-remove-a-meeting/101-01-SUMMARY.md",
  ".planning/phases/101-remove-a-meeting/101-02-PLAN.md",
  ".planning/phases/101-remove-a-meeting/101-02-SUMMARY.md",
  ".planning/phases/101-remove-a-meeting/101-03-PLAN.md",
  ".planning/phases/101-remove-a-meeting/101-03-SUMMARY.md",
  ".planning/phases/101-remove-a-meeting/101-04-PLAN.md",
  ".planning/phases/101-remove-a-meeting/101-04-SUMMARY.md",
  "README.md",
  "openspec/changes/one-store/design.md",
  "openspec/changes/one-store/specs/index/spec.md",
  "openspec/changes/one-store/specs/store/spec.md",
  "src/mnv/build.py",
  "src/mnv/cli.py",
  "src/mnv/enrich.py",
  "src/mnv/enrich_cache.py",
  "src/mnv/manifest.py",
  "src/mnv/mcp_query.py",
  "src/mnv/mcp_query_safety.py",
  "src/mnv/removal_ids.py",
  "src/mnv/remove.py",
  "src/mnv/remove_cache.py",
  "src/mnv/role_chat.py",
  "src/mnv/sources.py",
  "src/mnv/store.py",
  "src/mnv/upload.py",
  "tests/test_cli_add.py",
  "tests/test_cli_errors.py",
  "tests/test_mcp_query.py",
  "tests/test_remove.py",
  "tests/test_remove_cache.py",
  "tests/test_remove_manifest.py",
  "tests/test_remove_readers.py",
  "tests/test_remove_scope.py",
  "tests/test_remove_stateful.py",
  "tests/test_store.py"
]
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/6
  gaps_closed: [upload aliases, folder restoration, generated write interruptions]
  gaps_remaining: []
  regressions: []
---

# Phase 101 verification

The three gaps of the previous report are closed in e17a3f53 and the two test commits after it. I checked each STO-004 scenario with the installed `mnv` command in new temporary projects, with the hash embedder and a local command as the summary provider. Ticket 231 adds `MNV_HOME`. Until then, all data stays in the project folder.

## Observable truths

| Plan | Check | Result | Evidence |
| --- | --- | --- | --- |
| 01 | STO-004 It does not come back, Removal from one store | Verified | CLI probe, test_return_rule, test_added_file_removal_table |
| 02 | STO-004 enrichment and manifest fixtures | Verified | test_cache_owners, test_manifest_edited_and_restored |
| 03 | STO-004 No bytes left | Verified | CLI probe with summaries, items, a source cache, a translation entry and an old index.json. test_no_bytes_left covers a real translation entry. |
| 03 | STO-004 Interrupted removal, Success is checked | Verified | Ten processes killed before they ended left the whole meeting (eight) or none of it (two). Each repeated call exited 0 with no byte left. A read-only cache folder gave exit code 1 and the file name. |
| 03 | STO-004 A user's file in a cache folder | Verified | Ingest and add refused it with the one line. The removal kept and named it. |
| 04 | STO-004 generated histories | Verified | The generator has add, shared summary rewrites and the checkpoint after vacuum. |

## Lead decisions

| Decision | Evidence |
| --- | --- |
| 1, scope of each option | With `--store`, the other store, manifest and source cache kept the same bytes, and the output named them. A later call without an option cleared them. |
| 2, known stores and rows without a source | A store outside the configuration changed only with `--store`. A row without a source left only its own collection. |
| 3, records for every ID | test_agenda_removal_table, twelve rows. Repeated calls exit 0 with "already removed". |
| 4, one identity for a local file | test_added_file_removal_table has six rows, each with sync, build and folder ingest after both calls. A later add restored the file. |

| 5, leftovers, locks, restore by name, summaries, links, build message, names | tests/test_remove_scope.py has a test for each rule. Real processes were killed at the first publication of an ingest and of a build. |

## Generated histories

The four tests took 39.5 seconds elapsed, against the limit of 60. Interrupted ingests and builds are faults of the generator now. One extra run of 40 histories with 14 steps found no failure. Before the fifth decision, three deliberate faults each failed the mixed history and the table: the old upload key, no clearing in stores and no clearing in the manifest.

## Checks

The four CI shards passed 1,691, 246, 455 and 2,375 tests, 4,767 in total. Eight model tests are deselected by default. Ruff passed. Strict OpenSpec validation passed all 26 items. The two removal modules have 305 lines, against 328 in 726eb62. origin/main at a43e76a5 is contained. The first documentation commit 522e69ad changed only three files under openspec/changes/one-store.

## Known limits

- A removal reads each store on disk in the index folder. One that cannot be read stops the removal and is named.
- After `mnv remove <id> --collection NAME`, another store can keep a row with that ID and no source. `mnv build` then also says that the removal did not finish.
- The identity follows the path as written. On a disk that ignores letter case, `NOTES/Agenda.txt` and `notes/Agenda.txt` are two sources, so folder ingest under the other spelling stores a removed file again. Ticket 231 closes this inside `source_path`, and every caller here goes through it.
- A folder source that left the configuration gives its manifest rows no local path. They then match by source name and file ID.
- A folder source moved to another path gives its files new identities.
- `mnv add` on a link now records the path of the link. Earlier releases recorded its target, so adding the same link again after an update creates a second row.
