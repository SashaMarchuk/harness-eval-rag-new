# Phase 38: Store format 2, windows and segments - Pattern Map

**Mapped:** 2026-12-14
**Files analyzed:** 27 (6 source modules modified, 2 source modules new, 1 doc, 3 fixtures new, 15 test files new or changed)
**Analogs found:** 26 / 27 (the `topics.txt` fixture content has no analog; use the RESEARCH recipe)

Requirement text lives only in `openspec/`. This file maps code patterns only. All paths are repo-relative and git-tracked.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/mnv/windows.py` (new: token count, turns, windows, long-turn split, header) | utility (pure) | transform | `src/mnv/layers.py` (`_gap_scores`, `_boundaries`, `_extractive_summary`) + `src/mnv/index.py` `tokenize` | role-match |
| `src/mnv/terms.py` (new: `fold`, `keyword_tokens`, term rows, lengths) | utility (pure) | transform | `src/mnv/index.py:27,36-37` (`TOKEN_RE`, `tokenize`) | exact |
| `src/mnv/layers.py` (modify: windows, segments over windows, `segment_max_windows`, duration rule D-13, new return shape) | service | transform | itself (`build_layers`, `build_meeting_layers`) | exact |
| `src/mnv/store.py` (modify: schema v2, check order, prefix check, accepted types, deletes, inserts, output line; remove `_relax_null_columns`) | service / persistence | CRUD (one transaction) | itself (`_create_schema`, `_write_store`, `_insert_transcript`, `_find_sources`) | exact |
| `src/mnv/config.py` (modify: `layers` section, `LayerSettings`, `MNV_LAYERS__*`) | config | request-response (load/validate) | itself: `sources` section (`_file_sources`, `_build_sources`, `_apply_overrides`) | exact |
| `src/mnv/ingest.py` (modify: `Utterance.source_line`, readers carry line) | model + parser | file-I/O / transform | itself (`Utterance`, `_read_speaker_lines`, `_Cue`, `_merge_cues`) | exact |
| `src/mnv/cli.py` (modify: `_run_ingest` passes `config.layers`) | controller (CLI) | request-response | itself `src/mnv/cli.py:264-279` | exact |
| `src/mnv/mcp_query.py` (modify: descriptions for new tables and columns, D-12) | service (reader) | request-response | itself `_COLUMN_DESCRIPTIONS`, `schema_catalogue` | exact |
| `src/mnv/mcp_fetch.py` (modify: `SELECT * EXCLUDE (embedding)`, D-12) | service (reader) | CRUD (read) | itself `_LOOKUPS` | exact |
| `README.md` (modify: 3 `layers.*` rows in `## Configuration`) | config doc | — | `README.md:45` (`data_dir` row) | exact |
| `tests/fixtures/topics.txt` (new) | test fixture | — | `tests/fixtures/formats/turns.txt` (format only) | partial (content from RESEARCH recipe) |
| Synthetic Ukrainian meeting fixture (new, name at discretion) | test fixture | — | `tests/fixtures/formats/ukrainian.txt` | role-match |
| `tests/test_windows.py` (new) | test (unit) | transform | `tests/test_layers.py` | role-match |
| `tests/test_terms.py` (new) | test (unit + integration) | transform | `tests/test_layers.py` + `tests/test_store.py` reader helpers | role-match |
| `tests/test_segments.py` (new, long-turn + three topics) | test (unit + integration) | transform | `tests/test_layers.py` | exact |
| Source-line reader test (new, e.g. `tests/test_ingest_source_line.py`) | test (unit) | file-I/O | `tests/test_ingest_formats.py` | exact |
| `tests/test_store.py` (rewrite schema, old store, prefix, reingest) | test (integration) | CRUD | itself | exact |
| `tests/test_layers.py` (rewrite `assert_records`, LAY-006) | test | transform | itself | exact |
| `tests/test_layers_model.py` (replace with three topics) | test (model) | transform | itself | exact |
| `tests/test_meeting_layer.py` (unpacks, `#s01`, `[30, None, 5]`) | test | transform | itself | exact |
| `tests/test_cli_ingest.py` (output line, accepted types, format values) | test (CLI) | request-response | itself | exact |
| `tests/test_config.py` / `tests/test_config_docs.py` (layers keys) | test | request-response | `tests/test_config.py:6-27,66-79`, `tests/test_config_docs.py:33-70` | exact |
| `tests/test_mcp_query.py`, `tests/test_mcp_fetch_payload.py`, `tests/test_mcp_retrieval.py`, `tests/test_cli_semantic.py`, `tests/test_eval.py` | test (readers) | request-response | themselves | exact |

