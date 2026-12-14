# Phase 38: Store format 2, windows and segments - Context

**Gathered:** 2026-12-14
**Status:** Ready for planning
**Ticket:** #98 (Store format 2, windows and segments). Discussion ran with `--auto`.

<domain>
## Phase Boundary

Group 1 of `openspec/changes/add-collections-and-hybrid-search/tasks.md`: store format 2 for `mnv ingest`, turn windows, topic segments over windows, the `terms` table build, the new fixtures, and an `mnv eval` check on the new store.

Requirements: STO-001, STO-002, LAY-001, LAY-003, LAY-004, LAY-005, LAY-006, LAY-002 (removed) and SEM-002 (only the `terms` table build). The requirement text is in the linked specs, not here.

Out of scope: collections, routing, duplicates, `mnv build`, `mnv route`, `mnv review` (phase 39); `mnv find`, `mnv show`, keyword and hybrid ranking, and the STO-002 "query on an openai store" scenario (phase 40).
</domain>

<decisions>
## Implementation Decisions

### Layer settings (open question Q1 from classification)
- **D-01:** Phase 38 adds the three `layers.*` settings named by LAY-004 and LAY-006 to the configuration loader now: `layers.window_max_tokens`, `layers.overlap_max_tokens` and `layers.segment_max_windows`, with the spec defaults. They follow CFG-001 (file, then `MNV_LAYERS__<KEY>` overrides; an unknown key under `layers` is an error that names it). `mnv ingest` uses them.
  - Source: LAY-004 and LAY-006 define these values as named settings, and this phase implements those requirements. CFG-001 (`openspec/specs/providers/spec.md`) defines how any setting is read. The later EVAL change (`openspec/changes/add-answers-and-evals/specs/eval/spec.md`) rebuilds a store with `layers.window_max_tokens: 100`, so the key must exist.
  - Because `tests/test_config_docs.py` requires the README configuration table to match the loader at every commit, phase 38 also adds the three README rows and extends that test. The group 3 README task (tasks.md) then covers phase 40's own keys.
  - Validation of values (whole numbers, sensible lower bounds) is Claude's discretion; it must not change the defaults.

### Utterance source line (open question Q2 from classification)
- **D-02:** `utterances.source_line` is the 1-based physical line number, in the decoded file, of the line where the utterance starts: the speaker line (speaker-line reader), the paragraph line (DOCX, which SRC-005 reads as text lines; paragraphs reader), or the first line of the first merged cue (WebVTT, SRT). For Whisper/WhisperX JSON, which has no lines, it is NULL, so the column is nullable.
  - Source: the project's only definition of a line number is the physical line in the decoded file (SRC-009 parse report "appended line numbers", ING-001 stray-line scenario, `_numbered_lines` in `src/mnv/ingest.py`). STO-001 lists the column without defining it; no scenario, command or later change reads it, so this choice changes nothing a user sees in this milestone.
  - The readers must carry the line number on `Utterance` (a new optional field defaulting to None), without changing what any reader returns today.

