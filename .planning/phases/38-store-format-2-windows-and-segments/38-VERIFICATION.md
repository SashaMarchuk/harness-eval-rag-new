---
phase: 38-store-format-2-windows-and-segments
verified: 2026-12-14T08:57:00Z
status: human_needed
score: 21/21 must-haves verified
covered_files:
  - .planning/phases/38-store-format-2-windows-and-segments/38-01-PLAN.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-01-SUMMARY.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-02-PLAN.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-02-SUMMARY.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-03-PLAN.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-03-SUMMARY.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-04-PLAN.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-04-SUMMARY.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-05-PLAN.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-05-SUMMARY.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-06-PLAN.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-06-SUMMARY.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-07-PLAN.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-07-SUMMARY.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-08-PLAN.md
  - .planning/phases/38-store-format-2-windows-and-segments/38-08-SUMMARY.md
  - README.md
  - src/mnv/cli.py
  - src/mnv/config.py
  - src/mnv/ingest.py
  - src/mnv/layers.py
  - src/mnv/mcp_fetch.py
  - src/mnv/mcp_query.py
  - src/mnv/store.py
  - src/mnv/terms.py
  - src/mnv/windows.py
  - tests/fixtures/topics.txt
  - tests/fixtures/ukrainian-meeting.txt
  - tests/test_cli_ingest.py
  - tests/test_cli_semantic.py
  - tests/test_config.py
  - tests/test_config_docs.py
  - tests/test_eval.py
  - tests/test_ingest_source_line.py
  - tests/test_layers.py
  - tests/test_layers_model.py
  - tests/test_mcp_fetch_payload.py
  - tests/test_mcp_query.py
  - tests/test_mcp_retrieval.py
  - tests/test_meeting_layer.py
  - tests/test_segments.py
  - tests/test_store.py
  - tests/test_terms.py
  - tests/test_topics_fixture.py
  - tests/test_windows.py
covered_digest: "v4:sha256:a519c1f4446d13c931e8e273728fea47a72aa07024bb4594eceb70ff3e1b351c"
behavior_unverified: 0
overrides_applied: 0
deferred:
  - truth: "STO-002 'Query on an openai store': a query refuses when the configured embed role's model or prefixes differ from the store (prefix half not implemented in mnv semantic / MCP query today, per 38-07-SUMMARY)"
    addressed_in: "Phase 40"
    evidence: "38-CONTEXT.md Phase Boundary puts this scenario in phase 40 (`mnv find`); Phase 40 goal: 'Deliver OpenSpec task group 3' (SEM-001 modified, `mnv find`). Phase 40's roadmap requirement list does not name STO-002 (see warning W-04)."
human_verification:
  - test: "Prohibition P1 (38-01, judgment tier): 'Ingest must not migrate, rewrite or delete a user's existing format 1 store; it refuses it and the file keeps its bytes'"
    expected: "Confirm the evidence is enough. LLM-judge verdict (non-authoritative): HOLDS. A copied store with format_version set to 1 was refused with exit 1 and the line 'unsupported layer store format 1: delete old/layers.duckdb and rebuild it with mnv ingest'; sha256 was the same before and after. Tests test_old_store_refusal_leaves_bytes_unchanged and test_old_store_is_refused_before_any_model_load pass."
    why_human: "Judgment-tier prohibition; an unattended verifier may only flag it, not sign it off (unverified-prohibition, human review recommended)."
  - test: "Prohibition P2 (38-01, judgment tier): 'Accent folding must not change any stored text a user reads; folding applies only to terms'"
    expected: "Confirm the evidence is enough. LLM-judge verdict (non-authoritative): HOLDS. In a store of tests/fixtures/ukrainian-meeting.txt, utterances.text and windows.text still contain 'Йосип' and 'п'ятницю' as written, window headers read 'Планування спринту | no date | Олена, Йосип, Марко', and no terms row contains 'й' (folded to 'и')."
    why_human: "Judgment-tier prohibition; flagged, not signed off (unverified-prohibition, human review recommended)."
  - test: "Prohibition P3 (38-07, judgment tier): 'A refused store (format 1, another embedder, another model or another prefix) must not cause any transcript text to be sent to a remote embedding provider'"
    expected: "Confirm the evidence is enough. LLM-judge verdict (non-authoritative): HOLDS for the 4 paths checked. Tests that assert fake.requests == [] and were read: test_openai_store_rejects_changed_prefix_before_provider_call (4 cases, prefix), test_ingest_refuses_changed_prefix_with_one_line (2 cases, prefix), test_format_1_openai_store_sends_no_request (format 1), test_openai_store_rejects_a_different_model_before_http (2 cases, model). All pass. No test covers a hash store with openai selected, so it was observed: a local listener on the configured base_url got 0 connections, and both runs exited 1 with 'store uses hash-256-v1, but selected openai:synthetic:small'."
    why_human: "Judgment-tier prohibition; flagged, not signed off (unverified-prohibition, human review recommended)."