## Pattern Assignments

### `src/mnv/windows.py` (utility, transform) — new

**Analog:** `src/mnv/layers.py` (pure numpy/list helpers, frozen dataclasses) and `src/mnv/index.py` (`tokenize`).

**Imports and item dataclass pattern** (`src/mnv/layers.py:1-27`):
```python
"""Build linked utterance, topic segment and meeting layers for one transcript."""

import re
from bisect import bisect_left
from dataclasses import dataclass
...
import numpy as np

from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.ingest import Transcript
from mnv.openai_embeddings import OpenAIEmbedder


@dataclass(frozen=True)
class UtteranceItem:
    utterance_id: str
    meeting_id: str
    segment_id: str
    position: int
    ...
    embedding: np.ndarray
```
Copy: module docstring naming the requirement, `@dataclass(frozen=True)` item types, ids built as f-strings. Window id follows the existing id style:
`f"{meeting_id}#u{pos:04}"` (`layers.py:115`) and `f"{meeting_id}#s{number:02}"` (`layers.py:113`) → `f"{meeting_id}#w{position:04}"`.

**Token source** (`src/mnv/index.py:27,36-37`) — reuse, do not add a regex:
```python
TOKEN_RE = re.compile(r"[^\W_]+")

def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())
```

**Order of records** — reuse the same rule as `build_layers` (`src/mnv/layers.py:97-102`):
```python
kept = [u for u in transcript.utterances if u.text.strip()]
rows = list(enumerate(kept, 1))
if all(u.start_seconds is not None for u in kept):
    rows.sort(key=lambda row: row[1].start_seconds)
if not rows:
    raise ValueError(f"Transcript {meeting_id!r} has no nonblank utterances")
```
Errors inside the layer build must stay `ValueError`/`RuntimeError`, because `store.py:173-178` maps them to `"<file>: cannot build layers"`. Do not `.encode()` whole texts (RESEARCH Pitfall 7).

Greedy window loop, long-turn split (167/166/167), CJK count and header format: use RESEARCH Pattern 2 (no codebase analog).

---

### `src/mnv/terms.py` (utility, transform) — new

**Analog:** `src/mnv/index.py:27,36-37` (above) and the stdlib use in `src/mnv/ingest.py:15` (`import unicodedata`).

Pattern: `fold()` then `tokenize()`, `Counter` for `tf`. Phase 40 reuses `fold` and `keyword_tokens`, so keep them public (no leading underscore). See RESEARCH Pattern 5 for the exact body. Keyword text per type: window `header + "\n" + text`; utterance and segment `text`; meeting title and summary.

---

### `src/mnv/layers.py` (service, transform) — modify

**Analog:** itself.

**Reuse unchanged** — `_gap_scores` (`layers.py:54-61`).

**Parameterize the hard-coded limit** (`layers.py:64-85`, the line to change is 79):
```python
def _boundaries(scores: np.ndarray) -> list[int]:
    ...
    while at < len(cuts) - 1:
        start, end = cuts[at], cuts[at + 1]
        if end - start > 12:          # -> segment_max_windows
            first = start + 3
            legal_scores = scores[first - 1 : end - 3]
            cuts.insert(at + 1, first + int(np.argmin(legal_scores)))
        else:
            at += 1
    return cuts
```
Keep the "fewer than 6 → one segment" rule fixed (`layers.py:105`: `cuts = _boundaries(_gap_scores(vectors)) if len(rows) >= 6 else [0, len(rows)]`), now applied to window vectors.

**Replace the segment text embed** (`layers.py:106-108`, the second `embedder.embed(texts)` call). LAY-006: segment vector = unit mean of window vectors, no embed call. Embed order stays: utterances, windows, meeting (3 calls per meeting; `tests/test_meeting_layer.py:172-182` relies on it).

**Do not index an empty member list** — the current code does (`layers.py:131-132`):
```python
members[0].start_seconds,
members[-1].start_seconds,
```
D-11: an empty-owner segment gets `utterance_ids=[]`, `text=""`, `start_seconds=None`, `last_start_seconds=None`, `speakers` from its windows.

