# Phase 39: Collections, routing and duplicates - Context

**Gathered:** 2026-12-14
**Status:** Ready for planning
**Ticket:** #99 (Collections, routing and duplicates). Discussion ran with `--auto`.

<domain>
## Phase Boundary

Group 2 of `openspec/changes/add-collections-and-hybrid-search/tasks.md`: routing rules, the optional `classify` pre-score, the review queue and privacy gate, duplicate links and primaries, one store per collection built by `mnv build` with an atomic swap, the commands `mnv build`, `mnv route` and `mnv review`, and a README worked routing example with two collections plus the folders to back up.

Requirements: COL-001 to COL-006. The requirement text is in `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md`, not here.

Out of scope: store format 2, windows and segments (phase 38, merged); keyword and hybrid search, `mnv find`, `mnv show`, `--include-duplicates` and the README configuration-table rows for this milestone's keys (phase 40, tasks.md group 3).
</domain>

<decisions>
## Implementation Decisions

### Command surface (classification questions Q1 and Q2)
- **D-01:** `<key>` in `mnv review <key> --collection NAME|--exclude` is the meeting id. Meeting ids are unique across the service and never reused (SRC-004, `src/mnv/manifest.py` `assign_meeting_id`). `mnv review` prints the meeting id as the first column, then the fields COL-003 names (source, name, date, reason, scores). An unknown id gives one error line and exit code 1. — **Reversibility:** costly — users and scripts type the key; changing it later breaks their commands.
- **D-02:** Bare `mnv route` routes every manifest file (person decision, then rules, then pre-score, COL-001 "When routing runs"), stores the decisions in the manifest, prints one line per file with its decision and the rule (or scores) that made it, and builds no store. `mnv route --dry-run` prints the same lines and writes nothing (COL-001, COL-003). Neither form embeds or stores meeting text.
- **D-03:** `--collection NAME` and `--exclude` are mutually exclusive and one is required when `<key>` is given; `NAME` must be a configured collection. `mnv review` with no key lists held files and review-band duplicate pairs (D-12).

### Configuration shape (classification question Q3)
- **D-04:** `collections` is a mapping keyed by name, like `sources.<name>` (SRC-001, `src/mnv/config.py`): `collections: {eng: {description: "..."}, finance: {}}`. Names must match `[a-z0-9][a-z0-9-]{0,62}` (COL-001); a bad name is a configuration error naming it. `description` is optional, one sentence. — **Reversibility:** costly — user config files depend on the shape.
- **D-05:** A rule in `routing.rules` is a mapping of condition keys (`source`, `folder`, `name`, `participants`, `keywords`) and exactly one action key: `collection: NAME`, `exclude: true` or `hold: true`. This follows the literal form in COL-001 "First matching rule wins" (`{folder: "eng/", collection: eng}`). Zero or two actions, an unknown key, an unknown collection, or a rule with no condition is a configuration error that names the rule by its 1-based number. — **Reversibility:** costly — user config files depend on it.
- **D-06:** New keys with spec defaults: `index_dir` (`index`), `routing.classify_threshold` (0.8), `duplicates.threshold` (0.5), `duplicates.review_threshold` (0.3), `duplicates.source_priority` (empty list). Thresholds are numbers in [0, 1] and `review_threshold <= threshold`. They follow CFG-001 (file, then `MNV_*` overrides for scalars; unknown keys are errors). README table rows for them are phase 40 work (tasks.md group 3); phase 39 must not break `tests/test_config_docs.py`.

### Rule matching (COL-001)
- **D-07:** `source` is an exact source name. `folder` is a path prefix of the file's path inside its source: the relative path for folder sources (the `source_file_id`) and the Drive path (`label` in `src/mnv/gdrive.py:159`) for Drive sources. The manifest does not store the Drive path today, so sync must persist it (new manifest column, filled on every sync, also for unchanged files). `name` is a case-insensitive `re.search` on the file name; `participants` matches when any speaker of the read transcript matches; `keywords` is a case-insensitive `re.search` on the first 5,000 characters of the decoded file text.
- **D-08:** The text used by `keywords` and by the classify pre-score is the same: the first 5,000 characters of the cached file decoded as the readers decode it (SRC-007 encodings). This is the only text that may reach a provider for a held file (COL-003).

### Pre-score (COL-002)
- **D-09:** Only collections with a `description` are scored. A classify provider error holds the file with a reason that names the failure (never the text or a secret), the run continues, and the exit code is 1, as sync treats a failing file (SRC-003).

### Duplicates (classification question Q4; COL-004, COL-005)
- **D-10:** Normalized text for the exact-copy hash is built from the reader's utterance texts (speaker labels and time marks are already removed by the readers), joined by spaces, then NFKC, `casefold()`, whitespace collapsed. CRLF and other encodings therefore hash equally (SRC-007 "Encodings").
- **D-11:** The Jaccard path needs both dates known and equal. The 10 percent duration guard applies only when both durations are known ("known durations", COL-004); otherwise it is skipped. Shingles are word 3-shingles of the normalized text.
- **D-12:** A pair in the review band (`review_threshold <= similarity < threshold`) is not linked. Both meetings stay stored and searchable as separate meetings; the pair is recorded in the manifest and `mnv review` lists it with its similarity. There is no command to resolve a pair in this phase. Source: COL-004 "The review band" checks only "not linked and `mnv review` lists it"; COL-003's privacy gate applies to routing holds, not to duplicate pairs.
- **D-13:** Links are computed per collection on every build. `meetings.duplicate_of` holds the primary's meeting id for non-primaries and NULL for primaries. Updating `duplicate_of` on an unchanged meeting (for example primary promotion after a removal, COL-005) is link maintenance, not a content change: text, ids and embeddings stay untouched (STO-002).

