# Phase 39: Collections, routing and duplicates - Research

**Researched:** 2026-12-14
**Domain:** Python CLI: rule routing, SQLite manifest migration, DuckDB per-collection stores with atomic swap, near-duplicate detection
**Confidence:** HIGH (codebase and empirical probes); MEDIUM on a few spec gaps logged as Open Questions

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Command surface (classification questions Q1 and Q2)
- **D-01:** `<key>` in `mnv review <key> --collection NAME|--exclude` is the meeting id. Meeting ids are unique across the service and never reused (SRC-004, `src/mnv/manifest.py` `assign_meeting_id`). `mnv review` prints the meeting id as the first column, then the fields COL-003 names (source, name, date, reason, scores). An unknown id gives one error line and exit code 1. — **Reversibility:** costly — users and scripts type the key; changing it later breaks their commands.
- **D-02:** Bare `mnv route` routes every manifest file (person decision, then rules, then pre-score, COL-001 "When routing runs"), stores the decisions in the manifest, prints one line per file with its decision and the rule (or scores) that made it, and builds no store. `mnv route --dry-run` prints the same lines and writes nothing (COL-001, COL-003). Neither form embeds or stores meeting text.
- **D-03:** `--collection NAME` and `--exclude` are mutually exclusive and one is required when `<key>` is given; `NAME` must be a configured collection. `mnv review` with no key lists held files and review-band duplicate pairs (D-12).

#### Configuration shape (classification question Q3)
- **D-04:** `collections` is a mapping keyed by name, like `sources.<name>` (SRC-001, `src/mnv/config.py`): `collections: {eng: {description: "..."}, finance: {}}`. Names must match `[a-z0-9][a-z0-9-]{0,62}` (COL-001); a bad name is a configuration error naming it. `description` is optional, one sentence. — **Reversibility:** costly — user config files depend on the shape.
- **D-05:** A rule in `routing.rules` is a mapping of condition keys (`source`, `folder`, `name`, `participants`, `keywords`) and exactly one action key: `collection: NAME`, `exclude: true` or `hold: true`. This follows the literal form in COL-001 "First matching rule wins" (`{folder: "eng/", collection: eng}`). Zero or two actions, an unknown key, an unknown collection, or a rule with no condition is a configuration error that names the rule by its 1-based number. — **Reversibility:** costly — user config files depend on it.
- **D-06:** New keys with spec defaults: `index_dir` (`index`), `routing.classify_threshold` (0.8), `duplicates.threshold` (0.5), `duplicates.review_threshold` (0.3), `duplicates.source_priority` (empty list). Thresholds are numbers in [0, 1] and `review_threshold <= threshold`. They follow CFG-001 (file, then `MNV_*` overrides for scalars; unknown keys are errors). README table rows for them are phase 40 work (tasks.md group 3); phase 39 must not break `tests/test_config_docs.py`.

#### Rule matching (COL-001)
- **D-07:** `source` is an exact source name. `folder` is a path prefix of the file's path inside its source: the relative path for folder sources (the `source_file_id`) and the Drive path (`label` in `src/mnv/gdrive.py:159`) for Drive sources. The manifest does not store the Drive path today, so sync must persist it (new manifest column, filled on every sync, also for unchanged files). `name` is a case-insensitive `re.search` on the file name; `participants` matches when any speaker of the read transcript matches; `keywords` is a case-insensitive `re.search` on the first 5,000 characters of the decoded file text.
- **D-08:** The text used by `keywords` and by the classify pre-score is the same: the first 5,000 characters of the cached file decoded as the readers decode it (SRC-007 encodings). This is the only text that may reach a provider for a held file (COL-003).

#### Pre-score (COL-002)
- **D-09:** Only collections with a `description` are scored. A classify provider error holds the file with a reason that names the failure (never the text or a secret), the run continues, and the exit code is 1, as sync treats a failing file (SRC-003).

#### Duplicates (classification question Q4; COL-004, COL-005)
- **D-10:** Normalized text for the exact-copy hash is built from the reader's utterance texts (speaker labels and time marks are already removed by the readers), joined by spaces, then NFKC, `casefold()`, whitespace collapsed. CRLF and other encodings therefore hash equally (SRC-007 "Encodings").
- **D-11:** The Jaccard path needs both dates known and equal. The 10 percent duration guard applies only when both durations are known ("known durations", COL-004); otherwise it is skipped. Shingles are word 3-shingles of the normalized text.
- **D-12:** A pair in the review band (`review_threshold <= similarity < threshold`) is not linked. Both meetings stay stored and searchable as separate meetings; the pair is recorded in the manifest and `mnv review` lists it with its similarity. There is no command to resolve a pair in this phase. Source: COL-004 "The review band" checks only "not linked and `mnv review` lists it"; COL-003's privacy gate applies to routing holds, not to duplicate pairs.
- **D-13:** Links are computed per collection on every build. `meetings.duplicate_of` holds the primary's meeting id for non-primaries and NULL for primaries. Updating `duplicate_of` on an unchanged meeting (for example primary promotion after a removal, COL-005) is link maintenance, not a content change: text, ids and embeddings stay untouched (STO-002).

#### Builds and stores (COL-006)
- **D-14:** Routing decisions, person decisions, held reasons with scores, and review-band pairs live in the SQLite manifest (`<data_dir>/manifest.sqlite`, WAL), in new tables or columns created with `CREATE TABLE IF NOT EXISTS` and a schema version bump. — **Reversibility:** costly — manifest schema migration for existing users.
- **D-15:** One build at a time: an OS file lock (`fcntl.flock`, non-blocking) on `<index_dir>/.build.lock`, released when the process ends, so a crash never leaves a stale lock. A second build prints one line saying a build is running and exits 1 before it changes anything.
- **D-16:** Each changed collection store is built as `layers.duckdb.tmp` (a copy of the current store, or a new store), committed, closed, then moved over `layers.duckdb` with `os.replace` (design D2). Unchanged collections are not rewritten.
- **D-17:** `mnv build --collection NAME` routes every manifest file and stores the decisions, but rebuilds only `NAME`; an unknown `NAME` is one error line and exit code 1. Held and excluded meetings, and meetings routed elsewhere, are removed from a store they were in.
- **D-18:** A folder under `index_dir` that is not a configured collection is ignored with one warning line naming it. Files directly in `index_dir` (such as the `mnv ingest` default `index/layers.duckdb`) are not folders and are not warned about.

#### README
- **D-19:** The worked example uses collections `eng` and `finance` with the two rules of COL-001 "First matching rule wins". The backup section says: back up the configuration file and `<data_dir>` (`.mnv`: the manifest holds person decisions, and the cache holds the only copy of `mnv add` uploads); `<index_dir>` can be rebuilt with `mnv build`.

### Claude's Discretion
- Module layout (for example `src/mnv/routing.py`, `src/mnv/duplicates.py`, `src/mnv/build.py`), exact output line wording beyond the spec, and caching of classify scores by file SHA-256 and description to avoid repeat provider calls.

### Deferred Ideas (OUT OF SCOPE)
- A command to resolve a review-band duplicate pair (link or not a duplicate). Not in COL-001 to COL-006; a new ticket if wanted.
- README configuration-table rows for `index_dir`, `collections`, `routing.*`, `duplicates.*` — phase 40 (tasks.md group 3).
</user_constraints>

## Summary

Phase 39 adds three commands (`mnv build`, `mnv route`, `mnv review`) on top of code that already exists. The manifest (`src/mnv/manifest.py`) holds every synced file. The cache holds its bytes. The readers (`parse_transcript_bytes`) turn bytes into utterances. The store module (`src/mnv/store.py`) writes format 2 layers. The classify contract (`role_contracts.classify`) returns `p_yes`. No new runtime dependency is needed. Everything else is new: shingles, union-find, the lock, `os.replace`.