### Settled from the sources during classification (carried forward)
- **D-03:** `meetings.metadata` holds the header lines of SRC-008 (`Transcript.header`); `duplicate_of` is NULL in this phase (COL-004/COL-005 belong to phase 39); `end_seconds` comes from `Utterance.end_seconds` (NULL when the reader has none).
- **D-04:** `store_info.query_prefix` and `document_prefix` are empty strings for `hash` and `model2vec`; for `openai` they are the embed role's prefixes. A prefix mismatch is checked with the embedder check, before any model or provider is used (STO-002).
- **D-05:** The window budget counts the tokens of the window text as LAY-005 builds it, so `Name: ` prefixes count; every window, including pieces of a long turn with a speaker or with several utterances, stays within `layers.window_max_tokens`. The speakerless long-turn scenario of LAY-004 must give exactly 167/166/167.
- **D-06:** Format 1 stores are refused, not migrated (STO-001 "An old store"; LAY-002 migration note).
- **D-07:** Existing store readers (`mnv semantic`, `mnv eval`, the MCP server, the API and web meeting views) keep working on format 2 stores; proposal.md says `mnv semantic` keeps its layers and the milestone 5 MCP server works on any one `hash`/`model2vec` store.
- **D-08:** `tests/test_mcp_retrieval.py:413-414` expects the weekly sync to have more than one segment, which LAY-006 ("The sample meetings") makes false. The test keeps its strength by running its multi-segment part on a store with several segments (for example built from `tests/fixtures/topics.txt`); it is not weakened.
- **D-09:** The `mnv eval` check uses the EVAL-001 thresholds (`openspec/specs/retrieval-eval/spec.md`): `hash` utterance_hit@5 >= 0.70 and segment_hit@3 >= 0.80 in CI; `model2vec` >= 0.85 and >= 0.90 under `-m model` with cached weights only. The numbers go in the PR.
- **D-10:** Scenarios that need `mnv find` (Cyrillic keywords, accent folding, offline search, header not returned) are checked on the `terms` table and window rows (orchestrator assumption on ticket #98).

### Settled at the plan step from research open questions (orchestrator, --auto)
- **D-11:** A segment that owns no utterance (possible when a long turn is split into pieces, RESEARCH Pitfall 10) follows LAY-006 literally: `utterance_ids` = `[]`, `text` = `""` (its utterance texts joined), `start_seconds` and `last_start_seconds` NULL (no first or last utterance of its own; time columns accept null, STO-001), `speakers` = the speakers of its windows in order of first appearance, embedding = unit mean of its window vectors. Coverage stays exact. Changing the text rule would need an OpenSpec change, not a plan choice. Build code must not index `members[0]` on an empty list; tests cover a 1,200-token and a 3,200-token speakerless utterance.
- **D-12:** `describe_schema` lists every table of the store, including `windows`, `terms` and the per-type length table, each column with a one-line description. Source: MCP-002 "each table with its columns" (`openspec/specs/mcp/spec.md`); its scenario says the four old tables "are listed", which still holds. `mcp_fetch` returns `SELECT * EXCLUDE (embedding)` so the new columns appear (MCP-006 "the item ... without its embedding").
- **D-13:** Meeting duration follows the active LAY-003 wording: the start time of the last utterance (in reader order) that has a time. LAY-003 is MODIFIED in this change and supersedes the older 35-D04 "largest known start" rule. Add a `[30, None, 5]` -> 5 test and update the 35-D04 test docstring.
- **D-14:** `source_line` for WebVTT/SRT is the first line of the first merged cue block, as D-02 says (the identifier line when present, else the timing line); a stray-text utterance uses its first kept line. `source_line` is excluded from `Utterance` equality so existing reader assertions stay valid; new reader tests pin the line numbers for every reader.
- **D-15:** Value validation for `layers.*` (D-01, Claude's discretion made concrete): whole numbers; `window_max_tokens` >= 50 (a speaker name is at most 40 characters, SRC-006, so prefix plus one token always fits); `0 <= overlap_max_tokens < window_max_tokens`; `segment_max_windows` >= 6 (below that no split point leaves two parts of 3 windows). Invalid values are a configuration error that names the key.
- **D-16:** Changed `layers.*` settings do not by themselves mark an unchanged file as changed (STO-002 keys only on meeting id and file SHA-256). Readers (`mnv semantic`, `mnv eval`, MCP) are not changed to refuse format 1 stores; STO-001's refusal is for `mnv ingest`.
- **D-17 (correction to D-07):** The API and web meeting views read `index/index.json`, not the DuckDB store (RESEARCH Pitfall 9), so this phase changes no user-facing page and needs no PRC-001 screenshot.

- **D-18:** Degenerate speaker prefix. LAY-005 fixes the window text (`Name: ` before each utterance of a known speaker) and LAY-004 fixes the budget. Both cannot hold when a speaker name alone has `window_max_tokens` tokens or more; this is reachable only through unbounded WebVTT voice tags or Whisper speaker labels (SRC-006's 40-character limit applies to speaker lines). In that case only, the piece window holds the prefix plus one token of text and may exceed the budget; the text is never cut and the name is never shortened, so no transcript text is lost (SRC-007). Every other window stays within budget (D-05). A test pins the case. This is flagged to the requirement owner as a possible OpenSpec note; it does not change any sample or fixture behaviour.

### Claude's Discretion
- Column types of `metadata` and of the per-type document length table, and that table's name (SEM-002 does not fix them).
- Validation rules for the `layers.*` values.
- Module layout for windows, segments and terms.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Active change
- `openspec/changes/add-collections-and-hybrid-search/proposal.md` — scope, impact on existing commands
- `openspec/changes/add-collections-and-hybrid-search/design.md` — D5 (windows and segments), D6 (keyword search without an extension)
- `openspec/changes/add-collections-and-hybrid-search/tasks.md` — group 1
- `openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md` — STO-001, STO-002
- `openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md` — LAY-001, LAY-003 to LAY-006, LAY-002 removed
- `openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md` — SEM-002 (terms build only)

### Current behaviour that constrains this phase
- `openspec/specs/providers/spec.md` — CFG-001 (configuration keys), CFG-005 (`max_input_chars`)
- `openspec/specs/sources/spec.md` — SRC-005, SRC-007 (300-word Ukrainian fixture), SRC-008 (header/metadata), SRC-009 (line numbers)
- `openspec/specs/retrieval-eval/spec.md` — EVAL-001 thresholds
- `openspec/specs/mcp/spec.md` — MCP-002, MCP-006 (must keep working on format 2)
- `openspec/specs/embeddings/spec.md` — embedder names and selection
- `openspec/changes/add-answers-and-evals/specs/eval/spec.md` — later use of `layers.window_max_tokens`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/layers.py`: `_gap_scores`, `_boundaries` (similarity-dip rule over utterances; LAY-006 reuses it over windows), `_extractive_summary`, `build_meeting_layers`.
- `src/mnv/store.py`: `_create_schema`, `_write_store` (one transaction, SHA-256 unchanged check, embedder check before model load), `ingest` (staged publish by hard link).
- `src/mnv/index.py`: `tokenize` (`[^\W_]+` on lower-cased text).
- `src/mnv/ingest.py`: `Utterance`, `Transcript.header`, `_numbered_lines`.
- `tests/fixtures/formats/ukrainian.txt`: the 300-word unpunctuated Ukrainian text (SRC-007).
- `src/mnv/config.py`: loader with unknown-key errors and `MNV_*` overrides.

### Established Patterns
- `FORMAT_VERSION` in `store.py` is `"1"`; `_relax_null_columns` exists only for format 1 stores and goes away with the refusal.
- Errors reach the CLI as `StoreError` with one line.

### Integration Points
- `src/mnv/cli.py` `ingest` command; `src/mnv/eval.py`, `src/mnv/semantic.py`, `src/mnv/mcp_fetch.py`, `src/mnv/mcp_query.py` read the store.
- `tests/test_config_docs.py` ties README configuration rows to the loader.

</code_context>

<specifics>
## Specific Ideas
- Fixture `tests/fixtures/topics.txt`: three topics with disjoint vocabularies, each long enough for 8 windows (LAY-006).
- Synthetic Ukrainian meeting contains `перенесли реліз на п'ятницю` and `Йосип` (SEM-002 scenarios).
</specifics>

<deferred>
## Deferred Ideas
None.
</deferred>

---

*Phase: 38-store-format-2-windows-and-segments*
*Context gathered: 2026-12-14*
