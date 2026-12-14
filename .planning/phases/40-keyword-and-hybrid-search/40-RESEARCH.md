# Phase 40: Keyword and hybrid search - Research

**Researched:** 2026-12-14
**Domain:** Query-time BM25 over a DuckDB term table, reciprocal rank fusion, two new CLI commands (`mnv find`, `mnv show`), README configuration table (Python 3.11+, DuckDB 2.0.1, numpy, argparse)
**Confidence:** HIGH for ranking, filters and store access, which were read in the code and run in scratch probes this session. MEDIUM for output-format details (see the Assumptions Log).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
(Copied verbatim from `.planning/phases/40-keyword-and-hybrid-search/40-CONTEXT.md` `<decisions>`.)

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

### Deferred Ideas (OUT OF SCOPE)
None. Ideas outside scope go to a new ticket (AGENTS.md).

Also out of scope (CONTEXT `<domain>`): the `terms` table build (phase 38); collections, routing, duplicate linking and `mnv build` (phase 39); the README routing example and the backup note (group 2); keyword segmentation for Chinese, Japanese and Korean.
</user_constraints>

<phase_requirements>
## Phase Requirements

Full text: `openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md` (SEM-001 to SEM-005), `openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md` (STO-002 "Query on an openai store", run through `mnv find`), `openspec/specs/providers/spec.md` (CFG-001).

| ID | Description | Research Support |
|----|-------------|------------------|
| SEM-001 | Semantic search across layers (modified: `all` = utterance, segment, meeting; "No windows") | Most scenarios are already covered by `tests/test_cli_semantic.py`; only "No windows" is new (Validation map). Do not touch `_PROJECTIONS` (Pitfall 1). |
| SEM-002 | Keyword index for any script (query-time BM25 part) | BM25 SQL (Code Examples), run on a guarded connection; folding via `keyword_tokens`; probe results for `п'ятницю`, `РЕЛІЗ`, `йосип`. |
| SEM-003 | Hybrid ranking (RRF k=60, top 50 + top 50, merge by score, collection, id) | `fuse()` pattern, keyword flag and vector score map (Pattern 3); fusion-arithmetic unit test. |
| SEM-004 | `mnv find` command (options, filters, result lines, duplicates, types not built, bad limit) | CLI pattern (Pattern 4), store resolution (Pattern 2), filters (Pattern 5), output format (Pattern 6), test fixtures (Validation). |
| SEM-005 | `mnv show <meeting_id>` with positions | `show` reader (Code Examples), ordered by `position`, no embedder. |
| STO-002 (query scenario) | `mnv find` on an openai store whose configured model differs: one error naming both models, no provider call, exit 1 | Already enforced by `openai_store_dimension` before any provider is built (store.py:58-61); `find` must resolve all store embedders before printing. |
| CFG-001 (README rows, D-10) | README table lists every configuration key with its default | Rows and loader-derived expectations (Pattern 7). |
</phase_requirements>

## Project Constraints (from CLAUDE.md / AGENTS.md)

- Install `uv sync`; tests `uv run pytest`; lint `uv run ruff check .` (line length 100, `pyproject.toml` `[tool.ruff] line-length = 100`). [VERIFIED: AGENTS.md; pyproject.toml:47-48]
- The core runs offline. Tests and CI never call a network model or download weights. The default suite uses the `hash` embedder. The autouse fixture sets `monkeypatch.setenv("MNV_EMBEDDER", "hash")` and `monkeypatch.setenv("HF_HUB_OFFLINE", "1")` for every test not marked `model`. [VERIFIED: tests/conftest.py:174-178]
- Every change comes with tests. Never skip or weaken a test. [AGENTS.md]
- Do only what the ticket asks; put extra ideas in a new ticket. [AGENTS.md]
- Never write a local user folder (`/Users/<name>/...`, `/home/<name>/...`) into a tracked file, plans included; write `~/...` or repo-relative paths. `tests/test_no_local_paths.py` checks every tracked file. [VERIFIED: tests/test_no_local_paths.py:12-13, `LOCAL_PATH = re.compile(r"/(?:Users|home)/(?!<)[A-Za-z0-9._-]+/")`]
- PRs and code comments in English. [AGENTS.md]
- PRC-001 (screenshot for user-visible page changes) does **not** apply: `find` and `show` are CLI commands; no HTML, CSS, JS, template, static file or `web.py`/`api.py` changes are needed.
- Requirement text lives only in `openspec/`; GSD never edits `openspec/`. Read the linked spec before planning. [AGENTS.md]

## Summary

Everything this phase needs already exists in the store. Phase 38 built `terms(item_type, item_id, term, tf)` and `term_docs(item_type, item_id, meeting_id, length)` for every utterance, window, segment and meeting. Phase 39 built one store per collection at `<index_dir>/<collection>/layers.duckdb` and set `meetings.duplicate_of`. Phase 40 adds query code only. It adds no table, no migration and no package.

A scratch probe (not committed) built a `hash` store from `data/` plus `tests/fixtures/ukrainian-meeting.txt`. It ran the full hybrid path on a `guarded=True` connection: SQL BM25 across the chosen types with per-type statistics, date and duplicate filters in SQL, hash vector scores in numpy, and RRF with k = 60. Results: `п'ятницю` and `РЕЛІЗ` return `ukrainian-meeting#w0001` first, `йосип` returns a Йосип window first, and `status --from 2026-11-10` returns only the 11-10 and 11-17 windows. The undated Ukrainian windows are dropped. `enable_external_access` stayed `False`, and no extension was loaded.

The main risks are regressions, not missing features. First, `_PROJECTIONS` in `semantic.py` must not get a `window` entry. `rank_vector` uses every entry under `--layer all`, so that one change would break SEM-001 "No windows", `mnv eval` and the MCP server. `mnv find` needs its own projections. Second, DuckDB refuses a second connection to the same file with a different configuration. A test that keeps a plain `duckdb.connect` open while `mnv find` opens a guarded reader gets a `ConnectionException`.

**Primary recommendation:** Add a new module `src/mnv/find.py` with four parts: a pure `fuse()` function, a SQL BM25 query, a per-store candidate loader with SQL date and duplicate filters plus a Python speaker filter, and a `show_meeting()` reader. Wire `find` and `show` into `cli.py` with their own argparse types (limit 1–50, ISO date, repeatable `--type` and `--collection`). Reuse `open_store_embedder` for the store's embedder and the openai model check. Leave `semantic.py`'s `_PROJECTIONS` and `rank_vector` unchanged.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Query parsing and validation (limit, date, type, store/collection exclusivity) | CLI (`src/mnv/cli.py`, argparse) | — | Usage errors must go to stderr with exit 2 before any store is opened (existing `_UsageError` pattern). |
| Store resolution (`--store`, `--collection`, default collections, `--index-dir`) | Query module (`src/mnv/find.py`) | Config (`Config.index_dir`, `Config.collections`) | Pure path logic over the configuration; D-17. |
| BM25 scoring | Database (DuckDB SQL on `terms`/`term_docs`/`meetings`) | — | Core SQL only (`ln`, `list_contains`, `unnest`); no extension (D-01, D-08). |
| Vector scoring | Query module (numpy dot product) | Embedder (`open_store_embedder`) | Same math as `rank_vector` (D-03). |
| Fusion and cross-store merge | Query module (pure Python) | — | Deterministic, easily unit-tested (SEM-003). |
| Date and duplicate filters | Database (SQL `WHERE` on `meetings`) | — | Simple column predicates. |
| Speaker filter | Query module (Python) | — | Needs `mnv.terms.fold` (NFKD); DuckDB `strip_accents`/`lower` would not match it exactly. |
| Output formatting and redaction | CLI (`_print_output`, `strip_control_chars`) | — | Same safety path as `mnv semantic`. |