---

# Phase 38: Store format 2, windows and segments - Verification Report

**Phase Goal:** Deliver OpenSpec task group 1 of `add-collections-and-hybrid-search`: store format 2 for `mnv ingest`, turn windows, topic segments over windows, the `terms` table build, the new fixtures, and an `mnv eval` check on the new store.
**Verified:** 2026-12-14T08:57:00Z
**Status:** human_needed. All 11 ticket criteria are MET. The status is not `passed` only because the PLANs declare 3 judgment-tier prohibitions. An unattended run must flag these for a person to sign off. Each has strong evidence that it holds.
**Re-verification:** No. This is the first verification.

## How the checks were run

- Every CLI command ran with the installed console script (`.venv/bin/mnv`) from scratch folders outside the repo (`$SCRATCH` below). Each folder held a copy of `data/` or of the fixtures. `HF_HUB_OFFLINE=1` was set. No `MNV_*` variables were set, and no `mnv.yaml` was present.
- No tracked file was written. `git status --short` was empty when checked after the full pytest run, after the targeted test runs, and before the commit.
- Store contents were read with read-only DuckDB connections from small scripts. Full-row snapshots cover every row of all 7 tables, embeddings included, sorted and compared with `cmp`.

## Ticket acceptance criteria

| # | Criterion | Status | Evidence |
|---|-----------|--------|----------|
| 1 | `mnv ingest data` (hash) prints per-meeting lines then `saved: index/layers.duckdb`; 3 meetings, 28 utterances; every utterance's segment is in its own meeting | MET | Ran `mnv ingest data --embedder hash` in `$SCRATCH/w1`. Output: `2026-11-03-weekly-sync: 13 utterances, 1 windows, 1 segments` / `2026-11-10-product-review: 9 utterances, 1 windows, 1 segments` / `2026-11-17-incident-retro: 6 utterances, 1 windows, 1 segments` / `saved: index/layers.duckdb`, exit 0. Queries: `count(meetings)=3`, `count(utterances)=28` (13/9/6). Utterances with no segment of the same meeting: 0. Null segment_id: 0. `store_info` = format_version `2`, embedder `hash-256-v1`, dimension `256`, query_prefix `''`, document_prefix `''`. `DESCRIBE` of all 7 tables matches the STO-001 column lists, plus `term_docs`. Time, date and speaker columns are nullable. Tests: `test_ingest_sample_writes_format_2_store`, `test_ingest_folder_in_order_leaves_bm25_and_other_files_alone` PASS. |
| 2 | Ingesting `data/2026-11-10-product-review.txt` gives 1 meeting, 9 utterances | MET | `mnv ingest data/2026-11-10-product-review.txt --store one --embedder hash` printed `2026-11-10-product-review: 9 utterances, 1 windows, 1 segments` / `saved: one/layers.duckdb`, exit 0. The store has one meeting row `2026-11-10-product-review` and 9 utterance rows. Test: `test_console_script_ingests_product_review` PASS. |
| 3 | Re-ingest is `unchanged` and identical; removing one line gives 8 utterances, no leftovers, other meetings unchanged | MET | Second `mnv ingest data` printed `unchanged` for all 3 meetings. The full-row snapshot before and after was byte-identical (`cmp`): store_info 5, meetings 3, segments 3, windows 3, utterances 28, terms 999, term_docs 37 rows. I then deleted line 6 (`[00:01:20] Anna: ...`) from the copied product review and re-ran. Output: `2026-11-10-product-review: 8 utterances, 1 windows, 1 segments`, the other two `unchanged`. Other-meeting rows were identical in every table. No-leftover proof: the re-ingested store's full snapshot equals that of a fresh store built from the edited copy (`cmp` equal). Product-review rows dropped from 9 to 8 utterances; `#u0009` is gone. No `terms` row lacks a `term_docs` row. Tests: `test_ingest_sample_twice_preserves_all_rows`, `test_reingest_replaces_only_the_edited_meeting` PASS. |
| 4 | Other embedder/prefix exits 1, one line, no change, no model load; format 1 refused with delete-and-rebuild; bad inputs exit 1, store unchanged | MET | All runs used a populated hash store whose sha256 began `d4b4caf6`. The sha256 was the same after every command below. `--embedder model2vec`: exit 1, 0 stdout lines, 1 stderr line `mnv: error: store uses hash-256-v1, but selected model2vec:minishlab/potion-base-8M@bf8b056651a2c21b8d2565580b8569da283cab23. delete the store to rebuild`. No model load: an empty `HF_HOME` stayed empty. Format 1 (a copy with `format_version='1'`): exit 1, `mnv: error: unsupported layer store format 1: delete old/layers.duckdb and rebuild it with mnv ingest`, sha256 unchanged. Missing path: `transcript file or directory not found: does-not-exist`. Empty folder: `no transcripts of an accepted type (.txt, .vtt, .srt, .json, .docx) in empty`. `README.md`: `not an accepted transcript type: README.md`. Header-only `.txt`: `cannot read data-empty.txt: no utterances`. Each case gave exit 1 and exactly 1 stderr line. With a new `--store` folder, no `layers.duckdb` was created in any case (see I-01). The prefix leg is test-only, because the CLI needs an openai provider: `test_ingest_refuses_changed_prefix_with_one_line[changed/unchanged]` asserts exit 1, empty stdout, one line naming `document_prefix` and both values, `fake.requests == []`, and an unchanged snapshot and sha256. `test_openai_store_rejects_changed_prefix_before_provider_call` covers 4 cases. More tests: `test_ingest_with_conflicting_backend_names_both_identities`, `test_backend_conflict_is_reported_before_model_construction`, `test_old_store_refusal_leaves_bytes_unchanged`, `test_old_store_is_refused_before_any_model_load`, `test_bad_input_leaves_no_partial_import` (16 cases). All PASS. |
| 5 | `index/index.json` byte-identical after `mnv ingest` | MET | In `$SCRATCH/w3`: `mnv index data` gave `meetings: 3`, `chunks: 4`, `saved: index/index.json`. sha256 before was `178041604dcf8a9847e4108712a7f74277fc440205f2fafa239820137fa5448e`. Then `mnv ingest data --embedder hash` ran, exit 0. sha256 after was `178041604dcf8a9847e4108712a7f74277fc440205f2fafa239820137fa5448e`, identical. |
| 6 | Weekly sync: 13 utterances, first/last ids and times, title, participants, duration, summary | MET | Store rows: 13 utterances. First is `2026-11-03-weekly-sync#u0001`, Anna, 5. Last is `#u0013`, start 260. Meeting: title `Weekly sync — 2026-11-03`, date `2026-11-03`, participants `['Anna','Marco','Priya']`, duration_seconds 260. The summary equals the texts at starts 5, 62 and 104 (00:00:05, 00:01:02, 00:01:44; ids u0001, u0004, u0006) joined with one space: `True`. Tests: `test_weekly_meeting`, `test_sample_records[path0]` PASS. |
| 7 | VTT retro: title `2026-11-17-incident-retro`, participants Priya, Omar, Anna | MET | Store row: title `2026-11-17-incident-retro`, participants `['Priya','Omar','Anna']`, source_file `2026-11-17-incident-retro.vtt`. Test: `test_webvtt_meeting` PASS. |
| 8 | Window budget, overlap rule, long-turn split 167/166/167, unpunctuated Ukrainian text, stable ids | MET | CLI: a 500-word speakerless file (`w001 ... w500`) gave `long: 1 utterances, 3 windows, 1 segments`. Window token counts were `[167, 166, 167]`. All 3 windows have range `long#u0001..long#u0001`, and the joined texts equal the turn text. `tests/fixtures/formats/ukrainian.txt` (300 words) gave 2 windows, max 178 tokens, and every source word is in a window. Stable ids: long.txt, topics.txt, ukrainian.txt and ukrainian-meeting.txt were each ingested into two fresh stores. `(window_id, first_utterance, last_utterance, text)` was equal in every case. Max window tokens on the sample data: 187, 112 and 102. Tests: `test_overlap_rule` (5 cases), `test_forty_turns_respect_budget`, `test_turn_at_budget_edge`, `test_long_turn_split_167_166_167`, `test_long_speaker_turn_pieces_within_budget`, `test_tokenless_utterances_keep_the_budget`, `test_prefix_over_budget_with_tokenless_utterances`, `test_unpunctuated_ukrainian_fixture`, `test_full_ukrainian_window_is_not_cut`, `test_window_ids_stable_across_two_stores`, `test_window_text_prefixes_known_speakers`, `test_window_header_is_stored_and_text_has_none`. All PASS. |
| 9 | Sample meetings each one segment `#s01`; topics.txt gives 3 segments at topic starts; segments cover every window and utterance once, in order | MET | Sample store segments are `2026-11-03-weekly-sync#s01`, `2026-11-10-product-review#s01` and `2026-11-17-incident-retro#s01`. Each has 1 window, and its utterance_ids count equals the meeting's utterance count (13, 9, 6). CLI on `tests/fixtures/topics.txt`: `topics: 24 utterances, 24 windows, 3 segments`. Segments are `topics#s01` from `topics#w0001`, `#s02` from `#w0009` and `#s03` from `#w0017`, 8 windows each. The flattened window_ids and utterance_ids equal the ordered window and utterance lists: `True`/`True` for every fixture checked. Tests: `test_sample_records` (3), `test_three_topics_segment_at_topic_starts`, `test_topics_fixture_has_three_disjoint_topics`, `test_topics_paragraphs_fit_one_window_each`, `test_long_segment_split_at_segment_max_windows`, `test_speakerless_long_turn_segments` (2), `test_gap_scores`, `test_boundaries`. All PASS. |
| 10 | terms table: Cyrillic keywords (`п'ятницю`, `РЕЛІЗ`) and accent folding (`Йосип` by `йосип`) | MET | Checked at the terms-table level (D-10), on a store of `tests/fixtures/ukrainian-meeting.txt`. `keyword_tokens("п'ятницю")` = `['п','ятницю']`, and the only window with both terms is `ukrainian-meeting#w0001`. That is the window whose text has `перенесли реліз на п'ятницю`. `РЕЛІЗ` gives `['реліз']`, which matches only `#w0001`. `йосип` gives `['иосип']`, which matches `#w0001` and `#w0002`. Those are exactly the windows whose text has `Йосип`. Tests: `test_ukrainian_meeting_keyword_windows[pyatnytsiu/upper-reliz]`, `test_accent_fold_finds_the_yosyp_window`, `test_fold_and_keyword_tokens` (7), `test_term_docs_one_row_per_item`, `test_terms_read_on_locked_connection_loads_no_extension`. All PASS. |
| 11 | Milestone 5 `mnv eval` thresholds pass on a format 2 store | MET | `mnv eval --file tests/eval/retrieval.json --store index` ran on the format 2 hash store in `$SCRATCH/w3`, exit 0. Results: `utterance_hit@5: 0.80` (threshold >= 0.70), `segment_hit@3: 1.00` (threshold >= 0.80), `meeting_hit@1: 0.75` (no threshold). segment_hit@3 is 1.00 by construction: each sample meeting is one segment (LAY-006 "The sample meetings"). Extra check: model2vec with cached weights and `HF_HUB_OFFLINE=1` gave `0.95` (>= 0.85), `1.00` (>= 0.90) and `0.80`. These match the 38-08-SUMMARY table. The thresholds come from EVAL-001 (`openspec/specs/retrieval-eval/spec.md`) and `tests/test_eval.py` lines 305-306 and 325-326. Tests: `test_hash_thresholds`, `test_sample_segment_hit_is_one_on_format_2` PASS; `-m model`: `test_model2vec_thresholds`, `test_model2vec_console_streams` PASS (2 passed). |

