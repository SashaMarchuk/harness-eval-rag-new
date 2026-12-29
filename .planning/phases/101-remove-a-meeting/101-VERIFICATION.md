---
phase: 101-remove-a-meeting
verified: 2026-12-29T21:49:15Z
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
covered_digest: "v4:sha256:8dd7d554986a6746d06c738d362dd379b22ef4797787d19ae38335065d5685ab"
behavior_unverified: 0
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 4/6
  gaps_closed: [folder-source local-to-global alias, folder-source managed alias retry]
  gaps_remaining: [upload and named ingest aliases, upload restoration through folder ingest, generated write interruptions]
  regressions: [upload and named ingest aliases]
gaps:
  - truth: "STO-004, ticket 275, upload and named ingest aliases"
    status: failed
    reason: "Both managed selectors and the store selector report success with a second ID for the same file still in the selected store. Folder ingest can also restore a removed upload."
    artifacts:
      - path: src/mnv/store.py
        issue: "Direct ingest uses the path digest for an uploaded file."
      - path: src/mnv/removal_ids.py
        issue: "Selection sees a different digest on the upload row."
    missing:
      - "Test the two IDs for one uploaded file across all three selectors, including retry and build."
  - truth: "STO-004, ticket 275, generated write interruptions"
    status: failed
    reason: "The generated cases omit the shared summary update and the second manifest checkpoint."
    artifacts:
      - path: tests/test_remove_stateful.py
        issue: "The summary fault targets unlink. The checkpoint fault always raises at the first call."
    missing:
      - "Exercise the shared summary rewrite and the checkpoint after vacuum."
---

# Phase 101 verification

**Status** gaps_found. The roadmap lists STO-004 and four plans. The six plan checks cover the phase. The prior folder-source failures passed. A separate CLI probe found a retained transcript.

## Observable truths

| Plan | Check | Result | Evidence |
| --- | --- | --- | --- |
| 01 | STO-004 return and single-store scenarios | Failed | All 84 existing cases passed in 22.97 seconds. The separate upload probe failed on folder restoration and store scope. |
| 02 | STO-004 enrichment and manifest fixtures | Verified | test_cache_owners passed in 0.52 seconds. test_manifest_edited_and_restored passed in 0.34 seconds. |
| 03 | STO-004 No bytes left | Failed | test_no_bytes_left passed in 3.42 seconds. The upload probe below found the marker in the published store after successful removal and retry. |
| 03 | STO-004 interruption and readback | Verified | test_interruption_retry[between] passed in 1.30 seconds. Both test_cached_copy_remains cases passed in 0.52 seconds. |
| 03 | STO-004 cache-folder scenario | Verified | test_original_in_translation_folder passed in 0.95 seconds. The test checked the diagnostic, file path and retained bytes. |
| 04 | STO-004 generated histories | Failed | The worker timed test_generated_write_boundaries at 13.45 seconds, test_removal_histories at 8.87 seconds and test_mixed_history at 3.63 seconds. Two writes lack interruption coverage. |

The upload restoration probe also failed the return check. The 84 passing cases cover the existing fixtures.

## Reproduction

The third lead decision states “One function maps the requested id to its source digests”. I used a fresh temporary project per selector with the following configuration.

```yaml
models: {embed: {type: hash}}
language: {mode: multilingual}
collections: {eng: {}}
routing: {rules: [{source: upload, collection: eng}]}
```

I wrote `Anna: distinctiveagenda` to Agenda.txt. I invoked mnv.cli.main with the following arguments. Each command returned 0.

1. `mnv add Agenda.txt`
2. `mnv build`
3. `mnv ingest Agenda.txt --store index/eng`
4. `mnv remove Agenda --yes` with the selector shown below
5. `mnv build`
6. Repeat step 4.

| Selector | First and repeat exits | Remaining utterances | Source cache |
| --- | --- | --- | --- |
| All | 0, 0 | agenda, distinctiveagenda | Marker present |
| --collection eng | 0, 0 | agenda, distinctiveagenda | Marker present |
| --store index/eng | 0, 0 | agenda, distinctiveagenda | Marker present |

In all three projects the repeat printed `Agenda already removed`. I queried `SELECT meeting_id,text FROM utterances` and found the word in the database bytes. The file in .mnv/cache/upload still contained the same word. The original bytes matched. The store-only command omitted the remaining manifest location. A fresh run requesting lowercase agenda left the uppercase Agenda row in the same store under every selector.