## Standard Stack

### Core (all already installed; no new dependency)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| duckdb | 2.0.1 (pinned `"duckdb==2.0.1"`) | Store reads, BM25 SQL | Already the store engine [VERIFIED: pyproject.toml:8; `uv run python -c "import duckdb"` → `2.0.1`] |
| numpy | 2.5.5 (installed) | Dot products | Already used by `rank_vector` [VERIFIED: local run] |
| argparse (stdlib) | Python 3.12.16 local; CI `python-version: "3.11"` (.github/workflows/ci.yml:21) | New subcommands | Existing CLI pattern [VERIFIED: src/mnv/cli.py] |
| unicodedata (stdlib) | — | Fold for speaker match via `mnv.terms.fold` | Already used by `terms.py` |

### Project modules to reuse
| Module / symbol | What it gives | Evidence |
|---|---|---|
| `mnv.terms.keyword_tokens` | Query terms, folded like the index | terms.py:20-22 `return tokenize(fold(text))` [VERIFIED] |
| `mnv.terms.fold` | NFKD, combining marks dropped, **case kept** | terms.py:13-17 `"""Remove accents: NFKD, then drop every combining mark. Case is left to `tokenize`."""` [VERIFIED] |
| `mnv.index.K1`, `mnv.index.B` | `K1 = 1.5`, `B = 0.75` | index.py:17-18 [VERIFIED] |
| `mnv.semantic.open_store_embedder` | Store's embedder; openai model check before any provider call; closes remote client | semantic.py:95-107 [VERIFIED] |
| `mnv.store.open_store_reader(dir, guarded=True)` | `read_only=True`, `{"enable_external_access": "false", "lock_configuration": "true"}` | store.py:73-79 [VERIFIED] |
| `mnv.store.STORE_FILE`, `FORMAT_VERSION` | `STORE_FILE = "layers.duckdb"`, `FORMAT_VERSION = "2"` | store.py:26-27 [VERIFIED] |
| `mnv.search.format_time`, `display_speaker`, `strip_control_chars`, `NO_TIME`, `UNKNOWN_SPEAKER` | `NO_TIME = "--:--:--"`, `UNKNOWN_SPEAKER = "Unknown"` | search.py:21-22, 100-121 [VERIFIED] |
| `cli._command_error`, `_print_output`, `_UsageError`/`_ArgumentParser` | One-line errors with exit 1; redacted stdout | cli.py:71-131 [VERIFIED] |
| `mnv.review.check_collection` pattern | `if collection is not None and collection not in config.collections: raise ReviewError(f"unknown collection {collection}")` | review.py:74-77 [VERIFIED] |

**Installation:** none. The proposal says "No new runtime dependency" (openspec/changes/add-collections-and-hybrid-search/proposal.md, Impact).

## Package Legitimacy Audit

No external package is installed or added in this phase. The gate was not run because there is nothing to check.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| (none) | — | — | — | — | — | — |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
mnv find "<query>" [opts]
        │
        ▼
argparse (cli.py) ── bad --limit/--type/--from/--to/blank query/--store+--collection ──► usage error, exit 2
        │
        ▼
resolve stores ──► --store DIR → [(basename(DIR), DIR)]
        │          --collection N... → check configured → [(N, index_dir/N)]
        │          neither → every configured collection (sorted) → [(N, index_dir/N)]
        │          missing store / no collections / unknown name ──► one error line, exit 1
        ▼
split --type: built (utterance, window, segment, meeting) vs not built (decision, commitment, quote)
        │                                         └──► one stderr line per unbuilt type (exit 0)
        ▼  (only when a built type remains)
for each store (guarded read-only connection):
   format check (store_info.format_version == "2")
   open_store_embedder → embed_query  ──(openai model mismatch)──► one error line, exit 1, no provider call
   candidates = items of built types JOIN meetings
                WHERE date filter AND (include_dups OR duplicate_of IS NULL)       [SQL]
                then speaker filter (fold().lower())                                [Python]
   BM25 list  = SQL BM25 over candidates, score > 0, sort (-score, id), top 50
   vector list = dot(embedding, q) over candidates, sort (-score, id), top 50
   fuse (RRF k=60) → hits (fused, vector score, keyword flag, display fields)
        │
        ▼
merge all stores: sort (-fused, collection, id) → first N → print tab-separated lines
                                                        (control chars stripped, secrets redacted)

mnv show <meeting_id> [--store DIR | --collection N] [--index-dir D]
   resolve stores (same rules) → first store whose meetings has the id
   → print title/date line, then utterances ORDER BY position:
     "<position> <hh:mm:ss|--:--:--> <speaker|Unknown>: <text>"
   not found anywhere ──► one error line, exit 1
