# Phase 40: Keyword and hybrid search - Context

**Gathered:** 2026-12-14
**Status:** Blocked: waits for phase 39 and for answers to the open questions below (ticket 100, grill step)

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
## Open Questions (NOT decisions; a person must answer before planning)

These points are deliberately left out of `<decisions>`. A planner must not treat any reading below as locked.

### OQ-1: Phase 39 (collections) is not in the code
- The order is settled by the sources. `.planning/ROADMAP.md` says Phase 40 "Depends on: Phase 39". `tasks.md` says "One ticket per group below, in this order".
- The code is missing. Base `1ae216c` has no collection config keys (`collections`, `routing.*`, `duplicates.*`, `source_priority`, `index_dir`), no `mnv build` and no per-collection stores (COL-006). Nothing sets `meetings.duplicate_of` (COL-004, COL-005).
- Ticket 99 builds phase 39. It is still at its classify step, in a parallel lane on the same base.
- SEM-004 depends on that work: the default collections, `--collection`, the "One collection" and "Duplicates hidden" scenarios, and the collection field of a result line. SEM-003 depends on it for the merge across stores, ordered by collection name. SEM-005 depends on it for `--collection`.
- Readings:
  - A: wait until ticket 99 is merged, then refresh this lane. This follows ROADMAP and tasks.md.
  - B: build only the `--store` paths now. This needs a person to approve a smaller scope, because SEM-004 and SEM-005 scenarios would stay unmet.
  - C: define the collection keys in this phase. This breaks the ticket's "out of scope: collections and routing" and collides with ticket 99.

### OQ-2: The collection field of a `mnv find` result under `--store DIR`
SEM-004 requires a collection field on every result line. A plain `--store` directory has no configured collection name. Readings:
- the store folder's base name (for example `index`);
- a fixed placeholder such as `-`.

### OQ-3: `mnv show <meeting_id>` without `--store` or `--collection`
SEM-005 gives no default. Readings:
- the store `index`, as `mnv semantic --store` defaults today (`src/mnv/cli.py`, `DEFAULT_INDEX_DIR`);
- search every configured collection in `--index-dir`, as `mnv find` does;
- a usage error.

### OQ-4: How `--speaker` matches
SEM-004 and MCP-008 (`openspec/changes/add-enrichment-and-access/specs/mcp/spec.md`) name the filter but give no match rule. Readings:
- exact match, case-sensitive;
- exact match, case-insensitive;
- substring match.
For a window or segment with several speakers, does any one speaker match?

### OQ-5: Whether `--to DATE` includes the end date
The SEM-004 "Date filter" scenario makes `--from` inclusive ("2026-11-10 or later"). No source covers `--to`. Readings:
- inclusive (dates up to and including DATE);
- exclusive.

### OQ-6: The "no items of that type" line
SEM-004 "Types not built yet" says one line and no result. It does not say:
- whether the line goes to standard output or standard error;
- the exit code (`openspec/specs/search/spec.md` "no match → exit code 0" is a precedent only, not a requirement);
- what happens with several `--type` values when only some are empty: one line per empty type, or one line only when every type is empty.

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
- **D-09:** `--type decision|commitment|quote`: no store table holds these types yet, so the command prints the "no items" line (stream and exit code: OQ-6). Source: SEM-004 "Types not built yet"; orchestrator assumption on ticket 100.

### README (CFG-001)
- **D-10:** `tests/test_config_docs.py::test_readme_configuration_table_matches_loader` requires the README table to match the loader at every commit. So the phase that adds a key also adds its row: phase 38 added `layers.*` (38-CONTEXT D-01), and phase 39 adds the collection keys. SEM-001 to SEM-005 add no configuration keys; `--index-dir`, `--limit` and the others are CLI options. Phase 40's CFG-001 work is to confirm that the table is complete after phase 39 and that the test covers every key in the loader. Source: tests/test_config_docs.py; CFG-001 (`openspec/specs/providers/spec.md`).

### Claude's Discretion
- Module layout (for example `src/mnv/keyword.py` and `src/mnv/find.py`), and the SQL shape of the BM25 query.
- The internal hit type, as long as D-04's fields are kept.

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
- `openspec/changes/add-enrichment-and-access/specs/mcp/spec.md` (MCP-008, a later consumer of SEM-003; context only)

### Prior phase context
- `.planning/phases/38-store-format-2-windows-and-segments/38-CONTEXT.md`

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
- The collection resolution and store paths from phase 39 (blocked: OQ-1).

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