## Goal Achievement

### Observable Truths (roadmap success criteria plus the PLAN backstop truth)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| R1 | STO-001 scenarios (store tables, sample data, one transcript, BM25 untouched, bad input, old store) | VERIFIED | Criteria 1, 2, 4 and 5. The `DESCRIBE` output matches the store-table scenario. |
| R2 | STO-002 scenarios in phase-38 scope (twice, changed transcript, different embedder, different prefix) | VERIFIED | Criteria 3 and 4. "Query on an openai store" is deferred to phase 40 (see Deferred Items). |
| R3 | LAY-001 scenarios (weekly sync utterances; empty utterances skipped) | VERIFIED | Criterion 6; `test_whitespace_only_utterance_is_skipped` PASS. |
| R4 | LAY-003 scenarios (title/date/participants/duration, summary rule, weekly sync, WebVTT) | VERIFIED | Criteria 6 and 7; `test_extractive_selection`, `test_summary_*` and `test_duration_is_last_timed_start_in_record_order` pass in the full suite. |
| R5 | LAY-004 scenarios | VERIFIED | Criterion 8. |
| R6 | LAY-005 scenarios (window text, stable ids, header stored not returned) | VERIFIED | Criterion 8. The sample headers I queried are stored as `<title> \| <date> \| <speakers>`. `test_window_header_is_stored_and_text_has_none` PASS: it asserts the stored text does not start with `Weekly sync` and starts with `Anna: `. Checked at the row level, because `mnv find` is phase 40 (D-10). |
| R7 | LAY-006 scenarios (short meetings, gap similarity, boundaries, long segments split, cover, sample meetings, three topics) | VERIFIED | Criterion 9. `layers.py:204` runs `_boundaries(_gap_scores(window_vectors), settings.segment_max_windows)` over window vectors. |
| R8 | SEM-002 `terms` table build (ranking is phase 40) | VERIFIED | Criterion 10. Every item has one `term_docs` row (37 = 3 + 3 + 3 + 28 on the sample). `test_terms_read_on_locked_connection_loads_no_extension` PASS. |
| R9 | LAY-002 removed | VERIFIED | Segmentation now runs over windows, not utterances (`src/mnv/layers.py:204`). No `openspec/` file changed since phase start `a2191d3` (`git diff --stat a2191d3 HEAD -- openspec` is empty). |
| B1 | (38-01, `verification: backstop`) Two writers at once: the second gets `cannot write layer store` and changes nothing | VERIFIED (observed) | I held a read-write DuckDB connection on `index/layers.duckdb` and ran `mnv ingest data2 --embedder hash` (a changed copy) as a subprocess. Result: exit 1, stdout `''`, stderr `mnv: error: cannot write layer store index/layers.duckdb`. The store sha256 was the same before and after. |