```

### Recommended Project Structure
```
src/mnv/
├── find.py        # NEW: store resolution, BM25 SQL, candidates, fuse(), find(), show_meeting()
├── cli.py         # MODIFIED: find/show subparsers, _parse_find_limit, _parse_date, _run_find, _run_show
├── semantic.py    # UNCHANGED (do not add window to _PROJECTIONS)
tests/
├── test_find.py          # NEW: fusion unit test, BM25 unit tests, SEM-002/003/004 via main()
├── test_cli_find.py      # NEW: SEM-004 and STO-002 through main(): usage errors, multi-collection, filters, duplicates, openai
├── test_cli_show.py      # NEW: SEM-005
├── test_cli_semantic.py  # MODIFIED: add the "No windows" test
└── test_config_docs.py   # MODIFIED: expected rows for this milestone's keys
README.md                 # MODIFIED: table rows under ## Configuration
```
A separate `keyword.py` for BM25 is fine too (CONTEXT discretion). One module keeps the plan smaller.

### Store schema (format 2) and how each item type stores its fields
[VERIFIED: src/mnv/store.py:93-156, verbatim excerpt]
```sql
CREATE TABLE meetings (
    meeting_id VARCHAR PRIMARY KEY,
    title VARCHAR NOT NULL,
    date VARCHAR,
    participants VARCHAR[] NOT NULL,
    duration_seconds BIGINT,
    summary VARCHAR NOT NULL,
    ...
    duplicate_of VARCHAR,
    embedding FLOAT[{dimension}] NOT NULL
);
CREATE TABLE segments (
    segment_id VARCHAR PRIMARY KEY,
    meeting_id VARCHAR NOT NULL,
    position INTEGER NOT NULL,
    start_seconds BIGINT,
    last_start_seconds BIGINT,
    speakers VARCHAR[] NOT NULL,
    ...
    text VARCHAR NOT NULL,
    embedding FLOAT[{dimension}] NOT NULL
);
CREATE TABLE windows (
    window_id VARCHAR PRIMARY KEY,
    meeting_id VARCHAR NOT NULL,
    ...
    start_seconds BIGINT,
    speakers VARCHAR[] NOT NULL,
    header VARCHAR NOT NULL,
    text VARCHAR NOT NULL,
    embedding FLOAT[{dimension}] NOT NULL
);
CREATE TABLE utterances (
    utterance_id VARCHAR PRIMARY KEY,
    meeting_id VARCHAR NOT NULL,
    ...
    position INTEGER NOT NULL,
    speaker VARCHAR,
    start_seconds BIGINT,
    ...
    text VARCHAR NOT NULL,
    embedding FLOAT[{dimension}] NOT NULL
);
CREATE TABLE terms (
    item_type VARCHAR NOT NULL,
    item_id VARCHAR NOT NULL,
    term VARCHAR NOT NULL,
    tf INTEGER NOT NULL
);
CREATE TABLE term_docs (
    item_type VARCHAR NOT NULL,
    item_id VARCHAR NOT NULL,
    meeting_id VARCHAR NOT NULL,
    length INTEGER NOT NULL
);
```
(`...` marks columns this phase does not read.)

| Item type | Speaker field | Time field | Date and title | Display text | Keyword text (`terms`) |
|---|---|---|---|---|---|
| utterance | `utterances.speaker` (nullable) | `utterances.start_seconds` (nullable) | via `meetings` | `text` | `text` |
| window | `windows.speakers` (list; NULL items allowed) | `windows.start_seconds` (first utterance) | via `meetings` | `text` (never `header`) | `header + "\n" + text` |
| segment | `segments.speakers` (list) | `segments.start_seconds` (nullable; NULL for a segment that owns no utterance) | via `meetings` | `text` | `text` |
| meeting | `meetings.participants` (list) | none stored | `meetings.title`, `meetings.date` (nullable) | `summary` | `title + "\n" + summary` |

Keyword texts: [VERIFIED: src/mnv/layers.py:294-299, quoted `("window", item.window_id, f"{item.header}\n{item.text}")`, `("segment", item.segment_id, item.text)`, `("meeting", meeting_id, f"{title}\n{summary}")`]. `term_docs` has one row per item, including items with length 0 (tests/test_terms.py:110-150). The per-type document lengths of SEM-002 are this table; no separate statistics table exists. N and avgdl are computed per query with `count(*)` and `avg(length)`.

Meeting date: the reader's date wins; otherwise the meeting id prefix `YYYY-MM-DD`; otherwise NULL [VERIFIED: src/mnv/layers.py:180-185, quoted `transcript.date.isoformat() if transcript.date is not None else _meeting_date(meeting_id)`].

### Pattern 1: Leave SEM-001 code alone
**What:** `rank_vector` iterates `_PROJECTIONS` and includes every entry when `layer == "all"` (semantic.py:117-118 `for name, sql in _PROJECTIONS.items(): if layer in ("all", name):`). `mnv eval` (eval.py:67-71), the MCP `semantic_search` (mcp_search.py:28) and `mnv semantic` share it.
**Rule:** `find.py` defines its own per-type projections, including `window`. SEM-001 work is the "No windows" test only.

### Pattern 2: Store resolution
- `--store DIR`: a single store; its collection label is the folder base name (D-12). Use `Path(DIR).resolve().name`, so that `--store .` gives a real name; `Path(".").name` is `""`. [ASSUMED: resolve() choice]
- `--collection NAME` (repeatable, deduplicated, sorted): every name must be in `config.collections`; otherwise one error line (`unknown collection NAME`, exit 1). The check runs before any path is built. Path: `index_dir / NAME / STORE_FILE`.
- Neither: every configured collection, sorted. No collections configured → one error line with a hint, for example `no collections configured; run mnv build or pass --store DIR`.
- `--index-dir` default `None` → `config.index_dir` (D-17; `INDEX_DIR_DEFAULT = "index"`, config.py:38).
- Missing `layers.duckdb` for a chosen store → one error line, exit 1, with a hint (`run mnv build` for a collection; `run mnv ingest or mnv build` for `--store`).
- Format check: read `store_info.format_version`. If it is not `"2"`, give one error line telling the user to rebuild. This mirrors `check_store_identity` (store.py:199-203). Without the check, an old store fails with a raw DuckDB catalog error about `terms`. This check is not named in SEM-004 or CONTEXT, so it is optional (Assumption A13).
- Resolve every store and every embedder **before printing anything**. Then an openai mismatch in the second store still gives exit 1 with empty stdout.

### Pattern 3: Fusion and the hit record
```python
# Source: recommendation built from SEM-003 text; names are proposals [ASSUMED]
RRF_K = 60
LIST_SIZE = 50

def fuse(*ranked: list[str]) -> dict[str, float]:
    """score = sum of 1 / (RRF_K + rank) over the lists, rank from 1; absent adds nothing."""
    scores: dict[str, float] = {}
    for ids in ranked:
        for rank, item_id in enumerate(ids, 1):
            scores[item_id] = scores.get(item_id, 0.0) + 1 / (RRF_K + rank)
    return scores