### Builds and stores (COL-006)
- **D-14:** Routing decisions, person decisions, held reasons with scores, and review-band pairs live in the SQLite manifest (`<data_dir>/manifest.sqlite`, WAL), in new tables or columns created with `CREATE TABLE IF NOT EXISTS` and a schema version bump. — **Reversibility:** costly — manifest schema migration for existing users.
- **D-15:** One build at a time: an OS file lock (`fcntl.flock`, non-blocking) on `<index_dir>/.build.lock`, released when the process ends, so a crash never leaves a stale lock. A second build prints one line saying a build is running and exits 1 before it changes anything.
- **D-16:** Each changed collection store is built as `layers.duckdb.tmp` (a copy of the current store, or a new store), committed, closed, then moved over `layers.duckdb` with `os.replace` (design D2). Unchanged collections are not rewritten.
- **D-17:** `mnv build --collection NAME` routes every manifest file and stores the decisions, but rebuilds only `NAME`; an unknown `NAME` is one error line and exit code 1. Held and excluded meetings, and meetings routed elsewhere, are removed from a store they were in.
- **D-18:** A folder under `index_dir` that is not a configured collection is ignored with one warning line naming it. Files directly in `index_dir` (such as the `mnv ingest` default `index/layers.duckdb`) are not folders and are not warned about.

### README
- **D-19:** The worked example uses collections `eng` and `finance` with the two rules of COL-001 "First matching rule wins". The backup section says: back up the configuration file and `<data_dir>` (`.mnv`: the manifest holds person decisions, and the cache holds the only copy of `mnv add` uploads); `<index_dir>` can be rebuilt with `mnv build`.

### Claude's Discretion
- Module layout (for example `src/mnv/routing.py`, `src/mnv/duplicates.py`, `src/mnv/build.py`), exact output line wording beyond the spec, and caching of classify scores by file SHA-256 and description to avoid repeat provider calls.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements and design
- `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md` — COL-001 to COL-006, all scenarios (acceptance criteria)
- `openspec/changes/add-collections-and-hybrid-search/proposal.md` — commands and impact
- `openspec/changes/add-collections-and-hybrid-search/design.md` — D1 one store per collection, D2 atomic swap and lock, D3 routing before any model, D4 duplicate thresholds
- `openspec/changes/add-collections-and-hybrid-search/tasks.md` — group 2 scope; group 3 owns README config rows
- `openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md` — STO-001, STO-002 rules that `mnv build` reuses
- `openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md` — SEM-004 `--include-duplicates` (phase 40)

### Current behaviour used here
- `openspec/specs/sources/spec.md` — SRC-001 sources, SRC-003 manifest, SRC-004 meeting ids, SRC-007 encodings, SRC-008 dates
- `openspec/specs/providers/spec.md` — CFG-001 configuration, CFG-002 roles, CFG-007 command provider (fake summarize/classify), CFG-008 classify contract

### Prior phase
- `.planning/phases/38-store-format-2-windows-and-segments/38-CONTEXT.md` — D-03 `duplicate_of` left NULL for this phase; D-01 config-loader pattern

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/mnv/store.py`: format 2 schema (`meetings.source_file`, `source_sha256`, `duplicate_of`, `duration_seconds`), `ingest`, `_write_store`, `FORMAT_VERSION = "2"`, embedder checks (STO-002).
- `src/mnv/manifest.py`: `open_manifest` (SQLite WAL), `files` table with `first_sync`, `cache_path`, `status`, `meeting_id`.
- `src/mnv/role_contracts.py`: `classify(question, text)` returns `p_yes` (CFG-008).
- `src/mnv/sources.py` / `src/mnv/gdrive.py`: sync; Drive listing has `label` (path inside the source).
- `src/mnv/config.py`: `Field`, `_ConfigLoader`, `MNV_*` overrides, `SOURCE_NAME` pattern for named mappings.

### Established Patterns
- One error line on stderr and exit code 1 for command errors (`src/mnv/cli.py` `_command_error`); secrets never printed (CFG-003).
- Tests run offline with the `hash` embedder; fake providers through command scripts and fake HTTP transports.

### Integration Points
- `src/mnv/cli.py`: new subcommands `build`, `route`, `review`.
- `src/mnv/sources.py`: persist the Drive path for `folder` rules (D-07).

</code_context>

<specifics>
## Specific Ideas

- Duplicate tests use synthetic meetings of at least 500 words; every 10th word replaced gives about 0.54, every 7th about 0.40 (design D4).
- Readers-not-blocked test: hold a read-only DuckDB connection in another process during `mnv build`.

</specifics>

<deferred>
## Deferred Ideas

- A command to resolve a review-band duplicate pair (link or not a duplicate). Not in COL-001 to COL-006; a new ticket if wanted.
- README configuration-table rows for `index_dir`, `collections`, `routing.*`, `duplicates.*` — phase 40 (tasks.md group 3).

</deferred>

---

*Phase: 39-collections-routing-and-duplicates*
*Context gathered: 2026-12-14*