**Meeting duration (D-13)** — change `layers.py:183-185`:
```python
duration_seconds=max(
    (item.start_seconds for item in items if item.start_seconds is not None), default=None
),
```
to "start of the last utterance in reader order that has a time".

**Return shape** — `build_meeting_layers` (`layers.py:164-190`) returns a 3-tuple today. Change to a `NamedTuple` (e.g. `MeetingLayers`) with windows and terms; `typing.NamedTuple` is already the house style (`src/mnv/ingest.py:19,350`). Update every unpack listed in RESEARCH Pattern 3.

**Meeting fields kept** (`layers.py:169-190`): `title = transcript.title or meeting_id`, `_extractive_summary(items)`, date fallback `_meeting_date`, `embedding=embedder.embed([f"{title}. {summary}"])[0]`.

---

### `src/mnv/store.py` (persistence, CRUD) — modify

**Analog:** itself.

**Schema** (`store.py:81-125`): one `conn.execute(f"""CREATE TABLE ...""")` block, then `executemany` into `store_info`:
```python
conn.executemany(
    "INSERT INTO store_info VALUES (?, ?)",
    [
        ("format_version", FORMAT_VERSION),
        ("embedder", name),
        ("dimension", str(dimension)),
    ],
)
```
Add `query_prefix`, `document_prefix` (D-04). `_create_schema` needs the prefixes as parameters. Column style to copy: `VARCHAR[] NOT NULL` for lists, `BIGINT` for seconds, `FLOAT[{dimension}] NOT NULL` for vectors, nullable = no `NOT NULL`.

**Check order** — today (`store.py:276-292`) the embedder check runs before the format check:
```python
metadata = dict(conn.execute("SELECT key, value FROM store_info").fetchall())
stored_name = metadata.get("embedder", "unknown")
if remote_role is not None:
    stored_width = openai_store_dimension(
        stored_name, metadata.get("dimension"), remote_role
    )
elif stored_name != backend.name:
    raise StoreError(
        f"store uses {stored_name}, but selected {backend.name}. "
        "delete the store to rebuild"
    )
if metadata.get("format_version") != FORMAT_VERSION:
    raise StoreError("unsupported layer store format version")
if remote_role is None and metadata.get("dimension") != str(backend.dimension):
    raise StoreError(f"cannot add layers for {backend.name} to this store")
_relax_null_columns(conn)
```
New order: format (delete-and-rebuild line) → embedder → openai dimension + prefix → local dimension. Delete `_NULLABLE_COLUMNS` and `_relax_null_columns` (`store.py:128-153`) and the call. The prefix check must run before `OpenAIEmbedder(remote_role)` is built (`store.py:309`). Prefix defaults: `role.options.get("query_prefix", "")` (`src/mnv/openai_embeddings.py:16-17`).

**Delete on change** (`store.py:318-321`):
```python
if previous is not None:
    conn.execute("DELETE FROM utterances WHERE meeting_id = ?", [meeting_id])
    conn.execute("DELETE FROM segments WHERE meeting_id = ?", [meeting_id])
    conn.execute("DELETE FROM meetings WHERE meeting_id = ?", [meeting_id])
```
Add first: `DELETE FROM terms WHERE (item_type, item_id) IN (SELECT item_type, item_id FROM <lengths> WHERE meeting_id = ?)`, then the lengths table and `windows`. Never delete by id prefix or `LIKE` (Pitfall 2).

**Insert pattern** (`store.py:179-226`): one `conn.execute` for the meeting row, `executemany` with a list of tuples per table, `item.embedding.tolist()` for vectors. Copy for `windows`, `terms`, lengths.

**Output line** (`store.py:227`):
```python
return f"{meeting.meeting_id}: {len(utterances)} utterances, {len(segments)} segments"
```
→ `"<id>: <u> utterances, <w> windows, <s> segments"`.

**Accepted file types** (`store.py:230-247`): `_find_sources` uses `collect_transcripts` and `TRANSCRIPT_SUFFIXES` (`.txt`, `.vtt`). Switch to `mnv.sources.accepted(name, DEFAULT_SUFFIXES)`:
```python
# src/mnv/sources.py:53-55
def accepted(name: str, suffixes: Collection[str]) -> bool:
    """SRC-002: no leading dot, and an exact (case-sensitive) suffix match."""
    return not name.startswith(".") and name_suffix(name) in suffixes
```
`DEFAULT_SUFFIXES` is `src/mnv/config.py:27`. Do not widen `index.TRANSCRIPT_SUFFIXES` (it serves `mnv index`).