```
- Each list is sorted by `(-score, item_id)` and cut to 50 **after** filtering (D-02, D-06).
- The BM25 list holds only items with score > 0; IDF `ln(1 + (N - df + 0.5)/(df + 0.5))` is always > 0, so score > 0 means at least one query term matched.
- D-04: keep the vector score of **every** candidate in a map, so a hit that entered only through BM25 still carries its vector score. Set `keyword_matched = bm25_score > 0` over all candidates, not only the top 50.
- Hit fields (proposal): `collection, item_type, item_id, fused, vector_score, keyword_matched, meeting_id, title, date, start_seconds, speakers, text`.
- Merge across stores: `sorted(hits, key=lambda h: (-h.fused, h.collection, h.item_id))[:limit]`. [ASSUMED: a plain sort of D-04's order; not probed across two real stores]

### Pattern 4: argparse for `find` and `show`
```python
# Source: recommendation following cli.py patterns [ASSUMED names]
FIND_TYPES = ("utterance", "window", "segment", "meeting", "decision", "commitment", "quote")
find_parser = subparsers.add_parser("find", help="hybrid keyword and meaning search")
find_parser.add_argument("query")
where = find_parser.add_mutually_exclusive_group()
where.add_argument("--store", type=Path, metavar="DIR")
where.add_argument("--collection", action="append", metavar="NAME")
find_parser.add_argument("--index-dir", type=Path, metavar="DIR")
find_parser.add_argument("--type", action="append", choices=FIND_TYPES, dest="types")  # default None!
find_parser.add_argument("--speaker", metavar="NAME")
find_parser.add_argument("--from", dest="date_from", type=_parse_date, metavar="DATE")
find_parser.add_argument("--to", dest="date_to", type=_parse_date, metavar="DATE")
find_parser.add_argument("--limit", type=_parse_find_limit, default=10, metavar="N")
find_parser.add_argument("--include-duplicates", action="store_true")
# after parse: if not args.query.strip(): find_parser.error("query must not be blank")
#              types = list(dict.fromkeys(args.types or ["window"]))
show_parser = subparsers.add_parser("show", help="print a meeting with utterance positions")
show_parser.add_argument("meeting_id")
where = show_parser.add_mutually_exclusive_group()
where.add_argument("--store", type=Path, metavar="DIR")
where.add_argument("--collection", metavar="NAME")
show_parser.add_argument("--index-dir", type=Path, metavar="DIR")
```
- `--from` is a Python keyword, so `dest="date_from"` is required.
- `_parse_limit` is capped at `MAX_K = 20` (api.py:21, imported into cli.py:31), so `find` needs a 1–50 parser. Reuse `_LIMIT_RE` (`[0-9]{1,9}`, cli.py:54) and turn the current function into a small factory, or add `_parse_find_limit`.
- `_parse_date`: `re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw)` then `date.fromisoformat(raw)`; any failure raises `argparse.ArgumentTypeError`. Return the ISO string. Python 3.11+ `fromisoformat` also accepts forms such as `20261110` [VERIFIED: probe printed `fromiso 2026-11-10` for `date.fromisoformat("20261110")`], so the regex is needed. This follows `_meeting_date` (layers.py:127-134). [VERIFIED: layers.py:127-134]
- Dispatch: add `find` and `show` to `_dispatch`. Raise `StoreError`/`ConfigError` (already caught in `main`, cli.py:248-252) or add a new error class to that tuple.

### Pattern 5: Filters before ranking
- SQL: `JOIN meetings m USING (meeting_id)` and `WHERE (? OR m.duplicate_of IS NULL) AND (?::VARCHAR IS NULL OR m.date >= ?::VARCHAR) AND (?::VARCHAR IS NULL OR m.date <= ?::VARCHAR)` (the same predicate as in the BM25 Code Example). A NULL `m.date` fails both comparisons, so undated meetings drop out exactly when a date filter is given (D-06, D-15). ISO strings compare correctly as text. [VERIFIED: scratch probe — `status --from 2026-11-10` and `--to 2026-11-10` results below] The duplicate predicate was probed on a small in-memory table with rows `('a', ..., NULL)`, `('b', ..., 'a')`, `('c', NULL, NULL)`: bound `False` gave `[('a',), ('c',)]` and bound `True` gave `[('a',), ('b',), ('c',)]`. [VERIFIED: scratch probe]
- Speaker (D-14): `key = fold(name).lower()`; keep the item when any of its speakers matches `fold(s).lower() == key`. Use `speaker` for an utterance, `speakers` for a window or segment, and `participants` for a meeting. NULL speakers never match. The probe confirmed `fold("ЙОСИП").lower() == fold("йосип").lower()` and `fold("Renée").lower() == fold("renee").lower()` are both `True` [VERIFIED: scratch probe]; the end-to-end `--speaker` path was not run [ASSUMED]. Do this in Python, then run the BM25 top-50 cut. Do **not** add `LIMIT 50` to the SQL when a speaker filter is set; the simplest rule is to never put a LIMIT in the SQL.
- Note: D-14 says `fold` lower-cases, but the code keeps case (terms.py:14 "Case is left to `tokenize`"). `.lower()` is required. [VERIFIED: terms.py:13-17]

### Pattern 6: Output lines
- `find` (SEM-004): `collection, type, id, f"{fused:.4f}", title, date, time, speakers, text[:200]`, tab-separated like `mnv semantic`. Pass each field through the same `field()` cleanup as `_run_semantic` (cli.py:448-449: `strip_control_chars(value).replace("\u2028", " ").replace("\u2029", " ")`). Move that helper to module level and reuse it in find and show.
- Text is `windows.text`, never `header` (LAY-005 "The header is stored, not returned").
- Use `text[:200]`, not `make_snippet`. `make_snippet` shortens to `SNIPPET_CHARS = 160` at a word boundary with `...` (search.py:17, 114-116), so it does not fit "first 200 characters".
- Time: `format_time(start_seconds)` gives `hh:mm:ss`, or `--:--:--` when the time is NULL.
- Speakers: `", ".join(display_speaker(s) for s in speakers)`; a missing speaker shows as `Unknown`.
- `show` (SEM-005): utterance lines are exactly `f"{position} {format_time(start)} {display_speaker(speaker)}: {text}"` (spaces, per the spec). They come after a title-and-date line.

### Pattern 7: README rows and the docs test (CFG-001, D-10)
Loader defaults [VERIFIED: src/mnv/config.py:38, 41, 44-45, 288-304, 308-318]:
- `INDEX_DIR_DEFAULT = "index"`
- `RULE_CONDITIONS = ("source", "folder", "name", "participants", "keywords")`
- `RULE_ACTIONS = ("collection", "exclude", "hold")`
- `CLASSIFY_THRESHOLD_DEFAULT = 0.8`
- `class RoutingConfig: rules: tuple[RoutingRule, ...] = ()`
- `class DuplicateSettings: threshold: float = 0.5 / review_threshold: float = 0.3 / source_priority: tuple[str, ...] = ()`
- `Config.collections: dict[str, CollectionConfig] = field(default_factory=dict)`; `CollectionConfig.description: str | None = None`

The test parses every `|` row in the `## Configuration` section as `path | scope | provider | default`. Scope `—` means the literal path (test_config_docs.py:56-71). Recommended rows (wording is the planner's choice; the values come from the loader):

| Key | Roles | Provider | Default or presence |
|---|---|---|---|
| `index_dir` | — | Any | `index` |
| `collections` | — | Any | No collections |
| `collections.<name>.description` | — | Any | Optional |
| `routing.rules` | — | Any | No rules |
| `routing.classify_threshold` | — | Any | `0.8` |
| `duplicates.threshold` | — | Any | `0.5` |
| `duplicates.review_threshold` | — | Any | `0.3` |
| `duplicates.source_priority` | — | Any | `[]` |

Extend `expected` in the test with values read from `INDEX_DIR_DEFAULT`, `CLASSIFY_THRESHOLD_DEFAULT`, `DuplicateSettings()` and `RoutingConfig()`, not literals. Whether each rule condition or action gets its own row (`routing.rules[].folder`, ...) is a planner choice [ASSUMED]. If such rows are added, build their expected keys from `RULE_CONDITIONS` and `RULE_ACTIONS`. The `## Collections and routing` section (and `tests/test_readme_collections.py`) is a different section and must not change.