upload.py uses the resolved path as the upload file ID. build.py:920 records a digest of that ID and the upload source. store.py:755 resolves configured folder sources only. The direct ingest therefore uses a path digest at store.py:715. The two records describe the same input file. select_removals in removal_ids.py sees unrelated digests. The readback in remove.py verifies the resulting subset.

The worker repeated the six combinations in fresh projects with an empty configured folder for sync. Both removals returned 0. The retry said "already removed". After sync and build, the opposite ID and marker remained in the utterances table and the database bytes in every case. With lowercase removal, both managed selectors cleared the manifest and source cache. With uppercase removal, both retained them. The store selector retained both as expected. All original bytes matched.

In another fresh project the worker ran `mnv add Agenda.txt`, `mnv build`, `mnv remove agenda --yes` and `mnv ingest . --store index/first`. The routing rule sent uploads to first. All four commands returned 0. The last command restored the marker under Agenda. The folder check in store.py:754–766 only resolves configured folder sources. The upload record uses a different digest.

## Previous findings

The 12 parametrized rows in test_remove.py:954–1013 passed. The test compares both digest pairs, manifest IDs, source cache and every store after each call and after sync and build. I also ran test_agenda_removal_table[all-after-local-Agenda] and test_agenda_removal_table[collection-initial-Agenda] separately. Both passed, in 1.20 and 0.88 seconds.

The state machine now includes named_alias. test_generated_write_boundaries permutes 19 fault labels and samples the source. It checks each fresh history before interruption, after retry, after sync and after build. The hooks cover cache removal, staged copy, publication, manifest deletions, record insertion, checkpoint and vacuum. The machine reads DuckDB and SQLite tables and scans actual files. It uses six fixed examples of eight steps with hash embeddings and local doubles.

The generated summary fault intercepts unlink in test_remove_stateful.py:270–275. A shared entry follows a separate write path in remove_cache.py:120–121. The worker created a shared summary with ten owners from two meetings. A fault at write_entry fired once and removal exited 1. Retry exited 0 with five owners left. This confirms a reachable write outside the generated cases. The checkpoint hook at test_remove_stateful.py:312–313 raises on the first call. The second checkpoint in manifest.py follows VACUUM and never reaches that hook.

## Artifacts, wiring and data flow

All four GSD artifact checks passed. The key-link query reported four missing string matches. Direct inspection and the CLI tests confirmed the Python imports and calls.

| Artifact | Link | Observed data flow |
| --- | --- | --- |
| src/mnv/remove.py | cli.py:674–676 calls remove_meeting | Store and manifest rows drive the preview and publication. |
| tests/test_remove_cache.py | test_no_bytes_left patches enrich._summarize and runs enrich | Synthetic summaries reach meeting_notes, items and cache files before the scan. |
| src/mnv/remove_cache.py | remove.py calls inventory, cleanup and manifest.erase | Live records drive the cache inventory. The command opens the published database and scans pending files. |
| tests/test_remove_stateful.py | RemovalHistory.command calls mnv.cli.main | The invariant reads actual files, manifest tables and DuckDB rows. |

## Additional evidence

- I ran individual checks with `nice -n 10 env HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/<module>.py::<test>`. The upload probe used the same offline interpreter and synthetic inputs.
- The worker ran the stateful and tracked-path tests together. Six passed in 26.62 seconds. Ruff and strict OpenSpec validation passed.
- The worker ingested 1,200 synthetic utterances in each of TXT, SRT, VTT, JSON and DOCX. A configured Markdown folder passed sync and build. Both cache types deleted 64-digit hexadecimal names and preserved 63 and 65 digits. The summary names included the JSON suffix.
- The removal modules contain 189 and 121 lines. The previous implementation at 726eb62 had 232 and 96 lines. The combined count fell from 328 to 310.
- The documentation commit 522e69a touched only design.md and the index and store specifications under openspec/changes/one-store. I checked D4, STO-004 and IDX-001. The three-dot diff passed git diff --check.
- The diff adds no provider call or server endpoint. No shell probes, unresolved debt markers or deferred human checks appeared in the phase files. No later phase covers the finding.

## Requirements coverage

STO-004 maps to plans 01–04 and remains open. The upload probe reproduced the gap without external services. No human review is pending.