**Error mapping and publish — keep as is** (`store.py:326-357`): `ExitStack` + `closing(duckdb.connect(...))`, `conn.begin()` … `conn.commit()`; staged `TemporaryDirectory` + `os.link`; `duckdb.Error` → `"cannot write layer store {destination}"`. `ingest()` gains a `layers` keyword parameter; pass it to `_write_store` and on to `build_meeting_layers`.

---

### `src/mnv/config.py` (config) — modify

**Analog:** the `sources` section in the same file.

**Field schema type** (`config.py:71-84`):
```python
@dataclass(frozen=True)
class Field:
    accepts: Callable[[Any], bool]
    default: str | int | tuple[str, ...] | None = None
    required: bool = False
    scalar: bool = True

def _positive_int(value: Any) -> bool:
    return type(value) is int and value > 0
```
Add `LAYER_FIELDS = {"window_max_tokens": Field(..., 200), "overlap_max_tokens": Field(..., 60), "segment_max_windows": Field(..., 15)}`. `type(v) is int` rejects `bool`, as `_positive_int` does. D-15 bounds: `window_max_tokens >= 50`; `0 <= overlap_max_tokens < window_max_tokens` (cross-field, check after merge); `segment_max_windows >= 6`.

**Top-level allow-list** (`config.py:388-392`):
```python
for name in document:
    if name not in ("models", "data_dir", "sources"):
        key = _key_path("", name, secrets)
        raise ConfigError(f"unknown key {key}")
```
Add `"layers"`.

**File section read + unknown key** — copy `_file_sources` / `_check_source_keys` (`config.py:419-449`): mapping check (`"layers must be a mapping"`), each key in `LAYER_FIELDS` else `ConfigError(f"unknown key {_key_path('layers', key, secrets)}")`, return a copy into `settings`.

**Value check after merge** — copy `_build_sources` (`config.py:452-476`): defaults first, then `if not fields[key].accepts(value): raise ConfigError(f"{path}.{key} has an invalid value")`.

**Override branch** (`config.py:670-685`): add before the final `else`:
```python
elif parts[0] == "sources":
    ...
    value = _scalar_override(environ[name], path)
    _set_override(settings["sources"], source, key, value)
else:
    raise ConfigError(f"unknown key {path}")
```
New branch: `parts[0] == "layers"` with `len(parts) == 2` and `parts[1] in LAYER_FIELDS`, value via `_scalar_override(environ[name], path)`; otherwise `unknown key {path}`.

**Config object** (`config.py:233-239`): add `layers: LayerSettings = field(default_factory=LayerSettings)` next to `sources`; build it in `load_config` (`config.py:742-748`) after `_apply_overrides`.

---

### `src/mnv/ingest.py` (model + parsers) — modify

**Analog:** itself.

**Dataclass** (`ingest.py:21-27`):
```python
@dataclass(frozen=True)
class Utterance:
    # None means no speaker or no time (ING-002); display code maps it, the data keeps None.
    speaker: str | None
    start_seconds: int | None
    text: str
    end_seconds: float | None = None
```
Add `source_line: int | None = field(default=None, compare=False)` (D-14). Import `field` from `dataclasses` (line 16).

**Line numbers are already available** (`ingest.py:234-240`, `_numbered_lines` yields `(number, line)`). Speaker-line reader (`ingest.py:255-265`):
```python
for number, line in lines:
    parsed = _speaker_line(line)
    if parsed is not None:
        utterances.append(Utterance(*parsed))
    ...
    else:
        previous = utterances[-1]
        utterances[-1] = Utterance(
            previous.speaker, previous.start_seconds, f"{previous.text} {line}"
        )
```
Pass `source_line=number` on create; replace the positional rebuild with `dataclasses.replace(previous, text=...)` so the line survives. Paragraph reader: `ingest.py:288,293` (`Utterance(None, None, " ".join(block))`) — keep the first line number of the block.

**Cues** (`ingest.py:350-354`, `528-556`): add a line field to `_Cue` (NamedTuple); in `_merge_cues` the merged cue keeps `previous`'s line (as it keeps `previous.start_ms`); pass it into `Utterance(...)`. Whisper/WhisperX (`ingest.py:622-634`): `None`.