### Anti-Patterns to Avoid
- **Adding `window` to `semantic._PROJECTIONS`:** this breaks SEM-001 "No windows", `test_all_layers_share_tie_order_and_limit`, `mnv eval` thresholds and MCP parity.
- **`LIMIT 50` inside the BM25 SQL while filtering speakers in Python:** the cut would run before the filter and break D-06.
- **`action="append"` with `default=["window"]`:** argparse appends to the default list, so `--type meeting` would become `["window", "meeting"]`.
- **Loading the embedder before the store checks:** a missing store must say "run mnv build/ingest", not fail on a model.
- **Printing results of store 1, then failing on store 2:** collect everything, then print.
- **Using `MNV_EMBEDDER` or the configured embedder for the query:** always the store's (D-03); `open_store_embedder` already does this.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Query tokenization and folding | New regex or `casefold` pipeline | `mnv.terms.keyword_tokens` | Must match the index exactly (D-01); apostrophes split (`п'ятницю` → `п`, `ятницю`), `Й` folds to `и` |
| Store embedder choice and openai check | New check of `store_info` | `mnv.semantic.open_store_embedder(conn, role=config.models["embed"])` | Already raises `store uses openai:m1:D, but selected openai:m2` before any provider object exists |
| Time and speaker display | New formatting | `format_time`, `display_speaker` | ING-002 display rules (`--:--:--`, `Unknown`) |
| Control characters and secret redaction | New sanitizer | `strip_control_chars` + U+2028/2029 replacement + `_print_output(secrets, ...)` | Terminal-escape injection from transcript text; secrets never echoed |
| Full-text search | DuckDB `fts` extension | SQL over `terms`/`term_docs` | The extension needs a download and fails offline and on locked connections (design.md D6) |
| Date parsing | `fromisoformat` alone | regex + `fromisoformat` | 3.11+ accepts non-dashed forms |

**Key insight:** Every primitive exists. The new code is orchestration: resolving stores, filtering, two ranked lists, fusion and printing. Keep it in one module so the plan stays small and reviewable.

## Common Pitfalls

### Pitfall 1: DuckDB refuses mixed connection configurations on one file
**What goes wrong:** `ConnectionException: Can't open a connection to same database file with a different configuration than existing connections`.
**Why:** DuckDB keeps one instance per path per process. `open_store_reader(guarded=True)` sets `enable_external_access=false` and `lock_configuration=true`; a plain `duckdb.connect(path, read_only=True)` does not. [VERIFIED: scratch probe printed `CONFLICT: ConnectionException Connection Error: Can't open a connection to same database file with a different configuration than existing connections`]
**How to avoid:** In tests, read or modify stores only inside `with duckdb.connect(...)` / `closing(...)`, and close them before calling `main(["find", ...])`. The phase 39 tests already document this (test_build.py docstring: "Stores are read only inside `closing(...)` and closed before the next `main` call").
**Warning signs:** a find test passes alone but fails after a fixture that peeks at the store.

### Pitfall 2: RRF ties at 4 decimals
**What goes wrong:** the SEM-003 example scores `1/61 + 1/63 ≈ 0.032266` and `2/62 ≈ 0.032258`. Both print as `0.0323`.
**How to avoid:** Unit-test `fuse()` directly: compare with `pytest.approx(1/61 + 1/63)` and `pytest.approx(2/62)`, and assert the first ranks higher. Do not check this on printed output.

### Pitfall 3: Vector-only items pass a keyword-free query
**What goes wrong:** With the hash embedder every candidate has a vector score, so the vector list always holds up to 50 items. A filter test that only checks "the expected item is first" proves nothing about exclusion.
**How to avoid:** Filter tests must assert on **every** printed line (every date ≥ from, every collection = finance, no duplicate id) and include a positive control (without the filter, the excluded item does appear).

### Pitfall 4: Undated meetings
**What goes wrong:** `tests/fixtures/ukrainian-meeting.txt` has a title header (`# Планування спринту`) and no date. Its stored `date` is NULL [VERIFIED: probe `('ukrainian-meeting', 'Планування спринту', None, None)`]. A naive Python `date >= from` raises `TypeError` on `None`.
**How to avoid:** Filter in SQL (NULL drops out) or check for `None` explicitly. For display, choose a fixed text for a NULL date. The window header already uses `no date` (windows.py:272-274 `f"{title} | {date or 'no date'} | ..."`), and `review.py:52` uses `row["date"] or "no date"`.

### Pitfall 5: Empty or token-free queries
**What goes wrong:** `"..."` gives no keyword tokens; `unnest([])` gives no BM25 rows.
**How to avoid:** That is correct: the BM25 list is empty and the vector list alone ranks. A blank (whitespace-only) query must be a usage error, like `mnv semantic` (cli.py:217-218).

### Pitfall 6: Old-format or broken stores
**What goes wrong:** A format-1 store has no `terms` table; DuckDB raises a catalog error. It is caught (`duckdb.Error` is in cli.py:250), but the message is a raw one.
**How to avoid:** Check `format_version` first and raise `StoreError` with a rebuild hint.

### Pitfall 7: openai stores need the role
**What goes wrong:** `open_store_embedder` must get `role=config.models["embed"]`. Without it, `openai_store_dimension` raises `store requires an openai embed role` (store.py:52-53).
**How to avoid:** Pass `role=config.models["embed"]` as `_run_semantic` does (cli.py:446).
**Scope note:** the query path does **not** compare stored `query_prefix`/`document_prefix` with the configured ones. `load_openai_store_embedder` checks only the model and the dimension (store.py:50-70; semantic.py:62-79), and `OpenAIEmbedder` uses the **configured** `query_prefix` (openai_embeddings.py:17, 39-40). STO-002's text says a query on an openai store "SHALL refuse when the configured `embed` role's model or prefixes differ". Phase 40's acceptance covers only the model scenario. See Open Question 1.

### Pitfall 8: Mutually exclusive group plus usage-error redaction
`main` catches `_UsageError` and re-raises through `argparse.ArgumentParser.error(exc.parser, message)` (cli.py:230-238). Subparsers created by `subparsers.add_parser` inherit `_ArgumentParser`, so mutually exclusive groups on the find/show subparsers go through this path and exit 2 with `usage: mnv find` on stderr. Test with `pytest.raises(SystemExit)` and `code == 2`, like `test_invalid_arguments_before_store`.

## Code Examples

### BM25 across chosen types with per-type statistics and filters (ran this session on a guarded connection)
```sql
-- Source: scratch probe run against a hash store of data/ + ukrainian-meeting.txt (DuckDB 2.0.1)
-- Parameters in order: terms, types, include_duplicates, from, from, to, to, types, types, K1, K1, B, B
WITH q(term) AS (SELECT DISTINCT unnest(?::VARCHAR[])),
allowed AS (
  SELECT d.item_type, d.item_id, d.length FROM term_docs d JOIN meetings m USING (meeting_id)
  WHERE list_contains(?::VARCHAR[], d.item_type)
    AND (? OR m.duplicate_of IS NULL)
    AND (?::VARCHAR IS NULL OR m.date >= ?::VARCHAR)
    AND (?::VARCHAR IS NULL OR m.date <= ?::VARCHAR)
),
stats AS (SELECT item_type, count(*) AS n, avg(length) AS avgdl FROM term_docs
          WHERE list_contains(?::VARCHAR[], item_type) GROUP BY item_type),
df AS (SELECT t.item_type, t.term, count(*) AS df FROM terms t JOIN q USING (term)
       WHERE list_contains(?::VARCHAR[], t.item_type) GROUP BY t.item_type, t.term)
SELECT a.item_type, a.item_id,
  sum(ln(1 + (s.n - df.df + 0.5) / (df.df + 0.5)) * t.tf * (? + 1)
      / (t.tf + ? * (1 - ? + ? * a.length / s.avgdl))) AS score
FROM allowed a
JOIN terms t ON t.item_type = a.item_type AND t.item_id = a.item_id
JOIN df ON df.item_type = t.item_type AND df.term = t.term
JOIN stats s ON s.item_type = a.item_type
GROUP BY a.item_type, a.item_id
ORDER BY score DESC, a.item_id
```
- N, avgdl and df are per type over the **whole store** (unfiltered); filters only limit which items get a score. See Assumption A1.
- The formula matches `mnv.search.search` (search.py:72, 76): `idf = math.log(1 + (n - df + 0.5) / (df + 0.5))` and `idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))`. [VERIFIED: search.py:57-83]
- If the planner adds the speaker filter in Python, it runs on these rows before the top-50 cut. Named parameters (`$terms`, `$types`) would make the long parameter list less fragile; DuckDB's Python API accepts a dict for `$name` parameters [VERIFIED: probe `SELECT $x + 1` with `{"x": 1}` returned `[(2,)]`].
- The probe also confirmed that `SELECT current_setting('enable_external_access')` returns `False` on this connection.

