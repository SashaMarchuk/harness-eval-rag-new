# Phase 40: Keyword and hybrid search - Context

**Gathered:** 2026-12-14
**Status:** Ready for planning (ticket 100, grill step, third pass). Phase 39 is on this lane (merge commit of `ho/20261214-021519-9eace4`, which holds PR #103). OQ-1 to OQ-6 are answered.

<domain>
## Phase Boundary

Phase 40 delivers OpenSpec task group 3 of `openspec/changes/add-collections-and-hybrid-search/tasks.md`:
- SEM-001 (modified).
- The query-time ranking part of SEM-002.
- SEM-003, SEM-004 and SEM-005: hybrid ranking, `mnv find` and `mnv show`.
- The README configuration table rows of CFG-001.

The requirement text lives only in the delta spec `openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md`. Read it there; it is not restated here.

Out of scope:
- The `terms` table build (phase 38).
- Collections, routing, duplicate linking and `mnv build` (phase 39).
- The README routing example and the backup note (group 2).
- Keyword segmentation for Chinese, Japanese and Korean (proposal.md, Non-goals).

</domain>

<open_questions>
## Open Questions

None. All six were answered by the operator; see D-11 to D-16.
- OQ-1: ticket 100, comment 6, and the ticket's Decisions section (operator, home#253). PR #103 (ticket 99, phase 39) is merged into `origin/main` at `962c4fc`, and this lane now includes it.
- OQ-2 to OQ-6: the ticket's Decisions section (operator, home#253), announced in comment 9.

</open_questions>

<decisions>
## Implementation Decisions (settled from the sources)

### Ranking
- **D-01:** BM25 is computed at query time from the `terms` table and the per-type document lengths that phase 38 built. It uses k1 = 1.5 and b = 0.75 and loads no DuckDB extension. The query is folded with the same functions as the index: `mnv.terms.keyword_tokens`, which is `fold` (NFKD, combining marks dropped) followed by `mnv.index.tokenize`. Source: SEM-002; design.md D6; 38-CONTEXT D-10.
- **D-02:** Hybrid ranking uses reciprocal rank fusion with k = 60 and no score weighting. Each store's candidates come from one BM25 list and one vector list over the chosen types; each list holds the top 50. Each item is scored against its own type's length statistics. Source: SEM-003; design.md D6; SEM-002 (per-type lengths).
- **D-03:** The vector part reuses the SEM-001 dot product. Each store embeds the query with its own embedder (`store_embedder` in `src/mnv/semantic.py`), never `MNV_EMBEDDER`. Source: SEM-003 ("(SEM-001)"); SEM-001 "The store's embedder is used".
- **D-04:** Results merge in this order: fused score descending, then collection name, then id. Each hit keeps its vector score and a keyword-matched flag. Source: SEM-003.

### Commands
- **D-05:** `--store` and `--collection` are mutually exclusive on both `mnv find` and `mnv show`. Giving both is a usage error on standard error with a non-zero exit code. Source: SEM-004 ("`--store DIR` (one store) or `--collection NAME`"); SEM-005 (`[--store DIR | --collection NAME]`).
- **D-06:** `mnv find` filters are applied before ranking, and a date filter drops meetings without a date. `DATE` is ISO `YYYY-MM-DD`, the form the SEM-004 scenario uses. Source: SEM-004.
- **D-07:** `mnv semantic` keeps returning no windows. Today `_PROJECTIONS` in `src/mnv/semantic.py` already lists only segment, utterance and meeting. Phase 40 adds the SEM-001 "No windows" test on a format-2 store. Source: SEM-001.
- **D-08:** The keyword search runs on the read-only connection with `enable_external_access` false (`open_store_reader(..., guarded=True)` in `src/mnv/store.py`). Source: SEM-002 "Offline and locked".
- **D-09:** `--type decision|commitment|quote`: no store table holds these types yet, so the command prints the "no items" line (stream and exit code: D-16). Source: SEM-004 "Types not built yet"; orchestrator assumption on ticket 100.

### README (CFG-001)
- **D-10:** Phase 40 adds this milestone's configuration keys, each with its default, to the single README table under `## Configuration`, and extends `tests/test_config_docs.py::test_readme_configuration_table_matches_loader` so the check covers them. Re-checked on this lane after the phase 39 merge: the loader (`src/mnv/config.py`) has `index_dir` (default `index`, `INDEX_DIR_DEFAULT`), `collections.<name>` with `description` (optional), `routing.rules` (default no rules; each rule has the conditions `RULE_CONDITIONS` and one action of `RULE_ACTIONS`), `routing.classify_threshold` (default `0.8`, `CLASSIFY_THRESHOLD_DEFAULT`) and `duplicates.threshold` (`0.5`), `duplicates.review_threshold` (`0.3`) and `duplicates.source_priority` (default empty). The README table ends at `layers.segment_max_windows`, and the test builds its expected set only from models, `data_dir`, sources and layers, so the test passes without these rows. The earlier reading of D-10 ("confirm only") was wrong. Exact row wording is the planner's choice; the defaults must come from the loader. The README routing example and backup note stay out of scope (group 2, already written by phase 39). Source: CFG-001 (`openspec/specs/providers/spec.md`); tasks.md group 3 ("README: add this milestone's keys to the configuration table (CFG-001)"); ticket 100 body.

### Order
- **D-11:** Phase 40 builds all of SEM-001 to SEM-005 on a lane that includes phase 39, including the `--collection`, default-collection and duplicate paths. It does not ship only the `--store` paths. The condition is met: PR #103 (ticket 99) is merged, and commit `c466330` merged `ho/20261214-021519-9eace4` into this lane. Source: ticket 100 Decisions OQ-1 (operator, home#253) and comment 6; `.planning/ROADMAP.md` ("Depends on: Phase 39"); tasks.md ("in this order").

### Output details (operator, ticket 100 Decisions, home#253)
- **D-12 (OQ-2):** Under `mnv find --store DIR`, the collection field of each result line shows the store folder's base name (for example `index`). The same name is the collection tie-break of D-04. Source: SEM-004 "Result lines"; operator OQ-2.
- **D-13 (OQ-3):** `mnv show <meeting_id>` with neither `--store` nor `--collection` reads every configured collection in `--index-dir`, like `mnv find`. Meeting ids are unique across the service, so at most one store holds the id. Source: SEM-005; operator OQ-3.
- **D-14 (OQ-4):** `--speaker NAME` matches the exact name, case-insensitive, after the same folding as keywords (`mnv.terms.fold`: lower case, NFKD, combining marks dropped). For a window or segment with several speakers, a match on any one speaker counts. Source: SEM-004; SEM-002 folding; operator OQ-4.
- **D-15 (OQ-5):** `--to DATE` includes the end date, like `--from`. Source: SEM-004 "Date filter"; operator OQ-5.
- **D-16 (OQ-6):** For a requested type with no items, `mnv find` prints the "no items of that type" line on standard error and no result lines on standard output for that type, and exits 0. With several `--type` values, it prints one such line per empty type, then the results of the other types. Source: SEM-004 "Types not built yet"; operator OQ-6.

### Store resolution (settled from the sources)
- **D-17:** A collection's store is `<index_dir>/<collection>/layers.duckdb` (`config.index_dir / name / STORE_FILE`, as `src/mnv/build.py` writes it). `--index-dir` on `mnv find` and `mnv show` defaults to the configured `index_dir`, whose default is `index`. Source: SEM-004 ("`--index-dir`, default `index`"); README "Collections and routing" ("Each collection is its own store at `<index_dir>/<collection>/layers.duckdb`. The default `index_dir` is `index`."); COL-001.
- **D-18:** Duplicate hiding reads `meetings.duplicate_of` (set by `mnv build`, `src/mnv/duplicates.py`). Without `--include-duplicates`, items of a meeting whose `duplicate_of` is not null are dropped before ranking. Source: SEM-004 "Duplicates"; COL-005.

### Claude's Discretion
- Module layout (for example `src/mnv/keyword.py` and `src/mnv/find.py`), and the SQL shape of the BM25 query.
- The internal hit type, as long as D-04's fields are kept.
- The wording of error lines for edge cases the spec does not name (a configured collection whose store is not built yet, or no configured collection and no `--store`), as long as each follows the existing pattern: one line on standard error, exit code 1 (`_command_error`), and a hint to run `mnv build` or pass `--store`.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements (OpenSpec)
- `openspec/changes/add-collections-and-hybrid-search/proposal.md`
- `openspec/changes/add-collections-and-hybrid-search/design.md` (D1 one store per collection, D6 keyword search without an extension)
- `openspec/changes/add-collections-and-hybrid-search/tasks.md` (group 3)
- `openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md` (SEM-001 to SEM-005)
- `openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md`
- `openspec/changes/add-collections-and-hybrid-search/specs/layers/spec.md`
- `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md` (COL-004 to COL-006, which this phase consumes)
- `openspec/specs/providers/spec.md` (CFG-001)
- Ticket 100 Decisions section (operator, home#253): OQ-1 to OQ-6, part of the acceptance
- `openspec/changes/add-enrichment-and-access/specs/mcp/spec.md` (MCP-008, a later consumer of SEM-003; context only)

### Prior phase context
- `.planning/phases/38-store-format-2-windows-and-segments/38-CONTEXT.md`
- `.planning/phases/39-collections-routing-and-duplicates/39-CONTEXT.md`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/terms.py`: `fold`, `keyword_tokens` and `term_rows` (the index side of SEM-002).
- `src/mnv/semantic.py`: `rank_vector`, `store_embedder`, `open_store_embedder` and `semantic_search`.
- `src/mnv/store.py`: `open_store_reader(store_dir, guarded=True)` opens a read-only connection with external access off. The store has the `terms` table (line 145) and the `meetings.duplicate_of` column (line 104).
- `src/mnv/search.py`: `format_time`, `display_speaker` and `make_snippet`.
- `src/mnv/cli.py`: `_parse_limit` and the argparse subcommands. `mnv semantic --store` defaults to `DEFAULT_INDEX_DIR` (`index`).

### Established Patterns
- Usage errors go through argparse, to standard error, with a non-zero exit code. Command errors are one line with exit code 1 (`_command_error`).
- Tests use the `hash` embedder and the `tests/fixtures/ukrainian-meeting.txt` fixture (it contains `перенесли реліз на п'ятницю` and `Йосип`).

### Integration Points
- New `find` and `show` subcommands in `src/mnv/cli.py`.
- The collection configuration and store paths from phase 39: `Config.index_dir`, `Config.collections`, `STORE_FILE`, and `meetings.duplicate_of` (D-17, D-18).

</code_context>

<specifics>
## Specific Ideas

- The SEM-003 fusion example (1/61 + 1/63 against 2/62) becomes a unit test.
- `mnv show` positions are the utterance positions that EVAL-003 gold files cite (`openspec/changes/add-answers-and-evals/specs/eval/spec.md`).

</specifics>

<deferred>
## Deferred Ideas

None. Ideas outside scope go to a new ticket (AGENTS.md).

</deferred>

---

*Phase: 40-keyword-and-hybrid-search*
*Context gathered: 2026-12-14 (gsd-discuss-phase --auto, single pass, ticket 100 grill step)*