The main engineering risk is the store write path. `ingest()` and `_insert_transcript` take the meeting id and file name from `source.stem` and `source.name`, pass no reader `format` or Drive created time, and write an existing store in place. A build reads hash-named cache files, so it must supply the id, name, format and created time from the manifest. It must also write a copy (`layers.duckdb.tmp`) and publish it with `os.replace`. Probes on the installed `duckdb==2.0.1` confirmed four facts. An open read-only connection in another process keeps reading the old file after `os.replace`. A new process reads the new file. A stale `layers.duckdb.tmp.wal` is replayed onto a fresh copy, which is data corruption unless it is deleted first. A new connection in a process that still holds an old one reads the old file (DuckDB's per-process instance cache).

The duplicate numbers in design D4 reproduce exactly. A 600-word meeting with every 10th word replaced gives Jaccard 0.541, and every 7th gives 0.402, for both distinct and repetitive vocabularies. The thresholds 0.5 and 0.3 therefore separate the two spec scenarios with a wide margin.

**Primary recommendation:** Build three new modules: `mnv/routing.py` (pure rule and score logic), `mnv/duplicates.py` (pure normalize, hash, shingle, Jaccard and grouping) and `mnv/build.py` (lock, route, link, copy-modify-swap). Refactor `store.py` into reusable pieces (identity check, delete-meeting, insert-from-Transcript) so `ingest()` behaviour and its tests stay unchanged. Extend `manifest.py` with a versioned migration (user_version 1 to 2).

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Config shape (`index_dir`, `collections`, `routing.*`, `duplicates.*`) | Config loader (`mnv/config.py`) | — | CFG-001: one loader validates the file and the `MNV_*` overrides |
| Routing decision (person, then rules, then pre-score) | Domain logic (`mnv/routing.py`, pure) | Manifest (persist) | Pure functions are cheap to test; the manifest is the shared state (design D2) |
| Classify pre-score | Provider layer (`role_contracts.classify`) | Routing | CFG-008 contract already exists |
| Person decisions, held reasons, scores, review pairs | Database: SQLite manifest | — | D-14; WAL allows one writer beside readers |
| Drive path for `folder` rules | Sync (`mnv/sources.py`) writes it to the manifest | Routing reads it | D-07: sync is the only place that sees the Drive `label` |
| Duplicate detection and primary choice | Domain logic (`mnv/duplicates.py`, pure) | Build writes `duplicate_of` | Pure; per collection (COL-005) |
| Collection store write | Storage: DuckDB file per collection (`mnv/build.py` plus `store.py` pieces) | Filesystem (`os.replace`, lock) | Design D1, D2 |
| CLI surface | `mnv/cli.py` | — | Existing `_dispatch` pattern |

<phase_requirements>
## Phase Requirements

The full text is in `openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md`. This table does not restate it. It only maps each requirement to the findings below.

| ID | Description | Research Support |
|----|-------------|------------------|
| COL-001 | Routing rules | Config Pattern 3; Routing Pattern 4 (folder path per source type); README Pattern 9; Pitfalls 6, 7, 12; manifest `source_path` (Pattern 2) |
| COL-002 | Classifier pre-score | Pattern 5 (margin with epsilon, score cache); Pitfall 8 (error text); fake classify command (Code Examples) |
| COL-003 | Review and the privacy gate | Pattern 4 (person first); Pattern 8 (review scope); Pattern 2 tables; privacy test recipe (Validation); Pitfall 9 (dry-run writes) |
| COL-004 | Duplicate recordings | Pattern 6; Jaccard probe (0.541 / 0.402); normalization; Pitfall 11 |
| COL-005 | Primary of a duplicate group | Pattern 6 grouping and tie-break; Pitfall 10 (first_sync resolution) |
| COL-006 | Collection stores | Pattern 1 (copy-modify-swap); Pattern 7 (required output lines); DuckDB probes; lock probe; Pitfalls 1 to 5 |
</phase_requirements>

## Project Constraints (from CLAUDE.md / AGENTS.md)

- Install `uv sync`; tests `uv run pytest`; lint `uv run ruff check .` (line length 100, `pyproject.toml`). [VERIFIED: AGENTS.md, pyproject.toml]
- Tests and CI never call a network model or download weights. The default suite uses the `hash` embedder. The autouse fixture sets both variables [VERIFIED: tests/conftest.py:174-178, quoted `monkeypatch.setenv("MNV_EMBEDDER", "hash")` / `monkeypatch.setenv("HF_HUB_OFFLINE", "1")`].
- CI runs `uv run ruff check .` and `uv run pytest` on `ubuntu-latest` with `python-version: "3.11"` and `timeout-minutes: 10` [VERIFIED: .github/workflows/ci.yml:13-29]. The suite takes 128 s locally today, so new subprocess tests must stay short.
- Every change comes with tests. Never skip or weaken a test. `tests/test_manifest.py:107` asserts `SCHEMA_VERSION == 1`. Bumping to 2 means updating that assertion to the new value, which is not a weakening. A migration test must also be added.
- Do only what the ticket asks. Do not add a resolve-pair command or README config-table rows (phase 40).
- Never write `/Users/<name>/` or `/home/<name>/` into a tracked file. `tests/test_no_local_paths.py` scans all tracked files, plans included. Use `~/...`.
- PRs and code comments are in English.
- PRC-001: phase 39 touches no UI path, so README and CLI changes need no screenshot. [VERIFIED: .github/scripts/check_pr_media.py:15-23, quoted `UI_PATH_GLOBS = ( "src/mnv/templates/**", "src/mnv/static/**", "src/mnv/web.py", "src/mnv/web/**", "**/*.html", "**/*.css", "**/*.js", )`]
- Requirement text lives only in `openspec/`. GSD never edits `openspec/`. Read the linked spec before planning.
- After the milestone PR is merged, run `openspec archive add-collections-and-hybrid-search --yes`. This is not in this phase.

## Standard Stack

### Core (all already pinned; nothing new)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| duckdb | 2.0.1 (pinned `duckdb==2.0.1`) | Collection stores | Existing store format 2 [VERIFIED: pyproject.toml; `duckdb.__version__` printed 2.0.1] |
| sqlite3 (stdlib) | Python 3.12.16 locally, CI 3.11 | Manifest, WAL | Existing manifest [VERIFIED: .github/workflows/ci.yml:21, quoted `python-version: "3.11"`] |
| fcntl (stdlib) | — | `flock` build lock | D-15; probe below |
| shutil / os (stdlib) | — | `copyfile`, `os.replace` | Design D2 |
| unicodedata, hashlib, re (stdlib) | — | NFKC, SHA-256, rule regexes | D-10, COL-001 |
| pyyaml | 6.0.4 | Config | Existing `_ConfigLoader` |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Exact Jaccard over date buckets | MinHash/LSH library | Not needed. Jaccard only runs between meetings with the same date, so the pair count is tiny. It would also add a dependency, and the proposal says "No new runtime dependency". |
| Copy-then-modify | Rebuild the whole store every time | A rebuild re-embeds every meeting. That breaks STO-002 (unchanged meetings keep ids and embeddings) and costs model time. |
| `fcntl.flock` | PID lock file | A PID file goes stale after a crash. flock is released by the kernel (probe). |

**Installation:** none. `uv sync` is unchanged.

## Package Legitimacy Audit

No external package is installed in this phase. The proposal says "No new runtime dependency" (`openspec/changes/add-collections-and-hybrid-search/proposal.md`). Only stdlib and already-pinned packages are used.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| (none) | — | — | — | — | — | — |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Empirical Probes (run this session; scripts in the scratchpad, not in the repo)

The scratchpad is not kept, so the script paths below may be gone later. The pasted outputs are the evidence. All probes ran with the project interpreter (`uv run python -I`, duckdb 2.0.1, Python 3.12.16, darwin). The CI runner is ubuntu-latest. Linux behaviour of the same calls is `[ASSUMED]` to match: inode semantics of `os.replace` and `flock` are POSIX.

### Probe A: DuckDB readers and `os.replace` (COL-006 "Readers are never blocked")
Script: `/private/tmp/claude-501/s/106741251170/scratchpad/duck_probe.py`. Output (verbatim, one long path trimmed):
```
wal after close: ['layers.duckdb']
holder-before [(1,)]
RW open while RO held: rc 1 _duckdb.IOException: IO Error: Could not set lock on file ".../duck/layers.duckdb": Conflicting lock is held in ...
2nd RO open while RO held: rc 0 [(1,)]
files before replace: ['layers.duckdb', 'layers.duckdb.tmp']
holder-after [(1,)]
holder-new-conn-same-process [(1,)]
new process RO after replace: [(2,)]
same-process: old [(2,)] new while old open [(2,)]
same-process after all closed: [(3,)]
final files: ['layers.duckdb']
```
Findings [VERIFIED: probe, darwin]:
1. A read-write open of the live store fails while another process holds it read-only. This matches design D2. A build must never open `layers.duckdb` read-write.
2. Many read-only opens coexist. The build may open the live store read-only to read `store_info` and the meeting digests.
3. `shutil.copyfile` of a store that another process holds read-only works. A read-write open of the copy works.
4. After `os.replace`, the holder's open connection still reads the old data (`holder-after [(1,)]`). A new process reads the new data (`[(2,)]`).
5. **Instance cache:** in a process that still holds any connection to the path, a *new* `duckdb.connect(path)` reads the OLD file (`holder-new-conn-same-process [(1,)]`, and `new while old open [(2,)]` after the second swap). Only after all connections in that process close does a new connection see the new file (`[(3,)]`).
6. A cleanly closed connection leaves no `.wal` file.

### Probe B: stale WAL on the temp file
Script: `/private/tmp/claude-501/s/106741251170/scratchpad/wal_probe.py`. Output:
```
after crash: ['layers.duckdb', 'layers.duckdb.tmp', 'layers.duckdb.tmp.wal']
fresh copy + stale wal reads: [(1,), (99,)]
files: ['layers.duckdb', 'layers.duckdb.tmp']
```
Finding [VERIFIED: probe]: a build that crashed after a commit leaves `layers.duckdb.tmp.wal`. The next build copies the store over `layers.duckdb.tmp`. DuckDB then **replays the stale WAL onto the fresh copy**, so the row `99` from the crashed run appears. The build must unlink both `layers.duckdb.tmp` and `layers.duckdb.tmp.wal` before every copy.

### Probe C: `fcntl.flock`
Script: `/private/tmp/claude-501/s/106741251170/scratchpad/lock.py`. Output:
```
same-process second fd: BlockingIOError 35
other process rc 1 BlockingIOError: [Errno 35] Resource temporarily unavailable
locked
after kill: acquired
```
Findings [VERIFIED: probe, darwin]: `LOCK_EX | LOCK_NB` raises `BlockingIOError` for a second open file description, in the same process or another one. The lock is released when the holder is killed. The errno is 35 on macOS and 11 on Linux, so code must catch `BlockingIOError` and must not compare errno.

### Probe D: Jaccard of word 3-shingles (design D4)
Script: `/private/tmp/claude-501/s/106741251170/scratchpad/jac.py` (normalize = NFKC, casefold, split; set of 3-word tuples; replacement words unique and absent from the meeting):
```
distinct k=10 0.541 k=7 0.402
vocab150 k=10 0.541 k=7 0.402
vocab40 k=10 0.541 k=7 0.402
500 k=10 0.5418 k=7 0.4008
501 k=10 0.5401 k=7 0.4017
1000 k=10 0.5401 k=7 0.4017
True
```
Findings [VERIFIED: probe]: every 10th word replaced gives 0.54, and every 7th gives 0.40, independent of vocabulary and length. This holds because one replaced word breaks 3 shingles: 0.7/1.3 = 0.538 and (4/7)/(10/7) = 0.40. The last line confirms that NFKC plus casefold plus collapsed whitespace hash `Hello  WORLD ﬁne` and `hello world fine` equally. Use shingle **sets**, not multisets.

### Probe E: `UPDATE duplicate_of` and delete-by-meeting on a real format 2 store
Script: `/private/tmp/claude-501/s/106741251170/scratchpad/upd_probe.py` (built with `mnv.store.ingest(data, ..., "hash")`):
```
rows equal: True [('2026-11-03-weekly-sync', None), ('2026-11-10-product-review', '2026-11-03-weekly-sync'), ('2026-11-17-incident-retro', None)]
after delete: (2,) (0,)
```
Findings [VERIFIED: probe]: `UPDATE meetings SET duplicate_of = ? WHERE meeting_id = ?` works on the PK table with array columns. It leaves `embedding` and `segment_ids` byte-equal (D-13). The existing delete sequence removes every row of one meeting.

## Architecture Patterns

### System Architecture Diagram

```
mnv sync ──► cache/<source>/<hash><sfx> + manifest.files (+ NEW source_path)
                                   │
mnv review <id> --collection/--exclude ──► manifest.person_decisions
                                   │
mnv route [--dry-run] / mnv build [--collection N]
   │  (build only) flock <index_dir>/.build.lock ── busy? ─► "a build is running", exit 1
   │  (build only) embedder identity check of every store in scope (read-only) ─► mismatch? exit 1, nothing changed
   ▼
 for each manifest row with status != 'removed' and cache_path not null:
   read cache bytes ─► parse_transcript_bytes(raw, filename, format, meeting_id, drive_created_time)
   │                  └─ read error ─► error line, exit 1, keep its old rows
   ├─ person decision? ──────────────────────────► collection / exclude
   ├─ rules (first match, all conditions AND) ──► collection / exclude / hold
   ├─ classify on and described collections? ─► classify(question, first 5,000 chars)
   │      best ≥ threshold and margin ≥ 0.2 ─► collection, else hold with scores
   │      ProviderError ─► hold "classify failed: <first line>", exit 1
   └─ else ─► hold "no rule matched"
   │
   ├─ route --dry-run: print lines, write nothing
   ├─ route: store decisions in manifest.routing, print lines
   ▼ (build)
 per collection in scope (sorted):
   members = routed meetings ─► duplicates: exact hash buckets + same-date Jaccard
          ─► union-find groups ─► primary by (source_priority, first_sync, meeting_id)
          ─► duplicate_of map + review-band pairs (to manifest)
   open live store read-only: {meeting_id: (sha256, duplicate_of)} ─► diff
   per meeting: "<meeting_id>: unchanged" | "<meeting_id>: <u> utterances, <w> windows, <s> segments"
   no diff ─► no write (collection-level line wording is ours)
   diff ─► unlink tmp + tmp.wal ─► copyfile(store, tmp) or new schema
        ─► RW tmp: BEGIN; delete gone/changed; insert changed (embed); update duplicate_of; COMMIT; CHECKPOINT; close
        ─► os.replace(tmp, store) ─► "saved: index/<collection>/layers.duckdb"
   failure ─► unlink tmp(+wal), store untouched, error line, exit 1
 unconfigured folders under index_dir ─► one warning line each
```

### Recommended Project Structure
```
src/mnv/
├── routing.py      # NEW: Rule matching, decide(), classify pre-score, RoutingDecision (pure apart from classify)
├── duplicates.py   # NEW: normalized_text, exact_hash, shingles, jaccard, link groups, choose primary (pure)
├── build.py        # NEW: build lock, route_all(), build_collections(), copy-modify-swap
├── review.py       # NEW (or inside build.py): list held/pairs, record person decision
├── store.py        # REFACTOR: expose check_store_identity, delete_meeting, insert_meeting(Transcript); ingest() unchanged
├── manifest.py     # EXTEND: schema v2 migration, new tables, source_path column
├── sources.py      # EXTEND: record_entry(..., source_path=label) on every sync, also unchanged rows
├── ingest.py       # EXTEND: public decoded_text(raw, filename, format) helper for keywords/classify text
├── config.py       # EXTEND: index_dir, collections, routing, duplicates
└── cli.py          # EXTEND: build, route, review subcommands
tests/
├── test_routing.py, test_duplicates.py, test_build.py, test_cli_route_review.py,
├── test_collections_config.py, test_manifest.py (migration), test_gdrive.py (Drive path), test_readme_collections.py
```

### Pattern 1: Copy, modify, swap (COL-006, D-16)
**What:** Never open the live store read-write. Read it read-only for the diff, and write a private copy.
**When:** Every collection with a change. A collection without a change is skipped with no copy.
```python
# Source: derived from probes A/B and src/mnv/store.py:315-421 (_write_store)
store = index_dir / name / STORE_FILE          # STORE_FILE = "layers.duckdb" (store.py:26)
tmp = store.with_name(STORE_FILE + ".tmp")
wal = tmp.with_name(tmp.name + ".wal")
for leftover in (tmp, wal):                    # Probe B: a stale .tmp.wal is replayed
    leftover.unlink(missing_ok=True)
try:
    if store.exists():
        shutil.copyfile(store, tmp)
    with closing(duckdb.connect(str(tmp))) as conn:
        conn.begin()
        if not store.exists():
            _create_schema(conn, identity.name, identity.dimension, *prefixes)
        for meeting_id in to_delete:            # gone, moved, held, excluded, or changed
            delete_meeting(conn, meeting_id)    # extracted from store.py:405-414
        for item in to_insert:                  # changed or new: embed only these
            insert_meeting(conn, item, embedder, settings)
        for meeting_id, primary in relinks:     # D-13: link maintenance only
            conn.execute("UPDATE meetings SET duplicate_of = ? WHERE meeting_id = ?", [primary, meeting_id])
        conn.commit()
        conn.execute("CHECKPOINT")              # belt and braces; close also checkpoints (probe A)
    os.replace(tmp, store)
except BaseException:
    for leftover in (tmp, wal):
        leftover.unlink(missing_ok=True)
    raise
```
The diff reads the live store with `duckdb.connect(str(store), read_only=True)` inside `closing(...)`. It must close before anything else in the process connects again (Pitfall 1).

### Pattern 2: Manifest schema v2 (D-14, D-07)
`open_manifest` runs `executescript(SCHEMA)`, then sets `PRAGMA user_version = {SCHEMA_VERSION}` without a condition [VERIFIED: src/mnv/manifest.py:45-60, quoted: `conn.executescript(SCHEMA)` / `conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")`]. `CREATE TABLE IF NOT EXISTS files (...)` never adds a column to an existing table. Recommended migration:
```python
# Source: recommendation; SQL names below are proposals [ASSUMED], not existing code
SCHEMA_VERSION = 2
conn.executescript(SCHEMA)                       # files (+ source_path in the CREATE) and new tables
conn.execute("BEGIN IMMEDIATE")                  # serialize concurrent first opens
columns = {row[1] for row in conn.execute("PRAGMA table_info(files)")}
if "source_path" not in columns:
    conn.execute("ALTER TABLE files ADD COLUMN source_path TEXT")
conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
conn.execute("COMMIT")
```
Do not run `executescript` inside an open transaction, because it issues a COMMIT first. Proposed new tables [ASSUMED names; planner's choice]:
- `routing(meeting_id PK, decision CHECK IN ('collection','exclude','hold'), collection, basis CHECK IN ('person','rule','score','none','error'), rule INTEGER, reason TEXT, scores TEXT /* JSON */, date TEXT, routed_at TEXT)`. Store the reader `date` here, because `mnv review` must print a date and the manifest has none.
- `person_decisions(meeting_id PK, collection TEXT NULL /* NULL = exclude */, decided_at TEXT)`. Key it by meeting id. The id survives renames and content changes (SRC-004), which COL-003 "A person decides" requires.
- `duplicate_pairs(collection, meeting_a, meeting_b, similarity REAL, PRIMARY KEY(collection, meeting_a, meeting_b))`. Replace the rows of a collection on every build of it.
- `classify_scores(sha256, question, score, PRIMARY KEY(sha256, question))` (optional cache, Claude's discretion).

Existing columns [VERIFIED: src/mnv/manifest.py:19-36]: `source, source_file_id, name, modified_time, size, sha256, first_sync, last_sync, status CHECK (status IN ('new', 'changed', 'unchanged', 'removed', 'error')), meeting_id UNIQUE, origin CHECK (origin IN ('sync', 'add')), format, cache_path, created_time`.

### Pattern 3: Config extension (D-04 to D-06)
- Top-level whitelist [VERIFIED: src/mnv/config.py:404, quoted `if name not in ("models", "data_dir", "sources", "layers"):`]. Add `"index_dir", "collections", "routing", "duplicates"`.
- `_apply_overrides` ends with `else: raise ConfigError(f"unknown key {path}")` (`config.py:729-730`). Add branches for `["index_dir"]`, `["routing", "classify_threshold"]`, `["duplicates", "threshold" | "review_threshold"]` and `["collections", <name>, "description"]`. `routing.rules` and `duplicates.source_priority` are lists and give `"... does not accept a scalar override"`, the same as `sources.<n>.suffixes`.
- Collection names: `re.compile(r"[a-z0-9][a-z0-9-]{0,62}")` with `fullmatch`. This is the COL-001 regex, and it differs from `SOURCE_NAME` (`config.py:31`, which allows `_`). As with sources, refuse a name that `contains_credential(name, secrets)` (`config.py:452-458` pattern).
- Thresholds: `type(v) in (int, float)`, not bool, `math.isfinite`, `0 <= v <= 1`. Cross-check `review_threshold <= threshold` after the overrides merge, like `_build_layers` (`config.py:481-490`).
- Rules: validate each mapping. Unknown key, zero or two actions, `exclude`/`hold` not `true`, unknown collection, no condition, or an invalid regex (`re.compile` raises `re.error`) gives an error such as `routing.rules[3] has an invalid value`. The text names the 1-based number (D-05) and never quotes the pattern. `source:` must **not** be checked against `config.sources`, because uploads use source `upload` (`UPLOAD_SOURCE = "upload"`, `src/mnv/upload.py:30`) and any `--source NAME`.
- Keep the new fields in their own constants (for example `ROUTING_FIELDS`, `DUPLICATE_FIELDS`), **not** in `LAYER_FIELDS` / `SOURCE_*`. `tests/test_config_docs.py:34-73` builds its expected README rows from exactly `ROLE_DEFAULTS`, `provider_fields`, `DATA_DIR_DEFAULT`, `SOURCE_COMMON_FIELDS`, `SOURCE_TYPE_FIELDS` and `LAYER_FIELDS`. It requires `documented == expected`, so phase 39 must add **no** row to the README `## Configuration` table. `Field.default` is typed `str | int | tuple[str, ...] | None` (`config.py:75`). Widen it to include `float` if `Field` is reused.
- `Config` is a frozen dataclass constructed only in `load_config` (`config.py:794`; no test builds it directly, per grep). Add fields with defaults, for example `index_dir: Path = Path("index")`, `collections: dict[str, CollectionConfig]`, `routing: RoutingConfig`, `duplicates: DuplicateSettings`.

### Pattern 4: Routing order (COL-001, COL-003, D-02)
```python
# Source: recommendation from COL-001 "When routing runs" and D-05, D-07, D-09
def decide(file, person, rules, classify_on, collections, score) -> Decision:
    if person is not None:                       # always first, wins over rules and scores
        return Decision.person(person)
    for number, rule in enumerate(rules, 1):     # first rule whose conditions ALL match
        if rule.matches(file):
            return Decision.rule(rule.action, number)
    described = {n: c.description for n, c in sorted(collections.items()) if c.description}
    if classify_on and described:
        return pre_score(file.text_5000, described, threshold)   # COL-002
    return Decision.hold("no rule matched")      # COL-001 "Nothing matches"
```
Conditions [D-07]: `source == file.source`. `folder`: `path is not None and path.startswith(rule.folder)`. The path is chosen per row like this:
- Folder sources (`origin = 'sync'`, configured `type: folder`): `source_file_id`, as D-07 names it. It is always present, so existing rows match right after the migration with no new sync.
- Drive sources (`type: gdrive`): the new `source_path` column (the Drive `label`). After the migration it is NULL on existing rows until the next `mnv sync`. A NULL path never matches a `folder` condition, so that row falls through to later rules, then the pre-score or `no rule matched`. Print nothing special; the README upgrade note says to run `mnv sync` once.
- Uploads (`origin = 'add'`) and rows whose source is no longer configured: no path, so `folder` never matches (Open Question 6).
- Sync should still write `source_path` for folder rows too (same value as `source_file_id`). Routing must not depend on it for folder rows.

The other conditions: `name`: `re.search(p, file.name, re.IGNORECASE)`. `participants`: any non-None speaker matches. `keywords`: `re.search(p, text[:5000], re.IGNORECASE)`. Compile each regex once, when the config loads.

A rule action `hold: true` is a decision with reason `rule N`. It must not fall through to the pre-score: "The first rule whose conditions all match SHALL decide".

### Pattern 5: Pre-score (COL-002)
```python
question = f"Does this meeting belong here: {description}?"   # literal from COL-002
scores = {name: classify(question, text, config=config) for name, description in described.items()}
ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
best_name, best = ranked[0]
runner_up = ranked[1][1] if len(ranked) > 1 else 0.0         # [ASSUMED] see Open Question 4
EPS = 1e-9                                                    # 0.3 - 0.1 == 0.19999999999999998
if best >= threshold - EPS and best - runner_up >= 0.2 - EPS:
    route to best_name
else:
    hold, reason "scores below threshold or margin", keep scores
```
Spec numbers: 0.92 and 0.10 go to `eng`. 0.85 and 0.75 are held, because the margin is 0.10. Always pass `config=config` explicitly. `classify()` otherwise calls `load_config()` (`role_contracts.py:64`, `load_config() if config is None else config`).

### Pattern 6: Duplicates and primary (COL-004, COL-005, D-10 to D-13)
```python
def normalized(transcript) -> str:            # D-10
    joined = " ".join(u.text for u in transcript.utterances)
    return " ".join(unicodedata.normalize("NFKC", joined).casefold().split())
exact = sha256(normalized.encode("utf-8")).hexdigest()
shingles = {tuple(words[i:i + 3]) for i in range(len(words) - 2)}
jaccard = len(a & b) / len(a | b) if a | b else 0.0
# Candidates: same exact hash (no date guard), or same known date (bucket by date) with
# |d1 - d2| <= 0.10 * max(d1, d2) when both durations known [ASSUMED formula], and jaccard >= threshold.
# Band: review_threshold <= jaccard < threshold, only for pairs that do not end in one group.
# Groups: union-find over links [ASSUMED transitive; Open Question 5].
# Primary: min by (priority index or len(priority), first_sync, meeting_id)  # final key deterministic
```
Duration of a meeting is `timed[-1]`, the start of the last utterance with a time [VERIFIED: src/mnv/layers.py:286-287, quoted `duration_seconds=timed[-1] if timed else None,`]. Compute it from the `Transcript` the same way, without building layers (no embedding). Date is `Transcript.date` (SRC-008).

### Pattern 7: Build output lines (COL-006 uses STO-001 and STO-002)
COL-006 says the build ingests "with the rules of STO-001 and STO-002". These lines are therefore **required**, per meeting, in the order the build handles them:
- Unchanged meeting: `<meeting_id>: unchanged`. STO-002 says: "An unchanged file SHALL leave the meeting's rows untouched and print `<meeting_id>: unchanged`", and STO-002 names `mnv build` explicitly. [CITED: openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md, STO-002]
- New or changed meeting: `<meeting_id>: <u> utterances, <w> windows, <s> segments`, the STO-001 line that `_insert_transcript` already returns (`store.py:276-279`).
- A saved store: `saved: <index_dir>/<collection>/layers.duckdb`, matching STO-001's `saved: index/layers.duckdb`.
- For `openai`: `truncated inputs: <n>`, as `_write_store` prints (`store.py:418-420`).

Our own wording (not in any spec, Claude's discretion): a header line per collection (for example `eng:`) so the per-meeting lines can be told apart, removal lines (for example `<meeting_id>: removed`), link-only changes (for example `<meeting_id>: duplicate of <primary>`), the D-18 warning, and the Pitfall 12 warning. A meeting whose only change is `duplicate_of` still prints `unchanged` for its content, because its rows other than `duplicate_of` are untouched (D-13).

### Pattern 8: `mnv review` scope (COL-003, COL-006, D-01, D-03)
- `mnv review <key> --collection NAME|--exclude` accepts **any** meeting id in the manifest, not only a held one. COL-006 "A file moves" has a person re-route a meeting already built in `eng`. Only an id that is not in the manifest gives one error line and exit code 1 (D-01).
- A `removed` row: recording a decision is harmless (it has no cache and is not routed). The planner may accept or refuse it; refusing is simpler to explain [ASSUMED].
- Recording a decision writes `person_decisions` and, in the same transaction, updates that meeting's `routing` row to basis `person`. The bare `mnv review` list then stops showing it as held at once. Nothing is built until the next `mnv build`.
- `NAME` must be a configured collection; check it against `config.collections` before writing (D-03).
- argparse: `key` is `nargs="?"`; `--collection` and `--exclude` go in a mutually exclusive group. A key with neither option, or an option without a key, is a usage error.

### Pattern 9: README worked example placement (D-19)
- `tests/test_config_docs.py:56-57` takes every line starting with `|` between `\n## Configuration\n` and the next `\n## ` [VERIFIED: tests/test_config_docs.py:56-57, quoted `section = readme.partition("\n## Configuration\n")[2].split("\n## ", 1)[0]` / `rows = [line for line in section.splitlines() if line.startswith("|")][2:]`]. Any table, even inside a `###` subsection there, breaks `documented == expected`.
- Put the example in its **own** `## ` section, for example `## Collections and routing`, after `## Configuration`. Inside it use `### Routing example` with one fenced `yaml` block. That lets a test reuse `_load_readme_example("Routing example", tmp_path, environ={})` (`tests/test_config_docs.py:110-119`), which calls `load_config`, `validate_complete()` and checks `missing_environment(environ) == []`.
- The YAML must therefore pass with an empty environment. Use only `folder` sources, no `gdrive` source (it needs `credentials_env`) and no `api_key_env`. Use `models: {embed: {type: hash}}` or omit `models` (default `model2vec`, which loads nothing at config time).
- Put the backup text in the same `## ` section, for example `### What to back up`. A test asserts the key phrases: the config file, `<data_dir>` with the manifest (person decisions) and the cache (the only copy of `mnv add` uploads), and that `<index_dir>` is rebuilt by `mnv build`.
- A strong test also runs the example: the two COL-001 rules on synthetic files, and `mnv route --dry-run` names rule 1 for a file in `eng/` that mentions `invoice`.

### Anti-Patterns to Avoid
- **Opening `layers.duckdb` read-write in a build.** It blocks every reader, and readers block it (probe A, finding 1).
- **Reusing `ingest()` for build.** It derives ids from `source.stem` (`store.py:383`, `meeting_id = source.stem`) and would key meetings by cache hash names.
- **Embedding or summarizing before routing.** It breaks the COL-003 privacy gate. Embed only inside the per-collection insert of routed meetings.
- **Storing `str(ProviderError)` as a held reason.** See Pitfall 8.
- **Matching `folder` without a trailing `/`.** It is a literal prefix, so `eng` also matches `engineering/`. The README example uses `eng/`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Reading transcripts | A new decoder or parser | `parse_transcript_bytes` (`ingest.py:845`) | Encodings, readers, header, date, SRC-007 to SRC-009 |
| Classify call | A new prompt or HTTP call | `role_contracts.classify(question, text, config=...)` | CFG-008 data block, schema validation, command and openai providers |
| Store schema and layers | A new DDL or layer builder | `_create_schema`, `build_meeting_layers` (store.py, layers.py) | STO-001 format 2 exactness |
| Embedder identity check | A new comparison | Extract the `_write_store` check (`store.py:349-379`) into a function | STO-002 messages and order (before any model load) |
| Delete a meeting | Ad-hoc deletes | Extract `store.py:405-414` | `terms` has no meeting id; prefix matching is wrong (comment at line 406-407) |
| Output line safety | Raw prints of names | `format_line` / `strip_control_chars` (`sources.py:58-65`), `_print_output` (`cli.py:106`) | Control chars, U+2028/2029, secret redaction |
| Error lines | Custom stderr | `_command_error` (`cli.py:101`) | One line, redacted |
| Lock | PID files | `fcntl.flock(fd, LOCK_EX | LOCK_NB)` | Kernel releases it on crash (probe C) |

**Key insight:** almost every risky part of this phase already exists in the codebase. The work is to refactor it so it can be reused (store pieces, decode helper, manifest columns), not to write it again.

## Runtime State Inventory

This is a schema-migration phase (manifest v1 to v2, store `duplicate_of` now populated).

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | Existing `<data_dir>/manifest.sqlite` at `user_version` 1 with a `files` table that has no `source_path` (`manifest.py:17-36`). Existing `index/layers.duckdb` from `mnv ingest`. | **Data migration:** `ALTER TABLE files ADD COLUMN source_path`, new tables, user_version 2, all inside `open_manifest`. Existing Drive rows keep a NULL path until the next `mnv sync`, which fills it on every sync, also for unchanged files (D-07). Stores need no migration: format 2 already has `duplicate_of`. |
| Live service config | None. Drive is read-only (SRC-001), and nothing is configured server-side. Verified by reading `gdrive.py`. | None |
| OS-registered state | None. No scheduler or daemon is added. The `.build.lock` flock is released on process exit (probe C). | None |
| Secrets/env vars | No new secret. New override names `MNV_INDEX_DIR`, `MNV_ROUTING__CLASSIFY_THRESHOLD`, `MNV_DUPLICATES__THRESHOLD`, `MNV_DUPLICATES__REVIEW_THRESHOLD`, `MNV_COLLECTIONS__<NAME>__DESCRIPTION` [ASSUMED; Open Question 3]. | Code only |
| Build artifacts | `index/<collection>/layers.duckdb.tmp` and `.tmp.wal` may be left after a crash (probe B). `.layers-*` temp folders from `mnv ingest` (`store.py:441`, `TemporaryDirectory(prefix=".layers-", dir=store_dir)`) can sit under `index/`. | The build deletes tmp and tmp.wal before copying. Skip dot-folders when warning about unconfigured collection folders (D-18) [ASSUMED]. |

## Common Pitfalls

### Pitfall 1: DuckDB per-process instance cache
**What goes wrong:** A process that keeps any connection to `index/eng/layers.duckdb` open gets the OLD file from every later `duckdb.connect(path)`, even after `os.replace`. Probe A: `holder-new-conn-same-process [(1,)]`.
**How to avoid:** The build opens the live store read-only only inside `closing(...)`, closed before the swap. In the COL-006 test, read "a new connection reads the new one" from a fresh subprocess, or from the test process only when it holds no connection to that path. Phase 40 readers must open and close per request. This is observed on darwin; Linux is [ASSUMED] the same (cache is inside DuckDB).
**Warning signs:** A test passes alone but fails after another test opened the same store in-process.

### Pitfall 2: Stale `layers.duckdb.tmp.wal` replayed onto a fresh copy
**What goes wrong:** Probe B shows that rows from a crashed build reappear (`[(1,), (99,)]`).
**How to avoid:** Unlink `tmp` and `tmp.wal` before `copyfile`, and again in the failure path. Add a test that pre-creates a garbage `layers.duckdb.tmp.wal` and asserts the build result ignores it.

### Pitfall 3: `ingest()` and `_insert_transcript` assumptions
**What goes wrong:** `_insert_transcript` calls `parse_transcript_bytes(raw, filename=source.name, meeting_id=source.stem)` (`store.py:179`) with no `format` and no `drive_created_time`, and inserts `source.name` as `source_file` (`store.py:206`). Cache files are named `sha256(source_file_id)[:16] + suffix` (`sources.py:95-97`). Passing a cache path loses the meeting id, the file-name date (SRC-008), and the source `format`.
**How to avoid:** Split `_insert_transcript` so the parse happens in the caller. Build passes `meeting_id=row["meeting_id"]`, `format=row["format"]`, `filename=<see Pitfall 4>`, and `drive_created_time=datetime.fromisoformat(row["created_time"])` when it is set (Python 3.11 accepts the `Z` suffix [ASSUMED from training; verify in a test]). Keep `ingest()` output identical, which `tests/test_store.py` and `tests/test_cli_ingest.py` pin.

### Pitfall 4: Google Docs have no mime type in the manifest
**What goes wrong:** Sync parses a Doc export with `filename=None` so a title such as `x.docx` cannot select the DOCX reader [VERIFIED: sources.py:471-476, quoted `filename=None if item.mime_type == gdrive.DOC_MIME else item.name,`]. The manifest stores no mime type. A build that passes `name` would read a Doc titled `x.docx` as a DOCX package and fail.
**How to avoid:** Detect a Doc export as `PurePosixPath(cache_path).suffix != name_suffix(name)`. A Doc cache suffix is always `.txt` (`sources.py:452`). For other files the cache suffix is the name suffix (`sources.py:458`, `cache_suffix ... = name_suffix(item.name)`; folder sources `sources.py:418`). For a Doc export pass `filename=None`, as sync does. The side effect is that a Doc gets no file-name date (SRC-008 falls back to the Drive created time). See Open Question 6. Alternatively add a `mime_type` column in the same migration. That is the planner's choice, but cleaner.

### Pitfall 5: Embedder selection for `mnv build`
**What goes wrong:** `_run_ingest` resolves the embedder as `--embedder`, then `MNV_EMBEDDER` (unless that name is a credential), then `models.embed.provider`. It refuses `None` and `"off"` [VERIFIED: src/mnv/cli.py:268-276]. A config with an explicit `models:` mapping that lists only `classify` turns `embed` off (README: "Within an explicit `models` mapping, any omitted role is `off`"). `select_embedder(None, ...)` also reads `MNV_EMBEDDER` itself (`embeddings.py`, `os.environ.get("MNV_EMBEDDER", default)`).
**How to avoid:** Reuse the same rule without the flag, as a shared helper: `MNV_EMBEDDER`, then `models.embed`, refusing off with a `build requires the embed role, which is off` style error [ASSUMED wording]. Tests stay offline through the autouse `MNV_EMBEDDER=hash`. The COL-003 privacy test must `monkeypatch.delenv("MNV_EMBEDDER")` and configure an `openai` embed role with a fake transport. Only resolve and load the embedder when some collection has a meeting to insert, so an unchanged build loads no model (as `store.py:395-404` does).

### Pitfall 6: `ProviderError` is not caught by `main`
**What goes wrong:** `main` catches `ConfigError, IndexBuildError, SearchError, StoreError, EvalError, SourceError, ManifestError, duckdb.Error, sqlite3.Error, OSError` [VERIFIED: src/mnv/cli.py:213-216]. `ProviderError` would escape as a traceback. `store.ingest` wraps it into `StoreError` (`store.py:453-454`).
**How to avoid:** In build, wrap embedding `ProviderError` / `ModelLoadError` as `StoreError` (or a `BuildError` added to the tuple). Classify errors are per file (Pitfall 8).

### Pitfall 7: Keyword text for non-text formats
**What goes wrong:** `_decode` is private and applies only to non-DOCX bytes (`ingest.py:124-137`, `ingest.py:860-865`). DOCX bytes are a zip, and Whisper JSON decodes to JSON syntax, so `keywords: "text"` would match every JSON file.
**How to avoid:** Add one public helper in `ingest.py`, `decoded_text(raw, *, filename, format) -> str`. It mirrors the branch in `parse_transcript_bytes`: DOCX gives `"\n".join(docx_lines(raw))`; otherwise `_decode(raw)`. Use it for both keywords and classify (D-08 says they are the same text). The JSON case is logged as Open Question 2.

### Pitfall 8: Classify failure text leaks into stored reasons
**What goes wrong:** `CommandProvider._exit_detail` appends the last 20 lines of the command's stderr to the error [VERIFIED: src/mnv/command_provider.py:60-69]. A command can echo its prompt, which holds the meeting text, to stderr. D-09 forbids text or secrets in the reason.
**How to avoid:** Store `"classify failed: " + str(exc).splitlines()[0]` (for example `classify command: exited with code 3`), then pass it through `redact_diagnostic(..., secrets)`. Print the error line through `_command_error`. Exit 1 at the end and continue the other files. Check `config.models["classify"].provider not in (None, "off")` before calling. `provider is None` (mapping without `type`) is a config error naming `models.classify.type`.

### Pitfall 9: "writes nothing" for `mnv route --dry-run`
**What goes wrong:** `open_manifest` writes even when only reading: it creates the folder and file, sets WAL, runs `executescript(SCHEMA)` and sets `user_version` (`manifest.py:47-56`). With the score cache, a dry-run could also insert scores.
**How to avoid:** Dry-run does no INSERT or UPDATE, including no classify-cache write. The test asserts that the `routing`, `person_decisions` and `duplicate_pairs` rows are unchanged and no store or `index_dir` folder is created. Whether a dry-run may perform the one-time schema migration is logged as Open Question 7. The strict alternative is a read-only URI connection (`file:...?mode=ro`).

### Pitfall 10: Primary tie-break by `first_sync`
**What goes wrong:** `first_sync` is `datetime.now(UTC).isoformat(timespec="seconds")` (`manifest.py:105-106`). Two files synced in one run usually tie.
**How to avoid:** Use the key `(priority_index, first_sync, meeting_id)`. Sources not in `source_priority` sort after listed ones with `len(priority)`. Tests that check first-sync order set `first_sync` explicitly through SQL on the manifest (controlled times), or sync in two runs with different seconds. Source and first_sync come from the manifest, not the store.

### Pitfall 11: Duplicate detection reads every routed file every build
**What goes wrong:** Links are recomputed per build (D-13), so each routed meeting is parsed again even when unchanged.
**How to avoid:** Accept this; parsing is local and cheap for thousands of files. Parse each manifest row **once** per run and reuse the `Transcript` for routing, duplicates and insert. Bucket the exact hash by value and the Jaccard pairs by date, so the comparisons stay near-linear.

### Pitfall 12: `--collection NAME` leaves moved or held meetings in other stores
**What goes wrong:** D-17 rebuilds only `NAME`. A meeting a person excluded or moved from `eng` stays in `index/eng/layers.duckdb` until `eng` is built. That has a privacy side for `--exclude`.
**How to avoid:** See Open Question 1. The minimum is one warning line per out-of-scope collection that still holds meetings no longer routed there, for example `eng: 1 meeting no longer routed here; run mnv build --collection eng`.

### Pitfall 13: Float margin comparisons
`0.3 - 0.1 == 0.19999999999999998` in Python. Compare with a small epsilon (Pattern 5). Otherwise a 0.2 margin that the spec accepts can be refused.

### Pitfall 14: Lock before anything changes
The lock must be taken before routing writes, the embedder check, folder warnings or any mkdir except `index_dir` itself. COL-006 says "changing nothing". Create `index_dir` with `mkdir(parents=True, exist_ok=True)` so the lock file can exist. Open the lock with `os.open(path, os.O_RDWR | os.O_CREAT, 0o644)` and keep the fd for the whole build. Never delete the lock file: deleting it races with a waiting process.

## Code Examples

### Fake classify command (COL-002), in the style of `tests/test_role_contracts.py:39-65`
```python
# Source: pattern of tests/test_role_contracts.py provider fixture (command branch)
script = tmp_path / "classify.py"
script.write_text(
    "import json, sys\n"
    "prompt = sys.stdin.read()\n"
    "scores = json.loads(sys.argv[1])\n"
    "for description, p in scores.items():\n"
    "    if f'Does this meeting belong here: {description}?' in prompt:\n"
    "        print(json.dumps({'p_yes': p})); break\n",
    encoding="utf-8",
)
config_text = yaml.safe_dump({
    "models": {"embed": {"type": "hash"},
               "classify": {"type": "command",
                            "argv": [sys.executable, str(script),
                                     json.dumps({"Engineering work.": 0.92, "Money and invoices.": 0.10})]}},
    "collections": {"eng": {"description": "Engineering work."},
                    "finance": {"description": "Money and invoices."}},
    "routing": {"rules": []},
    "sources": {"team": {"type": "folder", "path": str(source_dir)}},
})
```
`CommandProvider` sends the prompt on stdin and reads stdout when no `{out_file}` is present (`command_provider.py:102-131`). Without `{schema}` or `{schema_file}`, the schema instruction is appended to the prompt. The fake ignores it.

### Fake embed server that records texts (COL-003), from `tests/test_store.py:526-546` (`remote_ingest`)
```python
# Source: tests/test_store.py remote_ingest + tests/test_openai_embeddings.py _use_transport
seen = []
def reply(request):
    body = json.loads(request.content)
    seen.extend(body["input"])
    return httpx.Response(200, json={"data": [{"index": i, "embedding": [1.0, 0.0, 0.0]}
                                              for i, _ in enumerate(body["input"])]})
fake = openai_transport(*([reply] * 200))          # ScriptedOpenAI asserts on extra calls
client = httpx.Client
monkeypatch.setattr(httpx, "Client", lambda **kw: client(**{**kw, "transport": fake.transport}))
monkeypatch.delenv("MNV_EMBEDDER")                 # else the autouse fixture forces hash
# config: models.embed = {type: openai, base_url: https://embed.example.test/v1, model: m},
#         models.summarize = command script that appends stdin to a log file
# run main(["sync"]), main(["route"]), main(["build"]) in-process
assert not any("HELDMARKER" in text for text in seen)            # privacy gate
assert not any("HELDMARKER" in line for line in summarize_log_lines)
assert any("ROUTEDMARKER" in text for text in seen)              # positive control: fake is wired
```
`summarize` is never called by any code today. The only reference to it in `src/mnv` is `ROLE_DEFAULTS` [VERIFIED: grep `summarize` in src/mnv/*.py gave only config.py:21]. The summarize part of the assertion is therefore trivially true. Keep it anyway, because the scenario names it and it guards against later regressions.

### Readers-not-blocked test (COL-006)
```python
# Source: probe A
holder = subprocess.Popen([sys.executable, "-c", HOLDER_SRC, str(store)], stdin=PIPE, stdout=PIPE, text=True)
assert holder.stdout.readline().strip() == "1"           # meetings before
# add a second file to the eng folder, then main(["sync"]) and main(["build"]) in-process
assert main(["build"]) == 0
holder.stdin.write("\n"); holder.stdin.flush()
assert holder.stdout.readline().strip() == "1"           # open connection still reads the old store
fresh = subprocess.run([sys.executable, "-c", COUNT_SRC, str(store)], capture_output=True, text=True)
assert fresh.stdout.strip() == "2"                       # new connection reads the new one
```

### One-build-at-a-time test (COL-006), black-box
Start `mnv build` as a subprocess (`Path(sys.executable).with_name("mnv")`, as `tests/conftest.py:160` does). Use a fake `classify` command that blocks until a sentinel file appears, polling with a timeout and no fixed sleep for correctness. Then run `main(["build"])` in-process. Assert exit 1, exactly one stderr line about a running build, and no change: routing rows and the store bytes or mtime are the same. Then create the sentinel and wait for the first build. A cheaper unit test may hold `flock` on `<index_dir>/.build.lock` from a helper subprocess, since D-15 fixes the path.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| One store `index/layers.duckdb` by `mnv ingest` | One store per collection `index/<collection>/layers.duckdb` by `mnv build` | This phase | `mnv ingest --store` keeps working (proposal) |
| `duplicate_of` always NULL (38-CONTEXT D-03) | Set by build per collection | This phase | Phase 40 `--include-duplicates` filters on it |
| Manifest `user_version` 1 | 2 with migration | This phase | Old manifests are migrated on first open |

**Deprecated/outdated:** none.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Linux `os.replace` / `flock` / DuckDB behave as on darwin (probes A to C) | Probes | CI-only failures of the COL-006 tests; low (POSIX semantics) |
| A2 | Proposed manifest table and column names (`routing`, `person_decisions`, `duplicate_pairs`, `classify_scores`, `source_path`) | Pattern 2 | None functionally; naming only |
| A3 | Duration guard formula `abs(d1 - d2) <= 0.10 * max(d1, d2)` | Pattern 6 | Borderline pairs differ; spec says only "differ by at most 10 percent" |
| A4 | With one described collection, the runner-up score is 0.0 | Pattern 5 | One-collection setups route or hold differently |
| A5 | Doc export detected by cache suffix differing from the name suffix | Pitfall 4 | A Doc named `notes.txt` is parsed with `filename="notes.txt"` (text reader; harmless) |
| A6 | `datetime.fromisoformat` accepts Drive `...Z` times on Python 3.11 | Pitfall 3 | Drive created-time date fallback fails; cover with a test |
| A7 | Build embedder resolution is `MNV_EMBEDDER`, then `models.embed`, and off is refused | Pitfall 5 | Wrong embedder or a confusing error |
| A8 | Dot-folders under `index_dir` are skipped silently by the D-18 warning | Runtime State | An extra warning line for `.layers-*` temp folders |
| A9 | Review-band pairs are recorded only when the two meetings do not end in one linked group | Pattern 6 | Noise in `mnv review` |

## Open Questions (RESOLVED)

All nine were resolved by the plan-phase orchestrator before planning (locked alongside 39-CONTEXT.md):

1. **`mnv build --collection NAME` and stale meetings in other stores (D-17).**
   - Known: D-17 says rebuild only NAME, and also says held or moved meetings "are removed from a store they were in".
   - Unclear: whether removals apply to stores outside NAME. Removal needs no embedding, but it rewrites those stores.
   - Recommendation: rebuild only NAME as D-17's first sentence says. Print one warning per other collection that holds meetings no longer routed there. Ask the user if `--exclude` privacy should force removal everywhere.
   - **RESOLVED: `--collection NAME` re-embeds only NAME but removes held, excluded and moved-away meetings from every other store (COL-003, COL-006).**
2. **What text `keywords` and classify see for Whisper JSON and DOCX (D-08).** Literal D-08 gives JSON syntax for `.json` and paragraph lines for DOCX. Recommendation: DOCX gives paragraph lines (the reader's text lines). For JSON, confirm with the user whether the joined segment texts are meant.
   - **RESOLVED: first 5,000 characters of reader-exposed text: decoded file for txt/vtt/srt, paragraph lines for DOCX, joined segment texts for Whisper JSON.**
3. **Env override for `collections.<name>.description`.** CFG-001 says every scalar path is overridable, which suggests `MNV_COLLECTIONS__<NAME>__DESCRIPTION` like sources. Recommendation: support it, following `_source_override`.
   - **RESOLVED: support `MNV_COLLECTIONS__<NAME>__DESCRIPTION` (CFG-001).**
4. **Margin with a single described collection.** Recommendation: runner-up = 0.0 (A4).
   - **RESOLVED: runner-up score 0.0.**
5. **Transitive duplicate groups.** A~B and B~C but not A~C. Recommendation: union-find (transitive). The primary then links all three, and no content is merged (COL-005).
   - **RESOLVED: transitive (union-find); no content merged.**
6. **`folder` for uploads, and Doc file-name dates.** `mnv add` rows have source_file_id = absolute path (`upload.py:43-45`), which is not "inside a source". Recommendation: `source_path` NULL for uploads, so `folder` never matches them; a `source: upload` rule still works. Docs lose the file-name date if parsed with `filename=None` (Pitfall 4).
   - **RESOLVED: uploads never match `folder`; `source: upload` rules work; Docs keep today's file-name date behaviour.**
7. **Does a dry-run's one-time manifest migration count as "writing"?** Recommendation: allowed (schema, not data). Assert on decision rows.
   - **RESOLVED: allowed; tests assert no data rows change and stores are untouched.**
8. **A collection with no routed meetings: create an empty store or none?** Creating one for `openai` needs a provider probe call. Recommendation: no store until it has a meeting. Print `<collection>: no meetings`. Phase 40 `mnv find` must skip a missing store.
   - **RESOLVED: no store; `mnv build` prints `<collection>: no meetings`.**
9. **A person decision naming a collection later removed from config.** Recommendation: hold with reason `person decision names unknown collection <name>`.
   - **RESOLVED: hold with reason `person decision names unknown collection <name>`.**

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | install, test | ✓ | (used this session) | — |
| Python | runtime | ✓ | 3.12.16 local; CI 3.11 | — |
| duckdb | stores | ✓ | 2.0.1 | — |
| fcntl | lock | ✓ (POSIX: darwin, Linux CI) | stdlib | none on Windows; the project CI is Linux only |
| Network / models | — | not needed | — | hash embedder, fake providers |

**Missing dependencies with no fallback:** none.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (>=8, dev group), `addopts = "-m 'not model'"` |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/test_<file>.py -x -q` (per task) |
| Full suite command | `uv run pytest` (baseline this session: 1833 passed, 5 deselected in 127.81 s) and `uv run ruff check .` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| COL-001 | Condition forms (folder prefix, regex case-insensitive, keywords on first 5,000 chars only) | unit | `uv run pytest tests/test_routing.py -x -q` | ❌ Wave 0 |
| COL-001 | First matching rule wins; `mnv route --dry-run` names rule 1 | CLI | `uv run pytest tests/test_cli_route_review.py -x -q` | ❌ |
| COL-001 | Rule changed after build: re-route, decisions stored, meetings move; dry-run prints the same and writes nothing | CLI | `uv run pytest tests/test_build.py -k rule_changed -x -q` | ❌ |
| COL-001 | Nothing matches with classify off gives held `no rule matched` | unit and CLI | `uv run pytest tests/test_routing.py -k nothing -x -q` | ❌ |
| COL-001 | Config errors: bad collection name, rule with 0 or 2 actions, unknown key, unknown collection, no condition, bad regex; thresholds and cross-check; overrides | unit | `uv run pytest tests/test_collections_config.py -x -q` | ❌ |
| COL-001 | Drive path persisted on sync, also unchanged; folder rule matches a Drive subfolder file | CLI with fake_drive | `uv run pytest tests/test_gdrive.py -k path -x -q` | ✅ file; new tests |
| COL-002 | 0.92/0.10 routes to eng; 0.85/0.75 held with both scores in `mnv review`; provider error holds with a safe reason and exit 1 | CLI with fake command | `uv run pytest tests/test_routing.py -k classify -x -q` | ❌ |
| COL-003 | Person decision wins after file change, sync and build (twice) | CLI | `uv run pytest tests/test_cli_route_review.py -k person -x -q` | ❌ |
| COL-003 | Held files never reach the fake embed or summarize | CLI with fakes | `uv run pytest tests/test_build.py -k privacy -x -q` | ❌ |
| COL-003 | `mnv review` lists held (id first; source, name, date, reason, scores); unknown id exits 1 with one line; option exclusivity | CLI | `uv run pytest tests/test_cli_route_review.py -x -q` | ❌ |
| COL-004 | Exact copy with CRLF linked; 10th-word copy linked (about 0.54); 7th-word copy not linked and listed (about 0.40); two meetings on one day not linked | unit and build | `uv run pytest tests/test_duplicates.py tests/test_build.py -k duplicate -x -q` | ❌ |
| COL-005 | Source priority primary; promotion after removal (only `duplicate_of` changes, embeddings byte-equal); no cross-collection link | build | `uv run pytest tests/test_build.py -k primary -x -q` | ❌ |
| COL-006 | Two collections each hold only their own meetings | build | `uv run pytest tests/test_build.py -k two_collections -x -q` | ❌ |
| COL-006 | Readers never blocked (subprocess holder, fresh subprocess reader) | integration | `uv run pytest tests/test_build.py -k readers -x -q` | ❌ |
| COL-006 | One build at a time (second exits 1, one line, nothing changed) | integration | `uv run pytest tests/test_build.py -k one_build -x -q` | ❌ |
| COL-006 | A file moves: none of its rows remain in eng | build | `uv run pytest tests/test_build.py -k moves -x -q` | ❌ |
| COL-006 | STO-002 via build: unchanged gives `unchanged` and untouched rows; embedder mismatch exits 1 before any model load; stale tmp.wal ignored; unconfigured folder warning; `--collection` unknown exits 1 | build | `uv run pytest tests/test_build.py -x -q` | ❌ |
| Manifest | v1 manifest migrates (column added, rows kept, user_version 2) | unit | `uv run pytest tests/test_manifest.py -x -q` | ✅ update line 107 |
| README | Routing example YAML loads (`_load_readme_example` pattern, `### Routing example`) and backup text present; config table unchanged | docs | `uv run pytest tests/test_config_docs.py -x -q` | ✅ extend |
| Regression | `ingest()` behaviour unchanged after the store refactor | existing | `uv run pytest tests/test_store.py tests/test_cli_ingest.py -x -q` | ✅ |

### Sampling Rate
- **Per task commit:** the per-file quick commands above (each under about 30 s; avoid the 128 s full suite per task).
- **Per wave merge:** `uv run pytest && uv run ruff check .`
- **Phase gate:** full suite green before `/gsd-verify-work`.

### Wave 0 Gaps
- [ ] Shared test helpers (for example in `tests/conftest.py` or a `tests/collections_helpers.py`): a synthetic 500+ word meeting generator with deterministic words, a replace-every-kth-word helper using unique absent words, a folder-source config writer, and the fake classify command.
- [ ] Moving `fake_drive` from `tests/test_gdrive.py` to `conftest.py` is needed only if Drive-path routing tests live outside `test_gdrive.py`. Otherwise put them in that file.
- [ ] No framework install needed.

## Security Domain

### Applicable ASVS Categories (Level 1)

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | local CLI |
| V3 Session Management | no | — |
| V4 Access Control | partly | Collection isolation is structural: one file per collection (design D1). Links never cross collections (COL-005). |
| V5 Input Validation | yes | Collection name `fullmatch` of the COL-001 regex before it becomes a path part (`index_dir/<name>`), so `..` and `/` are impossible. `--collection NAME` is checked against configured names before any path is built. Rule regexes are compiled at load and error by rule number. Meeting ids and keys only go through parameterized SQL. |
| V6 Cryptography | no | SHA-256 is used for identity, not for security |
| V7 Errors and Logging | yes | Held reasons never hold meeting text or stderr tails (Pitfall 8). All output goes through `_print_output` / `_command_error` redaction. Names are passed through `format_line` / `strip_control_chars`. |
| V8 Data Protection | yes | Privacy gate: held and excluded files are never embedded, stored or sent to any provider except classify (COL-003). Classify gets only the first 5,000 characters (D-08). |

### Known Threat Patterns

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Meeting text leaks into the manifest or terminal through provider stderr | Information disclosure | First line of the error only, then redacted (Pitfall 8) |
| Path traversal through a collection name | Tampering | COL-001 regex `fullmatch`; argparse value checked against config |
| Output line forging through control characters or U+2028 in file names | Spoofing | `format_line` / `strip_control_chars` (`sources.py:58-65`) |
| Excluded meeting stays searchable in a store not rebuilt | Information disclosure | Open Question 1; at least warn |
| Catastrophic regex from user config on file text | DoS | User owns the config; input bounded to 5,000 chars for keywords; file names are short. Accept; no mitigation needed. |
| Credential value as a collection name reaching diagnostics | Information disclosure | `contains_credential` check, as for sources (`config.py:452-458`) |
| Symlinked `.build.lock` | Tampering | Local user's own folder; low. `os.open` without O_TRUNC never writes the target. |

## Sources

### Primary (HIGH confidence)
- Codebase files opened this session: `src/mnv/store.py` (24-27, 89-108, 315-460), `src/mnv/manifest.py` (16-60), `src/mnv/sources.py` (95-97, 170-263, 447-500), `src/mnv/gdrive.py` (156-167), `src/mnv/config.py` (26-33, 72-77, 400-409, 699-730, 763-796), `src/mnv/cli.py` (211-217, 265-281), `src/mnv/ingest.py` (105-144, 845-884), `src/mnv/layers.py` (282-288), `src/mnv/command_provider.py` (57-70, 102-137), `src/mnv/role_contracts.py`, `src/mnv/embeddings.py` (select_embedder), `tests/conftest.py`, `tests/test_config_docs.py`, `tests/test_role_contracts.py`, `tests/test_store.py` (526-563), `tests/test_gdrive.py`, `tests/test_manifest.py` (98-110), `.github/scripts/check_pr_media.py`.
- OpenSpec: `openspec/changes/add-collections-and-hybrid-search/{proposal,design,tasks}.md`, `specs/collections/spec.md`, `specs/store/spec.md`, `specs/semantic-search/spec.md` (lines 61-89); `openspec/specs/sources/spec.md`; `openspec/specs/providers/spec.md`.
- Empirical probes A to E (outputs pasted above).

### Secondary / Tertiary
- None. No web sources were needed. Graph context: `graphify status` reported `"disabled": true`.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. Nothing new; versions checked against the interpreter.
- Architecture: HIGH for store and lock (probes); MEDIUM for manifest table shapes (proposals).
- Pitfalls: HIGH. Each is backed by a probe or a quoted line.
- Spec gaps: logged as Open Questions 1 to 9.

**Research date:** 2026-12-14
**Valid until:** 2027-01-13 (stable; duckdb pinned)