---

### `src/mnv/cli.py` (CLI controller) — modify

**Analog:** `src/mnv/cli.py:264-279`:
```python
lines = ingest(args.path, args.store, embedder, role=config.models["embed"])
_print_output(secrets, *lines)
return 0
```
Change only the call: add `layers=config.layers`.

---

### `src/mnv/mcp_query.py` (reader) — modify

**Analog:** itself (`mcp_query.py:14-51`, `86-100`). Add `windows`, `terms` and the lengths table to `_COLUMN_DESCRIPTIONS`, and one-line descriptions for every new column of existing tables (`metadata`, `duplicate_of`, `window_ids`, `end_seconds`, `source_line`). Update stale lines, e.g. `"embedding": "Embedding of the segment text."` → mean of window embeddings; `store_info.key` text mentions the prefixes. `schema_catalogue` raises `KeyError` on any column missing here:
```python
{"name": name, "type": data_type, "description": descriptions[name]}
for name, data_type, *_ in columns
```

### `src/mnv/mcp_fetch.py` (reader) — modify

**Analog:** itself (`mcp_fetch.py:10-25`). Replace each fixed column list with `SELECT * EXCLUDE (embedding) FROM <table> WHERE <id> = ?`. `_read_item` (`mcp_fetch.py:30-36`) already builds the dict from `cursor.description`, so no other change.

---

### `README.md` (config doc) — modify

**Analog:** `README.md:45`:
```
| `data_dir` | — | Any | `.mnv` |
```
Add `` | `layers.window_max_tokens` | — | Any | `200` | ``, and the same for `overlap_max_tokens` (`60`) and `segment_max_windows` (`15`), inside `## Configuration`.

---

### Test files

**`tests/test_config.py` (extend)** — copy `tests/test_config.py:15-27` (file value + `MNV_..._KEY` override + typo error, `type(...) is int`) and the parametrized invalid override test `tests/test_config.py:66-79`:
```python
@pytest.mark.parametrize(("name", "value", "path"), [...])
def test_invalid_environment_override(tmp_path, name, value, path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ConfigError) as error:
        load_config(environ={name: value})
    assert path in str(error.value)
```
Rows: `MNV_LAYERS__WINDOW_MAX_TOKENS`, unknown `MNV_LAYERS__X`, `true`, below-bound values.

**`tests/test_config_docs.py` (extend)** — `tests/test_config_docs.py:44-49` style:
```python
expected["data_dir", "Any"] = f"`{DATA_DIR_DEFAULT}`"
```
Add `expected[f"layers.{name}", "Any"] = _documented_default(description)` for each `LAYER_FIELDS` entry.

**`tests/test_layers.py` (rewrite `assert_records`)** — current helper `tests/test_layers.py:12-39`; line 39 asserts `backend.embed([segment.text])`. Replace with the unit-mean-of-window-vectors rule and window/utterance coverage. Keep the test shape of `test_short_transcript_layers` (`tests/test_layers.py:42-49`) and the "no embedding before rejection" `Mock(spec=...)` pattern (`tests/test_layers.py:52-58`).

**`tests/test_windows.py`, `tests/test_segments.py`, `tests/test_terms.py` (new)** — same style as `tests/test_layers.py`: plain functions, `Transcript(None, [Utterance(...)])` hand-built inputs, `get_embedder("hash")`, `pytest.mark.parametrize` with `ids=`. Store-level checks use `store.ingest(path, tmp_path, "hash")` and `open_store_reader(store_dir, guarded=True)` (`src/mnv/store.py:72-78`) for "Offline and locked".

**`tests/test_layers_model.py` (replace)** — `tests/test_layers_model.py:10-15`:
```python
@pytest.mark.model
def test_weekly_sync_model_segments():
    path = Path(__file__).resolve().parents[1] / "data/2026-11-03-weekly-sync.txt"
    backend = get_embedder("model2vec", local_files_only=True)
    _, segments = build_layers(path.stem, read_transcript(path), backend)
    assert [s.start_seconds for s in segments] == [5, 130, 220]
```
New: same marker and `local_files_only=True`, on `tests/fixtures/topics.txt`, asserting window cuts `[0, 8, 16, 24]`.

