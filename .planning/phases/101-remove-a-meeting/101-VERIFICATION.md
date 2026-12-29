---
phase: 101-remove-a-meeting
verified: 2026-12-29T20:39:34Z
status: gaps_found
score: 4/6 must-haves verified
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
covered_digest: "v4:sha256:bf44ff996fcc287d5b62459d908b7b07db57f0d5dcb1e5b45ebe0091ed52a094"
behavior_unverified: 0
overrides_applied: 0
gaps:
  - truth: "STO-004, ticket 275, global removal after local removal"
    status: failed
    reason: "The command reports success with a live manifest row and cached transcript under the normalized ID."
    artifacts:
      - path: src/mnv/remove.py
        issue: "The selector sees the local removal record but does not use its source digest."
    missing:
      - "Check both IDs and source cache bytes after local removal, sync, build and global removal."
  - truth: "STO-004, ticket 275, repeated removal by a direct ingest ID"
    status: failed
    reason: "Both managed selectors exit 1 on the second call when the stored ID differs from the manifest ID."
    artifacts:
      - path: src/mnv/remove.py
        issue: "The manifest record uses the normalized ID and the store skips the requested ID."
    missing:
      - "Exercise a repeated call for a direct ID that differs from its manifest ID."
  - truth: "STO-004, plan 04, generated interruption coverage"
    status: partial
    reason: "The state machine models five fault positions. The separate interruption test covers additional writes."
    artifacts:
      - path: tests/test_remove_stateful.py
        issue: "No generated fault at the staged copy or individual manifest writes."
    missing:
      - "Exercise the missing write boundaries within generated histories."
---

# Phase 101 verification

**Status** gaps_found. Initial verification of the removal phase. The roadmap lists STO-004 with four plans and no separate success criteria. The six plan checks below cover that requirement.

## Observable truths

| Plan | Check | Result | Evidence |
| --- | --- | --- | --- |
| 01 | STO-004 return and single-store scenarios | Verified | test_return_rule passed 72 cases. test_single_store_preview_and_scope checked unchanged bytes on preview, shared translations, the second store, sync, build and final global removal. test_local_removal_survives_build and test_single_store_external passed. |
| 02 | STO-004 enrichment and manifest fixtures | Verified | test_cache_owners and test_manifest_edited_and_restored passed. They checked live cache owners, stale files, removed rows and hashed records. |
| 03 | STO-004 No bytes left | Failed | test_no_bytes_left and test_standalone_preview_and_duplicate passed. An independent probe found the transcript in the source cache after a successful global removal. |
| 03 | STO-004 interruption and readback scenarios | Verified | test_interruption_retry[between] reopened both stores. test_cached_copy_remains passed both variants. test_readback_detects_unpublished_rows and test_readback_detects_orphan_utterances passed. |
| 03 | STO-004 cache-folder scenario | Verified | test_original_in_translation_folder and test_original_in_enrichment_folder checked the diagnostic, path and retained bytes. test_refuse_cache_file passed ten cases. |
| 04 | STO-004 generated histories | Failed | test_removal_histories passed in 8.05 seconds and test_mixed_history in 4.59 seconds. The machine covers only five interruption positions. |

## Reproduction

I ran the CLI in a temporary project with hash embeddings, multilingual mode, folder source team at originals and routing from team/ to collection eng. The source originals/team/Agenda.txt contained one synthetic speaker line with the marker distinctiveagenda.

1. `mnv sync` and `mnv build` produced the ID `agenda`.
2. `mnv ingest originals/team/Agenda.txt --store index/eng` added `Agenda`.
3. `mnv remove Agenda --yes` returned 0 and listed both store IDs and the manifest row. The manifest file list was empty and the marker scan of both tool trees found no hits.
4. The identical command returned 1 with `meeting not found: Agenda`. Repeating the experiment with `--collection eng` produced the same 0 then 1.

The first call removed the data. In remove.py:106 the record takes the manifest ID. The loop at line 64 skips store records for that digest. On repeat, neither the store nor the manifest recognizes the requested ID. The separately passing test_interrupted_alias_removal uses a different selection for managed retries.

I repeated steps 1 and 2 in a fresh project, then ran `mnv remove Agenda --store index/eng --yes`, `mnv sync`, `mnv build` and `mnv remove Agenda --yes`. All four exited 0. Build correctly reported one blocked meeting. The last command printed `kept .mnv/cache/team/e5bec9c7c8642b10.txt`. The manifest still listed `agenda` and the cached file still contained `distinctiveagenda`.

The first lead decision states “A later removal without an option also clears the source cache and the manifest.” In remove.py:95–106 the selector takes only live IDs. The record at lines 136–140 allows the command to continue with an empty target set. The final checks therefore miss the remaining copy.

## Artifacts, wiring and data flow

The GSD artifact query passed all four plans. The link query missed the Python imports. Direct inspection and the CLI tests verified each call.

| Artifact | Link | Observed data flow |
| --- | --- | --- |
| src/mnv/remove.py | cli.py:671–675 imports and calls remove_meeting | Store rows and manifest rows drive the preview and publication. The CLI prints the returned lines. |
| tests/test_remove_cache.py | test_no_bytes_left patches enrich._summarize and runs enrich | Synthetic summaries reach meeting_notes, items and cache files before the scan. |
| src/mnv/remove_cache.py | remove.py calls inventory, cleanup and manifest.erase | The inventory reads live records and file names. The command reopens the published database and checks pending files. |
| tests/test_remove_stateful.py | RemovalHistory.command calls mnv.cli.main | The invariant reads actual files, manifest tables and DuckDB rows. The machine uses two sources and collections, six examples and eight steps. |

The state machine patches Path.unlink, os.replace and manifest.erase at lines 218–275. It retries before the next invariant. It does not interrupt the staged copy, summary deletion or individual manifest writes. The separate test_interruption_retry parametrization lists 19 stages.

## Additional evidence

- The second lead decision states “The translation cache the selected store uses is emptied completely”. test_single_store_preview_and_scope checked the shared and local caches. test_unknown_collection_origin and test_same_id_in_direct_and_configured_stores passed.
- test_reserved_names, test_stale_source_cache_names, test_legacy_index and test_selection_managed passed. The lead authorized reading the old index for shape inspection. The diff leaves index and search commands outside the change.
- The documentation commit 522e69a touched only the design and the index and store specifications. I checked D4, STO-004 and the IDX-001 wording. The removal files total 325 lines against 328 at 726eb62. The three-dot diff passed git diff --check.
- I ran each named test using `nice -n 10 env HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/<module>.py::<test>`. No shell probes were declared. The parent runs the full repository checks separately.
- No unresolved debt markers or deferred human checks appeared in the phase files. No later phase covers the three gaps.

## Independent checks

The worker repeated both managed removal sequences with the synthetic marker `zanzibarquartz`. The unqualified removal after the local removal left a cache file byte for byte equal to the original. The user's file survived. Both managed retries returned 1. The local retry returned 0.

The worker ran 103 focused tests covering return rules, cache handling, reader overlap, query bounds, timeouts, concurrent requests and replay. All passed. The fixed state machine took 6.62 seconds and the mixed history took 3.06 seconds. Both tracked-path tests passed.

Direct ingest, sync and build accepted 600 utterances each in TXT, VTT, SRT, Whisper JSON and DOCX. The two cache probes retained 63 and 65 hexadecimal characters and removed 64, with the respective suffixes. All five source files survived.

## Requirements coverage

STO-004 maps to plans 01–04 and remains open. The three findings have reproducible evidence. No human review is pending.