**Score:** 21/21 (11 ticket criteria, 9 roadmap success criteria, 1 backstop truth). 0 are present but behavior-unverified.

### Prohibitions (PLAN `must_haves.prohibitions`)

| # | Prohibition | Tier | Verdict (non-authoritative LLM judge) | Flag |
|---|-------------|------|---------------------------------------|------|
| P1 | Ingest must not migrate, rewrite or delete a format 1 store | judgment | HOLDS: format 1 copy refused, sha256 unchanged; 2 tests pass | unverified-prohibition, human review recommended |
| P2 | Accent folding must not change stored text users read | judgment | HOLDS: Cyrillic text and headers stored as written; only `terms` folded | unverified-prohibition, human review recommended |
| P3 | A refused store must not send transcript text to a remote provider | judgment | HOLDS on the paths checked: the prefix, model and format 1 tests assert `fake.requests == []`; a hash store with openai selected was observed to make 0 connections | unverified-prohibition, human review recommended |

The phase is complete with 3 flagged prohibitions.

### Deferred Items

| # | Item | Addressed In | Evidence |
|---|------|--------------|----------|
| 1 | STO-002 "Query on an openai store". The prefix half of the query refusal is not in `mnv semantic` or the MCP query tools. They check only the model and dimension today (38-07-SUMMARY, line 212). | Phase 40 | 38-CONTEXT.md Phase Boundary; Phase 40 delivers `mnv find` (task group 3). See W-04. |

