---
phase: 101-remove-a-meeting
verified: 2026-12-29T22:13:03Z
status: gaps_found
score: 3/6 must-haves verified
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
  "tests/test_cli_errors.py",
  "tests/test_mcp_query.py",
  "tests/test_remove.py",
  "tests/test_remove_cache.py",
  "tests/test_remove_manifest.py",
  "tests/test_remove_readers.py",
  "tests/test_remove_stateful.py",
  "tests/test_store.py"
]
covered_digest: "v4:sha256:aa6821d2ecf2aa225e977117fde89e30e88f56f07bb1a2093345ab2da8c17a3e"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 3/6
  gaps_closed: []
  gaps_remaining: [upload aliases, folder restoration, generated write interruptions]
  regressions: []
gaps:
  - truth: "STO-004, upload aliases and restoration"
    status: failed
    reason: "Six removal probes retained the transcript. Folder ingest restored a removed upload."
    artifacts:
      - path: src/mnv/removal_ids.py
        issue: "The local path and upload ID produce different keys."
      - path: src/mnv/manifest.py
        issue: "removed_paths checks configured folders only."
    missing:
      - "Exercise the six upload cases from ticket 275 comment 18 through retry, sync, build and folder ingest."
  - truth: "STO-004, generated histories"
    status: failed
    reason: "The generator lacks add and two reachable writes."
    artifacts:
      - path: tests/test_remove_stateful.py
        issue: "The summary fault intercepts unlink. The checkpoint fault stops at the first call."
    missing:
      - "Exercise add, shared summary updates and the checkpoint after vacuum."
---

# Phase 101 verification

The meeting removal phase remains open. I checked the integration merge 56e0fb72. The earlier failures reproduce on this branch. The fourth lead decision says “A local file has one identity, however it came in”.

## Observable truths

| Plan | Check | Result | Evidence |
| --- | --- | --- | --- |
| 01 | STO-004 return and single-store scenarios | Failed | Folder ingest restored an upload. All six selector probes retained the word. |
| 02 | STO-004 enrichment and manifest fixtures | Verified | test_cache_owners and test_manifest_edited_and_restored passed. |
| 03 | STO-004 No bytes left | Failed | test_no_bytes_left passed. The upload probes retained the word in the published database. |
| 03 | STO-004 interruption and readback | Verified | test_interruption_retry[between] and both test_cached_copy_remains cases passed. |
| 03 | STO-004 cache-folder scenario | Verified | test_original_in_translation_folder checked the diagnostic, path and retained bytes. |
| 04 | STO-004 generated histories | Failed | The generator lacks the upload transition and two write boundaries. |

## Reproduction

I used `nice -n 10 env HF_HUB_OFFLINE=1 .venv/bin/python` with mnv.cli.main in a fresh temporary project per selector and ID. Each project used this mnv.yaml.

```yaml
models: {embed: {type: hash}}
language: {mode: multilingual}
collections: {eng: {}}
routing: {rules: [{source: upload, collection: eng}]}
```

I wrote `Anna: distinctiveagenda` to Agenda.txt. I ran these commands with each selector below.

1. `mnv add Agenda.txt`
2. `mnv build`
3. `mnv ingest Agenda.txt --store index/eng`
4. `mnv remove <id> --yes [selector]`
5. `mnv build`
6. Repeat step 4.

Every command returned 0. I scanned the published layers.duckdb bytes and all files under .mnv/cache for distinctiveagenda.

| ID | Selector | Store marker | Source cache marker |
| --- | --- | --- | --- |
| Agenda | All | Present | Present |
| Agenda | --collection eng | Present | Present |
| Agenda | --store index/eng | Present | Present |
| agenda | All | Present | Absent |
| agenda | --collection eng | Present | Absent |
| agenda | --store index/eng | Present | Present |

In another project I ran add, build, `mnv remove agenda --yes` and `mnv ingest . --store index/eng`. All returned 0. The database contained distinctiveagenda again.

I also ran add, build, remove agenda with --yes, add the same file again and build. All five commands returned 0. With --store index/eng the store still had one removal record and no utterances. Without a selector the manifest and store each retained one removal record after the named restore.

The upload path becomes the file ID in upload.py. build.py:920 records source_key for that ID. store.py:715 uses path_key for direct ingest outside configured folders. removal_ids.py:7–13 hashes different inputs. Selection and readback follow only the chosen digest. manifest.py:331–359 checks configured folder sources during folder ingest.

## Test quality audit

The four removal test modules use active behavioral assertions. No disabled tests or circular expected outputs appeared. The folder alias case test_agenda_removal_table[all-after-local-Agenda] passed in 0.95 seconds. The table uses folder sources. The six upload cases from comment 18 are absent.

The generator checks actual DuckDB rows, manifest tables and file bytes. It includes named_alias and 19 fault labels. test_remove_stateful.py:270–275 intercepts unlink for summaries. remove_cache.py:120–121 also writes shared summaries through write_entry. The hook at test_remove_stateful.py:312–313 raises on the first checkpoint. manifest.py calls another checkpoint after vacuum. The generator has no add rule.

## Artifacts, wiring and data flow

All four artifact checks passed. The key-link query missed Python imports. I checked each link through the actual calls.

| Artifact | Link | Observed data flow |
| --- | --- | --- |
| src/mnv/remove.py | cli.py calls remove_meeting | Store and manifest rows drive the preview and publication. |
| tests/test_remove_cache.py | test_no_bytes_left patches enrich._summarize and runs enrich | Synthetic summaries reach meeting_notes, items and cache files before the scan. |
| src/mnv/remove_cache.py | remove.py calls inventory, cleanup and manifest.erase | Live records drive the cache inventory and readback. |
| tests/test_remove_stateful.py | RemovalHistory.command calls mnv.cli.main | The invariant reads actual files, manifest tables and DuckDB rows. |

## Checks

The full offline pytest run passed 4,592 tests in 616.17 seconds. The default selection excluded eight model tests.

I repeated all six upload cases with an empty folder source. I ran sync and build after each removal and then ingested the folder. All ten commands per case returned 0. The opposite ID and distinctiveagenda remained in utterances and in the store bytes in all six cases. The source cache results matched the table above.

The focused pytest run passed 88 tests including the 72 return cases, 12 folder alias cases, tracked paths and both reserved name tests. Those tests checked 64 hex characters and preserved 65. The four stateful tests passed in 29.58 seconds elapsed. The two removal modules total 310 lines against 328 in the earlier removal implementation at 726eb62. Ruff passed and strict OpenSpec validation passed all 26 items.

I used add and direct ingest with 1,800 synthetic entries per file. Both commands returned 0 for TXT, VTT, SRT, JSON and DOCX. The store contained all five meetings.

I ran `nice -n 10 env HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q` with the seven individual cases in the table. All passed in 2.25 seconds. The worker handles the full suite, timing and repository checks separately.

The three-dot diff passed git diff --check. The documentation commit 522e69ad touched only the design and two specifications under openspec/changes/one-store. I checked STO-004 and IDX-001. The diff adds no provider call or server endpoint. No shell probes, unresolved debt markers or deferred human checks appeared. No later phase covers these gaps.

## Requirements coverage

STO-004 maps to plans 01–04 and remains open. The upload probe reproduced the gap without external services. No human review is pending.

## Advisory

None.