Probe results (hash embedder, windows, RRF k=60, top 50 each): [VERIFIED: scratch probe output]
```
п'ятницю → ukrainian-meeting#w0001 0.0323 (keyword) first
РЕЛІЗ    → ukrainian-meeting#w0001 0.0328 (keyword) first
йосип    → ukrainian-meeting#w0002 0.0328, ukrainian-meeting#w0001 0.0323 (both keyword)
status --from 2026-11-10 → 2026-11-17-incident-retro#w0001, 2026-11-10-product-review#w0001 (only)
status --to 2026-11-10   → 2026-11-03-weekly-sync#w0001, 2026-11-10-product-review#w0001 (only)
```
The release phrase `перенесли реліз на п'ятницю` is in `ukrainian-meeting#w0001` (tests/test_terms.py:73-87, 179).

### Vector candidates for find (own projections; not `_PROJECTIONS`)
```python
# Source: recommendation [ASSUMED names]; columns VERIFIED against store.py:93-144
_FIND_PROJECTIONS = {
    "utterance": "SELECT 'utterance', u.utterance_id, u.meeting_id, u.start_seconds, [u.speaker], "
                 "u.text, u.embedding FROM utterances u",
    "window": "SELECT 'window', w.window_id, w.meeting_id, w.start_seconds, w.speakers, w.text, "
              "w.embedding FROM windows w",
    "segment": "SELECT 'segment', s.segment_id, s.meeting_id, s.start_seconds, s.speakers, "
               "s.text, s.embedding FROM segments s",
    "meeting": "SELECT 'meeting', m.meeting_id, m.meeting_id, NULL, m.participants, m.summary, "
               "m.embedding FROM meetings m",
}
# Each is joined to meetings (title, date, duplicate_of) with the same WHERE as the BM25 query.
# score = float(np.dot(embedding, query_vector)), as rank_vector does (semantic.py:121).
```
`[u.speaker]` builds a one-item list in DuckDB, so a NULL speaker becomes `[NULL]` [VERIFIED: probe `SELECT [CAST(NULL AS VARCHAR)]` returned `[None]`]; `display_speaker` turns that into `Unknown`. Compare `rank_vector`'s note (semantic.py:25): "Speaker labels are built in Python: a SQL list join would drop NULL speakers".

### `mnv show`
```python
# Source: recommendation [ASSUMED names]; columns VERIFIED against store.py:93-144
meeting = conn.execute(
    "SELECT title, date FROM meetings WHERE meeting_id = ?", [meeting_id]
).fetchone()
rows = conn.execute(
    "SELECT position, start_seconds, speaker, text FROM utterances "
    "WHERE meeting_id = ? ORDER BY position", [meeting_id]
).fetchall()
lines = [f"{p} {format_time(s)} {display_speaker(sp)}: {field(t)}" for p, s, sp, t in rows]
```
- `position` is "the 1-based position among kept utterances" (layers spec LAY-001) and is what EVAL-003 gold files cite. Ordering by `position` prints 1..n in order. Ordering by time would not guarantee that for untimed transcripts.
- No embedder is opened. Use `open_store_reader(..., guarded=True)`.
- `2026-11-10-product-review` has 9 utterances (store spec STO-001 "One transcript is ingested": "1 meeting with id `2026-11-10-product-review` and 9 utterances").

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `mnv search` over `index/index.json` (BM25 over chunks, JSON file) | `mnv find` over per-collection DuckDB stores (BM25 on `terms` + vectors, RRF) | This milestone | `mnv search` and `mnv index` stay; nothing in this phase removes them |
| `--layer all` included LAY-002 items | `all` = utterance, segment and meeting; windows only via `find` | SEM-001 modified (this change) | Test only |

**Deprecated/outdated:** DuckDB `fts` extension for this project. Its `install_mode` is `REPOSITORY`, so it needs a download (design.md D6).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | BM25 N, avgdl and df come from the whole store per type; filters only restrict which items are scored and ranked | Code Examples (BM25) | Low: scores shift slightly under filters; no scenario depends on it |
| A2 | Find result fields are tab-separated, like `mnv semantic` | Pattern 6 | Low: tests parse by the chosen separator |
| A3 | A NULL date prints as `no date` (matches the window header and `mnv review`) | Pattern 6, Pitfall 4 | Low |
| A4 | A `meeting` hit in `find` shows time `--:--:--` (the meetings table has no start column; SEM-004 says `--:--:--` when unknown). `mnv semantic` keeps `00:00:00` (SEM-001) | Pattern 6 | Low to medium: a verifier might expect `00:00:00` by analogy with SEM-001 |
| A5 | A blank `find` query is a usage error (exit 2), like `semantic` | Pattern 4 | Low |
| A6 | Unbuilt-type line wording, for example `mnv: no items of type decision in this store` on stderr; one line per type, not per store (D-16) | Pattern 4 / D-16 | Low |
| A7 | No README rows for each rule condition or action; `routing.rules` = "No rules" only | Pattern 7 | Low: the test and README change together |
| A8 | `--store DIR` label = `Path(DIR).resolve().name` | Pattern 2 | Low |
| A9 | When only unbuilt types are requested, stores are still resolved (a missing store is still an error), but no embedder is loaded and no ranking runs | Pattern 4 | Low |
| A10 | `--collection NAME` must be a configured collection (unknown → one error line, exit 1), even if a folder with that name exists | Pattern 2 | Low |
| A11 | The `show` header is one line holding title and date (for example `<title>\t<date or no date>`); the SEM-005 test counts the utterance lines after it | Code Examples (show) | Low |
| A12 | (Resolved) DuckDB Python accepts a dict for `$name` parameters: probe `SELECT $x + 1` with `{"x": 1}` returned `2` | Code Examples | None |
| A13 | A `format_version` check with a rebuild hint before querying. Not required by SEM-004 or CONTEXT; optional hardening | Pattern 2 | Low: without it, an old store gives a raw DuckDB error line (still exit 1) |
| A14 | Cross-store merge is a plain sort by (-fused, collection, id); not probed on two real stores | Pattern 3 | Low |

## Open Questions (RESOLVED)