### PLAN truths outside the 11 ticket rows

One targeted named-test run gave `68 passed in 6.41s`:

| PLAN truth | Tests (all PASS) |
|------------|------------------|
| A failed ingest inside the transaction leaves rows as they were; a competing creator's published store is not overwritten (38-01) | `test_later_invalid_input_rolls_back_edited_meeting`, `test_initial_publication_preserves_competing_creator` |
| Meetings `a` and `a#b` keep their rows when the other is re-ingested (38-01) | `test_reingest_spares_meeting_whose_id_extends_another` |
| An unchanged file is not parsed, built or written (38-01) | `test_unchanged_ingest_does_not_parse_construct_or_write` |
| `utterances.source_line` from every reader; NULL for Whisper (38-03, 38-05) | `tests/test_ingest_source_line.py`, `test_ingest_stores_source_lines` |
| `layers.*` settings: defaults, file, env overrides, validation, README rows; a settings change alone keeps files unchanged (38-05) | `test_layers_settings_defaults_file_and_override`, `test_layers_invalid_values`, `tests/test_config_docs.py`, `test_ingest_uses_layers_settings`, `test_ingest_refuses_unknown_layers_key`, `test_layers_settings_change_alone_keeps_unchanged` |
| `describe_schema` lists all 7 tables; a format 1 store is still described (D-12, D-16) | `test_catalogue_describes_every_store_table`, `test_catalogue_describes_a_format_1_store` |
| MCP fetch returns every column except `embedding` (38-02) | `tests/test_mcp_fetch_payload.py` |
| `mnv semantic` works on a format 2 store (D-07) | `test_meeting_sample_in_custom_store`, `test_reader_nulls_flow_from_ingest_to_semantic` |
| Duration is the last timed start in record order (D-13) | `test_duration_is_last_timed_start_in_record_order` |
| D-11 ownerless segments (1,200 and 3,200 words) | `test_speakerless_long_turn_segments` (2 cases, in the 94-test run) |