**Source-line reader test (new)** — `tests/test_ingest_formats.py:1-25`: module docstring naming requirements, `FIXTURES = Path(__file__).resolve().parent / "fixtures" / "formats"`, expected values written by hand from fixture text, never computed by a reader.

**`tests/test_store.py`** — schema: `TABLE_COLUMNS` dict (`tests/test_store.py:19-55`) extended to v2. Refusal before model load: copy `test_backend_conflict_is_reported_before_model_construction` (`tests/test_store.py:193-209`):
```python
def unexpected_model_load(*args, **kwargs):
    pytest.fail("an incompatible store reached model construction")

monkeypatch.setattr(Model2VecEmbedder, "__init__", unexpected_model_load)
assert main([... "--embedder", "model2vec"]) == 1
captured = capsys.readouterr()
assert captured.out == ""
(diagnostic,) = captured.err.splitlines()
```
Use it for "An old store" (build a format 1 store by DDL; replace `_pre_phase_store` at `tests/test_store.py:327-437`) with bytes compared by `sha256` before and after. Prefix mismatch: copy `remote_ingest` fixture and `test_openai_store_rejects_a_different_model_before_http` (`tests/test_store.py:446-505`). Reingest: extend `test_reingest_replaces_only_the_edited_meeting` (`tests/test_store.py:225`) to windows and terms; add meeting ids `a` and `a#b`.

**`tests/test_mcp_retrieval.py:409-414` and `tests/test_mcp_fetch_payload.py:46-53` (D-08)** — both keep `assert len(segment_ids) > 1` / `stored_segment_ids != segment_ids`. Point the store fixture at a multi-segment source (`tests/fixtures/topics.txt`) instead of the weekly sync or the 13-cue fixture. Do not remove the precondition.

## Shared Patterns

### One-line errors
**Source:** `src/mnv/store.py:29-30` (`class StoreError(Exception)`), `src/mnv/config.py:34` (`ConfigError`).
**Apply to:** store refusals (format 1, prefix), config validation. One line, names the key or prefix. Tests assert `(diagnostic,) = captured.err.splitlines()`.

### Layer build failures
**Source:** `src/mnv/store.py:173-178`:
```python
try:
    utterances, segments, meeting = build_meeting_layers(source.stem, transcript, embedder)
except (ValueError, RuntimeError) as exc:
    raise StoreError(f"{source.name}: cannot build layers") from exc
```
**Apply to:** `windows.py`, `terms.py`, `layers.py`. Raise only `ValueError` for bad input; no `IndexError` paths (empty-owner segments, D-11).

### One transaction, rollback by close
**Source:** `src/mnv/store.py:265-270` (`# Closing the connection rolls back any unfinished transaction.` + `conn.begin()`).
**Apply to:** every new insert/delete (windows, terms, lengths). No separate connection, no commit before the loop ends.

### No model or provider before checks
**Source:** `src/mnv/store.py:296-314` (embedder constructed lazily after the SHA-256 unchanged check).
**Apply to:** format and prefix checks; unchanged files do no parse, no embed, no write (`tests/test_store.py:156-190`).

### Offline tests
**Source:** `tests/conftest.py:174-178` (autouse `offline_embedder`: `MNV_EMBEDDER=hash`, `HF_HUB_OFFLINE=1`); `@pytest.mark.model` + `local_files_only=True` for real-model tests.
**Apply to:** all new tests.

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `tests/fixtures/topics.txt` (content) | fixture | — | No multi-topic fixture exists; use the verified recipe in RESEARCH "Code Examples" (24 paragraphs, 8 per topic, disjoint vocabularies after `embeddings.STOP_WORDS`, cuts `[0, 8, 16, 24]`). |
| Window greedy loop / long-turn split / CJK count inside `src/mnv/windows.py` | utility | transform | No token-budget code exists; use RESEARCH Pattern 2. |

## Metadata

**Analog search scope:** `src/mnv/` (layers, store, config, ingest, index, sources, cli, mcp_query, mcp_fetch, openai_embeddings), `tests/` (test_layers, test_layers_model, test_store, test_config, test_config_docs, test_ingest_formats, test_mcp_retrieval, test_mcp_fetch_payload), `tests/fixtures/`, `README.md`.
**Files scanned:** 20
**Tracked-source check:** every analog is under `src/`, `tests/` or the repo root and is git-tracked (`git ls-files`); no mirror paths.
**Pattern extraction date:** 2026-12-14