1. **Prefix check on openai queries (STO-002 text vs. current code).** — RESOLVED: out of scope for phase 40; deferred to a new ticket.
   - What we know: STO-002 says a query on an openai store "SHALL refuse when the configured `embed` role's model or prefixes differ from the store's". The query path checks only model and dimension (store.py:50-70), and `OpenAIEmbedder` uses the configured `query_prefix`.
   - What's unclear: whether phase 40 owns the prefix part. The ticket acceptance names only the model scenario, and 38-CONTEXT gives phase 40 only the "Query on an openai store" scenario.
   - Recommendation: keep phase 40 to the model scenario (AGENTS.md "Do only what the ticket asks"). Record the prefix gap as a new ticket. Do not change `load_openai_store_embedder`, because `mnv semantic`, `mnv eval` and MCP share it.
   - Resolution: ticket 100's acceptance asks only for the model-mismatch case: SEM-004 and the STO-002 scenario "Query on an openai store", a query on an openai store whose configured `embed` model differs. AGENTS.md says "Do only what the ticket asks. Put extra ideas in a new ticket." The plans follow this. 40-04 Task 3 tests only the model case (`test_openai_model_mismatch`) and changes neither `src/mnv/semantic.py` nor `src/mnv/store.py`. The 40-04 summary records the prefix check as a new ticket.
2. **Embedder reuse across several stores.** — RESOLVED: one embedder per store; phase 40 needs no cache. Each store calls `open_store_embedder`. For openai that costs one "dimension probe" request per store; for model2vec it loads the model once per store. This is correct, just slower. Recommendation: per store is enough for this phase. An optional cache keyed by the store's `embedder` name is the planner's choice; it must keep the per-store model check.
   - Resolution: D-03 says each store embeds the query with its own embedder. The plans follow this. In 40-01, `find` opens `open_store_embedder(conn, role=role)` once for each `StoreRef`, so the per-store model check runs for every store. No plan adds a cache.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | install/test | ✓ | 0.13.8 | — |
| Python | runtime | ✓ | 3.12.16 locally; CI `python-version: "3.11"` | — |
| duckdb (Python) | store reads | ✓ | 2.0.1 | — |
| numpy | dot products | ✓ | 2.5.5 | — |
| Network / model weights | none | not needed | — | `hash` embedder in all tests |

No missing dependencies. Baseline: `uv run pytest` → `2005 passed, 5 deselected in 146.24s` on this lane before any phase 40 change. [VERIFIED: local run]

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest ≥ 8 (`[tool.pytest.ini_options] testpaths = ["tests"]`, `addopts = "-m 'not model'"`) |
| Config file | `pyproject.toml` |
| Quick run command | `uv run pytest tests/test_find.py tests/test_cli_find.py tests/test_cli_show.py tests/test_cli_semantic.py tests/test_config_docs.py -q` |
| Full suite command | `uv run pytest && uv run ruff check .` |

### Fixtures to reuse
- Sample store: `conftest.retrieval_store` (`ingest(data, tmp_path / "index", "hash")`), or the `store` fixture in `tests/test_cli_semantic.py` (`main(["ingest", str(DATA), "--embedder", "hash"])` in a `chdir`'d tmp dir → `tmp_path / "index"`).
- Ukrainian store: `store.ingest(UKRAINIAN_MEETING, store_dir, "hash")` as in `tests/test_terms.py:57-62`.
- Date-filter store: a tmp folder with copies of `data/*` plus `tests/fixtures/ukrainian-meeting.txt` (undated) → `store.ingest(folder, dir, "hash")`. The probe confirmed that this gives three dated meetings and one undated meeting.
- Two collections: `_meetings(tmp_path, monkeypatch)` + `_sync_and_build(capsys)` from `tests/test_build.py:50-75` (collections `eng`, `finance`; the finance file mentions "budget"). Copy the helpers or move them to a shared helper; do not import across test modules unless that is already done.
- Linked duplicates: `_project(tmp_path, monkeypatch)` + `_exact_copies(tmp_path)` + `_sync_and_build(capsys)` from `tests/test_duplicates.py:94-111, 326-329`. Look up the ids with `_meeting_id(tmp_path, "recorder")` / `"notes"` and `_links(tmp_path, "eng")`. Query a synthetic token such as `t1w5`, which both copies contain.
- openai model mismatch: copy the `model` case of `test_remote_semantic_uses_stored_identity_and_query_prefix` (tests/test_cli_semantic.py:137-221). Ingest with a fake transport (4 responses), change `remote:small` → `remote:large` in the config, run `find "x" --store index`, then assert one error line that contains both `openai:remote:small:3` and `openai:remote:large`, exit 1, and `fake.requests[4:] == []`.
- Offline proof: the `offline_network` fixture (conftest.py:35-52) blocks sockets. The locked-connection check is `tests/test_terms.py:153-191` (`duckdb_functions()` extension names ⊆ statically linked; `"fts" not in providers`).

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SEM-001 | Result lines (rank, layer, id, 3-dec score, time, label, 160 chars) | integration | `uv run pytest tests/test_cli_semantic.py::test_result_fields -q` | ✅ |
| SEM-001 | Batch job line → `2026-11-17-incident-retro#u0002` | integration | `uv run pytest tests/test_cli_semantic.py::test_batch_job_console -q` | ✅ |
| SEM-001 | `status page --layer meeting` → 3 meetings, incident retro first | integration | `uv run pytest tests/test_cli_semantic.py::test_meeting_sample_in_custom_store -q` | ✅ |
| SEM-001 | Store's embedder used regardless of `MNV_EMBEDDER` | integration | `uv run pytest tests/test_cli_semantic.py::test_stored_hash_overrides_environment -q` | ✅ |
| SEM-001 | No store → one line naming `mnv ingest`, exit 1 | integration | `uv run pytest tests/test_cli_semantic.py::test_missing_store -q` | ✅ |
| SEM-001 | Bad `--limit 0/21/abc`, `--layer words`, blank query → usage error | integration | `uv run pytest tests/test_cli_semantic.py::test_invalid_arguments_before_store -q` | ✅ |
| SEM-001 | No windows on a format-2 store (`semantic "status"`, all layers, limit 20: no `window` layer, no `#w` id) | integration | `uv run pytest tests/test_cli_semantic.py -k no_windows -q` | ❌ new |
| SEM-002 | `find "п'ятницю"` / `find "РЕЛІЗ"` → release window first | integration | `uv run pytest tests/test_find.py -k cyrillic -q` | ❌ new |
| SEM-002 | `find "йосип"` returns a window containing `Йосип` | integration | `uv run pytest tests/test_find.py -k accent -q` | ❌ new |
| SEM-002 | Keyword search succeeds read-only, external access off, no extension loaded (under `offline_network`) | integration | `uv run pytest tests/test_find.py -k offline -q` | ❌ new |
| SEM-002 | BM25 numbers equal the `mnv.search` formula on a tiny hand-made store (compare with `pytest.approx`: `mnv.search` sums with `math.fsum`, SQL `sum` may differ in the last bits) | unit | `uv run pytest tests/test_find.py -k bm25 -q` | ❌ new |
| SEM-003 | 1st BM25 + 3rd vector = `1/61+1/63`; 2nd+2nd = `2/62`; first ranks higher | unit | `uv run pytest tests/test_find.py -k fusion -q` | ❌ new |
| SEM-003 | Merge order: fused desc, collection, id; hit keeps vector score and keyword flag | unit | `uv run pytest tests/test_find.py -k merge -q` | ❌ new |
| SEM-004 | Result line fields (collection, type, id, 4-dec score, title, date, time or `--:--:--`, speakers, first 200 chars, no header) | integration | `uv run pytest tests/test_cli_find.py -k result_lines -q` | ❌ new |
| SEM-004 | `--collection finance` → every result's collection is `finance` (positive control without it) | integration | `uv run pytest tests/test_cli_find.py -k one_collection -q` | ❌ new |
| SEM-004 | `--from 2026-11-10` inclusive, undated dropped; `--to` inclusive | integration | `uv run pytest tests/test_cli_find.py -k date -q` | ❌ new |
| SEM-004 | Duplicates hidden; `--include-duplicates` shows both | integration | `uv run pytest tests/test_cli_find.py -k duplicates -q` | ❌ new |
| SEM-004 | `--speaker` exact, case- and accent-insensitive, any speaker of a window | integration | `uv run pytest tests/test_cli_find.py -k speaker -q` | ❌ new |
| SEM-004 | `--type decision` → one stderr line, empty stdout, exit 0; mixed types → line + other results | integration | `uv run pytest tests/test_cli_find.py -k types_not_built -q` | ❌ new |
| SEM-004 | `--limit 0` (also 51, abc), bad `--type`, bad dates, blank query, `--store` + `--collection` → usage error, exit 2, nothing written | integration | `uv run pytest tests/test_cli_find.py -k usage -q` | ❌ new |
| SEM-004 | Missing store / no collections / unknown collection → one error line, exit 1 | integration | `uv run pytest tests/test_cli_find.py -k missing -q` | ❌ new |
| SEM-004 | Store's embedder used regardless of `MNV_EMBEDDER=model2vec` (no model load) | integration | `uv run pytest tests/test_cli_find.py -k embedder -q` | ❌ new |
| STO-002 | openai store, configured model differs → one error naming both models, no provider call, exit 1 | integration | `uv run pytest tests/test_cli_find.py -k openai -q` | ❌ new |
| SEM-005 | `show 2026-11-10-product-review --store index` → 9 utterance lines numbered 1..9 in order, format `<pos> <hh:mm:ss> <speaker>: <text>` | integration | `uv run pytest tests/test_cli_show.py -q` | ❌ new |
| SEM-005 | Unknown id → one error line, exit 1; default reads every configured collection (D-13); `--store` + `--collection` → usage error | integration | `uv run pytest tests/test_cli_show.py -q` | ❌ new |
| CFG-001 | README table equals the loader, including this milestone's keys | unit | `uv run pytest tests/test_config_docs.py::test_readme_configuration_table_matches_loader -q` | ✅ (extend) |
| — | Milestone 5 `mnv eval` thresholds still pass on the format-2 store (`assert rates.utterance >= 0.70`, `assert rates.segment >= 0.80`, tests/test_eval.py:296-306) | integration | `uv run pytest tests/test_eval.py::test_hash_thresholds -q` | ✅ |

### Sampling Rate
- **Per task commit:** the quick run command above.
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite green (baseline 2005 passed) before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] `tests/test_find.py` — fusion, BM25, SEM-002 scenarios.
- [ ] `tests/test_cli_find.py` — SEM-004 and STO-002 query scenarios.
- [ ] `tests/test_cli_show.py` — SEM-005.
- [ ] Shared helpers for a two-collection build and a duplicate pair (copied from `test_build.py` / `test_duplicates.py`, or moved to a small helper module).
- No framework install needed.