### Required Artifacts

`gsd-tools query verify.artifacts` gave exit 0 on all 8 PLANs: 5/5, 3/3, 2/2, 2/2, 3/3, 2/2, 3/3 and 3/3 artifacts passed (23/23). The rows below are the main ones.


| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `src/mnv/windows.py` | token count, windows, long-turn split, header | VERIFIED | 274 new lines. Used by `layers.py`; exercised by the CLI runs above. |
| `src/mnv/terms.py` | fold, keyword tokens, term rows | VERIFIED | Used by `layers.py`; `terms` and `term_docs` filled in every store built. |
| `src/mnv/layers.py` | utterances, windows, segments over windows, meeting | VERIFIED | Called by `store.ingest`. |
| `src/mnv/store.py` | format 2 schema, refusal, idempotent re-ingest, transaction | VERIFIED | Criteria 1 to 4. |
| `src/mnv/config.py`, `README.md` | `layers.*` settings (D-01) | VERIFIED | `test_ingest_uses_layers_settings`, `test_config_docs` pass. |
| `tests/fixtures/topics.txt` | three disjoint topics, 8 windows each | VERIFIED | 24 windows, 3 segments. |
| `tests/fixtures/ukrainian-meeting.txt` | synthetic Ukrainian meeting with `перенесли реліз на п'ятницю` and `Йосип` | VERIFIED | Lines 3 and 8 contain the phrases; 16 utterances. |

### Key Link Verification

`gsd-tools query verify.key-links` gave exit 0 on all 8 PLANs: 4/4, 3/3, 1/1, 2/2, 4/4, 2/2, 2/2 and 3/3 links verified (21/21). The main links:

| From | To | Via | Status |
|------|----|-----|--------|
| `cli.py` `_run_ingest` | `store.ingest` | `ingest(args.path, args.store, embedder, role=..., layers=config.layers)` | WIRED |
| `store._write_store` | `layers.build_meeting_layers` | rows of windows, segments, terms and term_docs written in one transaction | WIRED (observed rows) |
| `layers.build_meeting_layers` | `windows.build_windows`, `terms.term_rows` | `_boundaries(_gap_scores(window_vectors), ...)` | WIRED |
| `eval.evaluate` | format 2 store | `mnv eval` read the new store | WIRED (0.80 / 1.00 / 0.75) |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| Sample ingest | `mnv ingest data --embedder hash` | 3 lines + `saved: index/layers.duckdb`, exit 0 | PASS |
| Idempotent re-ingest | same, again; full snapshot `cmp` | 3 `unchanged`, snapshots identical | PASS |
| Changed copy | delete line 6, re-ingest; compare with fresh store | 8 utterances; snapshot equal to fresh build | PASS |
| BM25 index untouched | `mnv index data`, `mnv ingest data`; `shasum` | `178041604dcf...` before and after | PASS |
| Refusals and bad input | model2vec, format 1, 4 bad inputs | exit 1, one line each, store sha unchanged | PASS |
| Concurrent writer | locked connection + `mnv ingest` | `cannot write layer store`, store unchanged | PASS |
| Eval (hash) | `mnv eval --file tests/eval/retrieval.json --store index` | 0.80 / 1.00 / 0.75 | PASS |
| Eval (model2vec, cached) | same on a model2vec store | 0.95 / 1.00 / 0.80 | PASS |

### Test Suite and Lint

| Command | Result |
|---------|--------|
| `uv run pytest` (full, once) | `1833 passed, 5 deselected in 129.80s (0:02:09)`, exit 0 |
| Named per-criterion tests (one targeted run) | `94 passed in 12.27s` |
| Named tests for the other PLAN truths (one targeted run) | `68 passed in 6.41s` |
| `HF_HUB_OFFLINE=1 uv run pytest -m model tests/test_eval.py` | `2 passed, 17 deselected in 2.28s` |
| `uv run ruff check .` | `All checks passed!`, exit 0 |

### Requirements Coverage

| Requirement | Source Plan | Status | Evidence |
|-------------|-------------|--------|----------|
| STO-001 | 38-01, 38-03, 38-05, 38-07 | SATISFIED | Criteria 1, 2, 4, 5 |
| STO-002 | 38-01, 38-07 | SATISFIED for phase-38 scope | Criteria 3, 4; query side deferred to phase 40 (REQUIREMENTS.md keeps it `[ ]`, correctly) |
| LAY-001 | 38-01, 38-03, 38-05 | SATISFIED | Criterion 6 |
| LAY-002 (removed) | 38-01 | SATISFIED | R9 |
| LAY-003 | 38-01 | SATISFIED | Criteria 6, 7 |
| LAY-004 | 38-01, 38-04, 38-05 | SATISFIED | Criterion 8 |
| LAY-005 | 38-01, 38-04 | SATISFIED | Criterion 8 |
| LAY-006 | 38-01, 38-02, 38-05, 38-08 | SATISFIED | Criterion 9 |
| SEM-002 (terms build) | 38-01, 38-06 | SATISFIED | Criterion 10 |