## Security Domain

### Applicable ASVS Categories (Level 1)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local CLI; no users (milestone 8) |
| V3 Session Management | no | — |
| V4 Access Control | partial | `--collection` names must be configured names (`check_collection` pattern), so a path is only ever built from a validated name; `COLLECTION_NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")` already restricts configured names (config.py:40) |
| V5 Input Validation | yes | argparse types: limit regex `[0-9]{1,9}` + range 1–50; ISO date regex + `fromisoformat`; `--type` choices; all SQL values bound as parameters (`?`), never formatted into SQL |
| V6 Cryptography | no | — |
| V7 Error handling / logging | yes | One-line errors through `_command_error`, which redacts configured credentials; no stack traces |
| V12 Files and resources | yes | Read-only, `enable_external_access=false`, `lock_configuration=true` connections (D-08); no extension loading |

### Known Threat Patterns for this stack

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| SQL injection through query text, speaker, dates or type | Tampering | Bound parameters only; table names come from a fixed dict, never from input |
| Path traversal through `--collection ../x` | Tampering / Info disclosure | Only configured collection names are accepted; check before the path is built |
| Terminal escape injection from transcript text, titles or speakers | Tampering | `strip_control_chars` + U+2028/U+2029 replacement on every printed field (find and show) |
| Secret echo in output or errors | Info disclosure | `_print_output(secrets, ...)` and `_command_error` (redaction) |
| Network or extension load from a query | Info disclosure / Elevation | Guarded connection; hash embedder in tests; `offline_network` fixture in the offline test |
| Text sent to a remote embedder for a mismatched store | Info disclosure | `openai_store_dimension` refuses before a provider exists; resolve all stores before embedding |

## Sources

### Primary (HIGH confidence; read or run this session)
- `src/mnv/semantic.py` (whole file), `src/mnv/terms.py`, `src/mnv/store.py` (whole file), `src/mnv/search.py`, `src/mnv/cli.py` (whole file), `src/mnv/layers.py`, `src/mnv/index.py:1-80`, `src/mnv/config.py` (constants and dataclasses), `src/mnv/build.py:1-260`, `src/mnv/duplicates.py`, `src/mnv/openai_embeddings.py:10-42`, `src/mnv/embeddings.py:36-45`, `src/mnv/windows.py:271-274`, `src/mnv/review.py:74-77`, `src/mnv/api.py:15-40`.
- `tests/test_cli_semantic.py`, `tests/test_terms.py`, `tests/test_config_docs.py`, `tests/test_build.py:1-145`, `tests/test_duplicates.py` (helpers), `tests/conftest.py`, `tests/test_readme_collections.py:1-60`, `tests/test_no_local_paths.py:1-30`, `tests/test_eval.py:296-306` (grep), `.github/workflows/ci.yml:21` (grep).
- OpenSpec: `openspec/changes/add-collections-and-hybrid-search/{proposal.md, design.md (D6), tasks.md, specs/semantic-search/spec.md, specs/store/spec.md, specs/layers/spec.md (LAY-001, LAY-005), specs/collections/spec.md (COL-005, COL-006)}`, `openspec/specs/providers/spec.md` (CFG-001), `openspec/specs/semantic-search/spec.md`.
- Scratch probes (not committed): hybrid BM25 + hash vectors + RRF on a guarded connection; the DuckDB configuration-conflict probe.
- Full suite baseline run: `2005 passed, 5 deselected`.

### Secondary / Tertiary
- None. No web sources were needed: the phase builds only on in-repo code, and design.md D6 already records the outside fact (the DuckDB `fts` install mode).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. No new dependency; versions read locally.
- Architecture: HIGH. The BM25 SQL, filters and fusion were run end to end on real stores.
- Pitfalls: HIGH. The DuckDB conflict and the undated meeting were reproduced; the RRF rounding was computed.
- Output-format details: MEDIUM. Separator, NULL date text and meeting time in `find` are assumptions A2–A4.

**Research date:** 2026-12-14
**Valid until:** 2027-01-13 (stable in-repo code; re-check if `semantic.py`, `store.py` or the README table change first)