No requirements are orphaned. Every ID that ROADMAP.md lists for phase 38 is claimed by a plan.

### Anti-Patterns Found

No `TBD`, `FIXME` or `XXX` markers are in any of the 29 source, test, fixture and README files changed since phase start `a2191d3` (`grep -E '\bTBD\b|FIXME|XXX'` exit 1). No stubs were found: every new module is wired and produces the observed rows.

## Other gaps and notes (non-blocking)

| ID | Severity | Finding | Source |
|----|----------|---------|--------|
| W-01 | Warning | WR-02 (open): when every utterance has a time and file order differs from time order, a window's `first_utterance`/`last_utterance` can form an inverted id range. No sample or fixture triggers it. Both code fixes break LAY-001 or LAY-005 as written, so it needs an OpenSpec decision and a follow-up ticket. | 38-REVIEW.md, 38-REVIEW-FIX.md |
| W-02 | Warning | WR-03 (open): under D-11, a segment made only of long-turn pieces has empty `text` but ranks normally in `mnv semantic`. This follows LAY-006 and D-11 literally. It needs an OpenSpec decision. | 38-REVIEW.md, 38-REVIEW-FIX.md |
| W-03 | Warning | IN-05: `layers.*` settings are not stored in `store_info`. After a settings change, unchanged files keep their old windows (D-16), and nothing reports the mix. | 38-REVIEW.md |
| W-04 | Warning | The deferred STO-002 query scenario is only tied to phase 40 by 38-CONTEXT.md. Phase 40's roadmap requirement list (SEM-001 to SEM-005) does not name STO-002. Add it there, or to phase 39, so it is not lost. | ROADMAP.md, 38-07-SUMMARY.md |
| I-01 | Info | `mnv ingest <file with no utterances> --store NEW` exits 1 and creates no `layers.duckdb`, but leaves an empty `NEW/` folder. `store.ingest` runs `mkdir` before parsing. This predates phase 38 (commit `503acfb`) and does not break "store unchanged (or not created)". | observed in `$SCRATCH/w2` |
| I-02 | Info | `tests/test_command_provider.py` has timing-sensitive tests that failed intermittently under load in earlier runs (deferred-items.md). They passed in this run. | deferred-items.md |

## Human Verification Required

### 1. Prohibition P1: format 1 store kept as is
**Test:** Review the evidence that ingest never migrates, rewrites or deletes a format 1 store.
**Expected:** Agree with the verdict HOLDS. The store sha256 was unchanged after refusal, and `test_old_store_refusal_leaves_bytes_unchanged` passes.
**Why human:** This is a judgment-tier prohibition. An unattended verifier can only flag it.

### 2. Prohibition P2: folding only in `terms`
**Test:** Review the evidence that stored text, headers and summaries keep case and accents.
**Expected:** Agree with the verdict HOLDS. The Ukrainian store keeps `Йосип` and `п'ятницю` in text and headers, and no `terms` row has `й`.
**Why human:** This is a judgment-tier prohibition.

### 3. Prohibition P3: no provider call on a refused store
**Test:** Review the refusal tests listed in the frontmatter.
**Expected:** Agree with the verdict HOLDS. The prefix, model and format 1 refusal tests assert zero provider requests. A hash store with openai selected made 0 connections to a local listener. No other refusal path was checked.
**Why human:** This is a judgment-tier prohibition.

## Gaps Summary

There are no blocking gaps. All 11 ticket criteria and all 9 roadmap success criteria are met, with command output and passing named tests as evidence. The status is `human_needed` only because the plans declare 3 judgment-tier prohibitions. An unattended verifier must flag these, not sign them off. All three hold on the evidence. The open warnings W-01 to W-04 need requirement-owner decisions or follow-up tickets. None of them is a failed scenario of this phase.

---

_Verified: 2026-12-14T08:57:00Z_
_Verifier: Claude (gsd-verifier)_
