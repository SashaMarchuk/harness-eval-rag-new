# Phase 8: BM25 index and mnv index command (ticket #5, IDX-001) - Research

**Researched:** 2026-12-06
**Domain:** Deterministic on-disk BM25 index and an argparse console command, Python standard library only
**Confidence:** HIGH for the format, tokenizer, determinism and test design (all prototyped). MEDIUM for the `.vtt` reader interface (unmerged, see D-01).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

### Dependency on the WebVTT reader (classify Q1)
- **D-01:** IDX-001 needs both `.txt` and `.vtt` transcripts. The `.vtt` reader comes from ING-002 (ticket #3, phase 7, lane t3). Phase 8 uses that reader. **Hard precondition for execution:** the ING-002 reader must be on this branch. If it is absent, the execute step reports `blocked`. Do not add a stub. Do not skip `.vtt` files. Do not write a separate `.vtt` reader in this phase. Do not assume the reader's name or signature before it lands; read it from the code once it is on the branch. Sources: IDX-001 (both formats); `.planning/REQUIREMENTS.md` (ING-002 is its own requirement); CLAUDE.md "Do only what the ticket asks."
  - State on 2026-12-06: the reader is not on this branch or on the run base `ho/20261205-204632-bb49e2` (ce8940a). Lane t3 is in its plan step.

### Which files are read (classify Q2)
- **D-02:** Only the top level of `<folder>` is read; subfolders are not searched. Sources: IDX-001 says "in the folder"; CLAUDE.md says requirement text lives only in `openspec/`; the ING-001 reader `read_txt_dir` reads the top level only (`src/mnv/ingest.py:54`, STATE.md Phase 02 decision). The working brief (ticket comment 7) says "recursively"; it is not a requirement source and loses where it conflicts with the spec. A person can overrule this in the ticket thread.
- **D-03:** Files are processed in sorted path order, so the input listing order does not change the output. Source: ticket comment 7 (brief), and `read_txt_dir` already sorts.

### Index contents and output
- **D-04:** BM25 documents are chunks from ING-003 `chunk_utterances` (`src/mnv/chunking.py`), one chunk list per meeting, meeting id = file name without extension. Sources: IDX-001 ("over the chunks"), ING-003.
- **D-05:** The default output folder is `index/` (IDX-001). `.gitignore` already ignores `/index/`.
- **D-06:** After a build the command prints the number of meetings and chunks. Source: IDX-001 scenario.
- **D-07:** Determinism means byte-identical saved files for the same input, including a rebuild over an existing index. This is stricter than and compatible with IDX-001 "same ranking". No timestamps or random values in saved files; stable ordering of terms and documents. Source: ticket comments 6 and 7.
- **D-08:** BM25 settings: Okapi BM25, k1=1.5, b=0.75; tokenizer lowercases and splits on non-alphanumeric characters. These are ticket-thread decisions (comments 6 and 7), not OpenSpec requirements.

### Command entry point
- **D-09:** `mnv` is a console command with an `index` subcommand. A console command needs a `[project.scripts]` entry in `pyproject.toml`. `pyproject.toml` is on `autonomy.always_human_paths` in `.harness/config.sashko.json`. Use only the standard library (CLAUDE.md: no network, no new dependencies needed).

### Claude's Discretion
- On-disk file format and file names inside `index/` (must satisfy D-07).
- Module layout (for example `src/mnv/index.py` and `src/mnv/cli.py`) and the CLI parser (argparse).
- Behaviour on an empty folder or a missing folder: not specified by the sources. Keep it simple and test it; no traceback for a missing folder.

### Deferred Ideas (OUT OF SCOPE)
- A flag to choose the output folder (assumption in comment 6 mentions a configurable path; IDX-001 only fixes the default `index/`). Not needed by any acceptance check.
- Recursive folder search (brief, comment 7) — see D-02; a new ticket if wanted.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| IDX-001 | Build and save a BM25 index. `mnv index <folder>` reads every `.txt` and `.vtt` transcript in the folder, chunks it, builds a BM25 index over the chunks, saves it to `index/`; building twice from the same files gives the same ranking; `mnv index data` saves an index and reports the number of meetings and chunks. Full text: `openspec/changes/add-search-core/specs/index/spec.md` | Format (single `index/index.json`), tokenizer, persisted statistics, atomic overwrite, CLI shape, empty/missing-folder behaviour and the test map below |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

[VERIFIED: CLAUDE.md, read via system context this session]
- Small and deterministic: no API keys, no network calls, no embeddings.
- Every change comes with tests. Never skip or weaken a test.
- Do only what the ticket asks. Extra ideas go in a new ticket.
- PRs and code comments in English.
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .`.
- Requirement text lives only in `openspec/`. GSD never edits `openspec/`. Do not restate or reword requirements in plans.
- `/gsd-plan-phase`: list `openspec/changes/<id>/proposal.md`, `design.md` and the delta specs in `<canonical_refs>`. (`design.md` does not exist for `add-search-core`.)
- Implement only through GSD. After the milestone PR is merged: `openspec archive <id> --yes` (not part of this phase).

## Summary

IDX-001 is a small, standard-library-only phase. It needs three new pieces: a tokenizer plus BM25 statistics builder, a deterministic single-file saver, and an argparse `mnv index <folder>` command. The only external risk is the ING-002 `.vtt` reader, which is not on this branch (D-01). The plan must start with a precondition gate and must end as `blocked` if the reader is absent.

The strongest design choice is to persist only integers and text: per-chunk token length, `num_chunks`, `total_length`, and an inverted index of `[chunk_index, term_frequency]` pairs. Document frequency is `len(postings[term])`. `idf` and `avgdl` are derived by the searcher (SRCH-001). Saved floats are limited to the exact constants `1.5` and `0.75`, so no float formatting or libm difference can change the bytes. One file, written as UTF-8 bytes to a temp file in the same folder and moved with `os.replace`, gives byte-identical output and a safe overwrite.

I prototyped the format outside the repo. The same fixture produced the same SHA-256 across `PYTHONHASHSEED` 1, 2, 3 and random, and across CPython 3.12.16 and 3.15.2. Shuffled input lists reproduced the same bytes only after an explicit sort by file name, so the sort is real work and needs its own test.

**Primary recommendation:** Add `src/mnv/index.py` (tokenize, build, serialize, atomic save, folder collection) and `src/mnv/cli.py` (`main(argv) -> int`). Save one file, `index/index.json`, via `json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n"` encoded as UTF-8. Tokenize with `re.compile(r"[^\W_]+").findall(text.lower())`. Add only `[project.scripts] mnv = "mnv.cli:main"` to `pyproject.toml`, as its own human-gated task.

## Architectural Responsibility Map

This is a local CLI and library project. There is no browser, server or CDN tier. The tiers below are the project's own layers.

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| List and read transcript files, sorted | Library (`mnv.index`, uses `mnv.ingest`) | Filesystem | Readers live in `ingest.py`. Folder listing for mixed suffixes has no owner yet: t3 explicitly excludes a `.vtt` directory reader, so this phase owns the mixed listing. |
| Chunk transcripts | Library (`mnv.chunking`, existing) | — | ING-003 is done. Reuse `chunk_utterances`. |
| Tokenize and compute BM25 statistics | Library (`mnv.index`) | — | Pure functions on `Chunk` lists. No I/O, so they are unit-testable without any reader. SRCH-001 must reuse the same `tokenize`. |
| Serialize and save the index | Library (`mnv.index`) | Filesystem (`index/`) | Deterministic bytes plus atomic replace. |
| Parse arguments, print counts, map errors to exit codes | CLI (`mnv.cli`) | — | Thin layer. No logic beyond calling `mnv.index`. |
| Console entry point | Packaging (`pyproject.toml` `[project.scripts]`) | — | Human-gated path. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib `json`, `re`, `collections.Counter`, `pathlib`, `os`, `argparse`, `sys` | Python >=3.11 (`requires-python`); local `uv run` uses 3.12.16, CI uses 3.11 | Everything in this phase | CLAUDE.md: no new dependencies, no network. `pyproject.toml` has `dependencies = []` [VERIFIED: pyproject.toml:6 `dependencies = []`]. |

### Supporting (tests only, already in dev group)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | `>=8` | Test runner [VERIFIED: pyproject.toml:9 `dev = ["pytest>=8", "ruff>=0.6"]`] | All tests. Use `tmp_path`, `monkeypatch`, `capsys`. |
| ruff | `>=0.6` | Lint, `line-length = 100` [VERIFIED: pyproject.toml:22 `line-length = 100`] | `uv run ruff check .` |
| stdlib `hashlib`, `tomllib`, `importlib.metadata`, `subprocess` | 3.11+ | Test helpers (byte hash, pyproject check, entry-point check, real console script) | Determinism and CLI tests. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Hand-written BM25 | `rank_bm25` (PyPI) | Adds a dependency and a human-gated `pyproject.toml`/`uv.lock` change. BM25 statistics are about 30 lines. Rejected (CLAUDE.md "small", D-09). |
| JSON | `pickle`, `sqlite3`, `shelve` | `pickle` is a code-execution risk when SRCH-001 loads it and is not byte-stable across versions. `sqlite3` files are not byte-identical across rebuilds. JSON with sorted keys is stable and readable. |
| Many files in `index/` (postings, chunks, meta) | One file | Several files break atomicity (a crash can leave a mix of old and new) and leave stale files on rebuild. One file avoids both. |

**Installation:** none. `uv sync` after the `pyproject.toml` change creates the `mnv` script (see Pitfall 7).

**Version verification:** No external packages are installed in this phase, so no registry check applies.

## Package Legitimacy Audit

No external packages are installed in this phase (standard library only; `dependencies = []`). No package was recommended from search results or training data.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| none | — | — | — | — | — | — |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
 mnv index <folder>
        |
        v
 cli.main(argv) --argparse--> usage error: SystemExit(2)
        |
        v
 index.index_folder(folder, out_dir=Path("index"))
        |
        |-- folder missing / not a dir ---------------> IndexBuildError -> stderr, exit 1, nothing written
        v
 collect_transcripts(folder): top level only, suffix in {.txt,.vtt}, is_file(),
        sorted by file name
        |-- none found -------------------------------> IndexBuildError -> stderr, exit 1, old index untouched
        |-- two files share a stem (a.txt + a.vtt) ---> IndexBuildError -> stderr, exit 1
        v
 for each file, in order:  READERS[suffix](path) -> Transcript
        |                  chunk_utterances(transcript.utterances, path.stem) -> list[Chunk]
        |-- unreadable / bad UTF-8 -------------------> IndexBuildError -> stderr, exit 1
        v
 build_index([(file_name, chunks), ...])  -- pure, order-preserving
        |   tokenize(chunk.text) -> tokens ; length = len(tokens)
        |   postings[term] = [[chunk_index, tf], ...]   (ascending chunk_index)
        |-- zero chunks in total ---------------------> IndexBuildError -> stderr, exit 1
        v
 serialize(index) -> bytes   (sort_keys, compact, utf-8, trailing "\n")
        v
 save_index: mkdir -p out_dir; write out_dir/index.json.tmp (write_bytes);
        os.replace(tmp, out_dir/index.json)
        v
 cli prints   meetings: M / chunks: C / saved: index/index.json   -> exit 0
        v
 (later) SRCH-001 loads index/index.json
```

### Recommended Project Structure
```
src/mnv/
├── ingest.py      # existing: read_txt, (ING-002 reader once merged)
├── chunking.py    # existing: Chunk, chunk_utterances
├── index.py       # NEW: tokenize, build_index, serialize, save_index, collect_transcripts, index_folder
└── cli.py         # NEW: main(argv=None) -> int
tests/
├── test_index.py      # NEW: tokenizer, statistics, serialization, determinism, save (no reader needed)
└── test_cli_index.py  # NEW: folder handling, CLI, sample data, console script
pyproject.toml         # human-gated: add [project.scripts] only
```

### Persisted format (version 1), single file `index/index.json`

All keys are sorted by `sort_keys=True`, so the file order is alphabetical. Only ints, strings, lists, and the two constants `1.5` and `0.75` are written.

```json
{
  "chunks": [
    {"length": 3, "meeting_id": "a", "speakers": ["Ann"], "start_seconds": 0, "text": "Database database outage"}
  ],
  "meetings": [{"chunks": 2, "file": "a.txt", "meeting_id": "a"}],
  "num_chunks": 3,
  "num_meetings": 2,
  "params": {"b": 0.75, "k1": 1.5, "tokenizer": "lower-unicode-alnum-v1"},
  "postings": {"database": [[0, 2]], "outage": [[0, 1], [1, 1]]},
  "total_length": 12,
  "version": 1
}
```

(The real file is compact, one line, with a trailing newline. The block above is indented only for reading.)

Why each field exists:
- `chunks[i]` carries everything SRCH-001 needs for a citation and snippet (IDX-001's neighbour spec SRCH-001: meeting id, speaker, start time `hh:mm:ss`, snippet) [VERIFIED: openspec/changes/add-search-core/specs/search/spec.md, "each with a citation of meeting id, speaker and start time as `hh:mm:ss`, and a short snippet"]. The fields mirror `Chunk` [VERIFIED: src/mnv/chunking.py:27-31 `meeting_id: str` / `speakers: list[str]` / `start_seconds: int | float` / `text: str`] plus `length` (token count, the BM25 document length `dl`).
- `chunk_index` in postings is the position in `chunks`. Chunks are numbered in file order, then chunk order, so the number is stable.
- `df(term) = len(postings[term])`. `N = num_chunks`. `avgdl = total_length / num_chunks`. SRCH-001 derives `idf` and `avgdl`. Do not persist them: `math.log` comes from the platform libm and is not guaranteed bit-identical everywhere, and a float average adds a formatting question for no gain.
- `meetings` lists every transcript file, including one that yielded zero chunks (all lines skipped). This is how "every transcript represented" is checkable. `file` is the bare file name, never a path, so building from `data`, `./data` or `/abs/data` gives the same bytes.
- `params` records `k1`, `b` and a tokenizer name so a future change cannot be loaded silently with the wrong settings.

No loader (`load_index`) in this phase: SRCH-001 owns reading the index. Tests read the file with `json.loads`.

### Pattern 1: Pure builder, thin I/O around it
**What:** `build_index` takes `list[tuple[str, list[Chunk]]]` and returns a plain `dict`. Reading files and writing bytes sit outside it.
**When to use:** Always here. It lets statistics, ordering and serialization be tested with hand-built `Chunk` objects, with no reader and no disk.
**Example (design skeleton, not product code to copy blindly):**
```python
# Skeleton. Values used here (k1 1.5, b 0.75, index.json, index/) are from D-05 and D-08.
import json, os, re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from mnv.chunking import Chunk, chunk_utterances
from mnv.ingest import read_txt          # .vtt reader: see the unmerged note below

K1, B = 1.5, 0.75
TOKENIZER = "lower-unicode-alnum-v1"
INDEX_FILE = "index.json"
DEFAULT_INDEX_DIR = Path("index")
TOKEN_RE = re.compile(r"[^\W_]+")      # runs of Unicode letters/digits; "_" is a separator


class IndexBuildError(Exception):
    """A user-facing failure: the CLI prints the message and exits 1, no traceback."""


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def build_index(meetings: Sequence[tuple[str, list[Chunk]]]) -> dict:
    chunk_rows, meeting_rows, postings, total = [], [], {}, 0
    for file_name, chunks in meetings:
        meeting_rows.append({"file": file_name, "meeting_id": Path(file_name).stem,
                             "chunks": len(chunks)})
        for chunk in chunks:
            tokens = tokenize(chunk.text)
            index = len(chunk_rows)
            for term, tf in Counter(tokens).items():
                postings.setdefault(term, []).append([index, tf])
            chunk_rows.append({"meeting_id": chunk.meeting_id, "speakers": chunk.speakers,
                               "start_seconds": chunk.start_seconds, "text": chunk.text,
                               "length": len(tokens)})
            total += len(tokens)
    return {"version": 1, "params": {"k1": K1, "b": B, "tokenizer": TOKENIZER},
            "num_meetings": len(meeting_rows), "num_chunks": len(chunk_rows),
            "total_length": total, "meetings": meeting_rows, "chunks": chunk_rows,
            "postings": postings}


def serialize(index: dict) -> bytes:
    text = json.dumps(index, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False)
    return (text + "\n").encode("utf-8")


def save_index(index: dict, directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    target, temp = directory / INDEX_FILE, directory / (INDEX_FILE + ".tmp")
    temp.write_bytes(serialize(index))   # bytes: no newline translation, no locale encoding
    os.replace(temp, target)             # atomic on one filesystem; same folder guarantees that
    return target
```

`.vtt` dispatch (UNMERGED, `[ASSUMED]` — re-read `src/mnv/ingest.py` once ING-002 lands and use the real names):

Lane t3's in-progress research proposes adding `parse_vtt(text)` and `read_vtt(path)` to `src/mnv/ingest.py`, returning the same `Transcript` as the `.txt` reader, and explicitly excludes a `read_vtt_dir` [CITED: `git show harness/20261205-204632-bb49e2/t3:.planning/phases/07-read-vtt-transcripts-ticket-3-ing-002/07-RESEARCH.md`, "This phase adds `parse_vtt(text)` and `read_vtt(path)` to `src/mnv/ingest.py`" and "`read_vtt_dir` / reading `.vtt` files from a folder (IDX-001)" under out-of-scope]. That file is unmerged and may change. Do not treat these names as fact.

```python
# [ASSUMED] shape, to be replaced by what is actually merged:
READERS = {".txt": read_txt, ".vtt": read_vtt}
```

### Pattern 2: Mixed folder listing (this phase owns it)
`read_txt_dir` lists `.txt` only and sorts with `sorted(p for p in Path(directory).iterdir() if p.suffix == ".txt" and p.is_file())` [VERIFIED: src/mnv/ingest.py:55]. It cannot be reused for a mixed folder, and t3 will not add a `.vtt` equivalent. Write one listing and keep its rules identical:

```python
def collect_transcripts(folder: Path) -> list[Path]:
    paths = [p for p in folder.iterdir() if p.suffix in READERS and p.is_file()]
    return sorted(paths, key=lambda p: p.name)
```
- Sort key: file name across both suffixes (D-03 "sorted path order"; all paths share one parent, so name order equals path order). `a-b.txt` sorts before `a.txt` because `-` (0x2D) is below `.` (0x2E). Order by file name, not by stem, and test one such pair so nobody "improves" it.
- Suffix match is case-sensitive, like `read_txt_dir` (`.TXT` is skipped; STATE.md Phase 02 decision: ".txt suffix case-sensitive"). Same rule for `.vtt`.
- Top level only (D-02). A subfolder named `x.txt` is skipped by `is_file()`.

### Anti-Patterns to Avoid
- **Persisting `idf` or `avgdl`:** adds libm and float-format risk. Persist ints; derive on load.
- **Absolute or input-relative paths in the file:** the same data built from a different cwd or path spelling would produce different bytes. Store bare file names only.
- **Iterating a `set` or relying on dict order from unsorted input:** string hashing differs per process. Use `sort_keys=True` and ordered inputs. (Python's `PYTHONHASHSEED` changes `set` order between runs: `{'alpha','beta','gamma','delta'}` listed as `['beta','delta','gamma','alpha']` under seed 1 and `['delta','gamma','alpha','beta']` under seed 2 [VERIFIED: prototype run].)
- **`Path.write_text` for the index:** on Windows it translates `\n` to `\r\n` and uses the locale encoding. Use `write_bytes` of explicit UTF-8.
- **A second code path that tokenizes differently for queries:** SRCH-001 must import `mnv.index.tokenize`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Stable serialization | A custom writer or string-joining | `json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)` | Sorted keys fix term and dict order. `allow_nan=False` makes any NaN a loud `ValueError` instead of invalid JSON. Python writes floats with the shortest round-trip repr, and the only floats here are `1.5` and `0.75`. |
| Term counting | Manual dict loops | `collections.Counter` | Clear and correct. Insertion order is irrelevant after `sort_keys`. |
| Atomic overwrite | Delete-then-write | `os.replace(temp, target)` | A crash never leaves a half-written `index.json`. `os.replace` replaces an existing destination and is atomic on one filesystem [ASSUMED: Python docs, not re-fetched this session]. |
| CLI parsing and usage errors | `sys.argv` slicing | `argparse` with a required subparser | Usage errors and `--help` for free. Leaves room for the `search` subcommand in SRCH-001. |
| Tokenizing Unicode | A hand-made character-class table | `re` with `[^\W_]+` | Equivalent to `str.isalnum` runs (verified below). |
| Hashing in tests | Comparing parsed JSON | `hashlib.sha256(path.read_bytes())` | D-07 is about bytes, so compare bytes. |

**Key insight:** The deterministic output is easy if nothing in the saved data depends on the platform, the process or the input path. Keep the saved data to ints and strings.

## Tokenizer decision (D-08): Unicode alphanumerics, flagged

**Recommendation:** `TOKEN_RE = re.compile(r"[^\W_]+")` applied to `text.lower()`. Letters and digits of any script are token characters. Everything else, including `_`, punctuation, whitespace and symbols, separates tokens.

**Why not `[a-z0-9]+`:** On a Ukrainian sentence it drops every word. Prototype: `"Привіт, Світе! naïve café ² x_y İstanbul ß"` gives `['привіт', 'світе', 'naïve', 'café', '²', 'x', 'y', 'i', 'stanbul', 'ß']` with the Unicode regex, and `['na', 've', 'caf', 'x', 'y', 'i', 'stanbul']` with `[a-z0-9]+` [VERIFIED: prototype run, CPython 3.15.2]. Meeting transcripts in this organisation may not be English; a Cyrillic-blind index would return nothing and look broken.

**Equivalence to `str.isalnum`:** `[^\W_]` matched `chr(cp).isalnum()` for every code point except surrogates: 0 mismatches [VERIFIED: prototype run on CPython 3.12.16 and 3.15.2]. Choose either spelling; the regex is faster and one line. `\w+` is wrong because it keeps `_` (so `DB_pool` would stay one token); the fixture below catches that.

**Relation to ingest.py:** `ingest.py` uses `[0-9]` instead of `\d` for timestamps [VERIFIED: src/mnv/ingest.py:25-27 "[0-9] is used because \d also matches non-ASCII digits."]. That rule protects a fixed machine format (`hh:mm:ss`). Free text is different: non-ASCII digits and letters are real words. The two choices do not conflict. State this in a code comment so a reviewer does not "fix" it.

**Known limits, accept and document (do not add scope):**
1. Interpreter coupling: Unicode category tables differ by Python version (3.12.16 has Unicode 15.0.0, 3.15.2 has 17.0.0 [VERIFIED: `unicodedata.unidata_version`]). A character added to the tables after 15.0 could tokenize differently on 3.11 (CI) and 3.15. The ASCII-only choice would have no such coupling. The sample data and my fixtures produced identical bytes on 3.12.16 and 3.15.2 (sha `facb62a03fad68c6...` for the fixture with a Cyrillic word) [VERIFIED: prototype run]. Byte-identity is guaranteed per interpreter version, in practice across versions for text in long-established scripts. Flag this to the user (Open Question 2).
2. No Unicode normalization. A decomposed `é` (`e` + U+0301, category Mn, not alphanumeric) splits the word: NFD `café` tokenizes to `['cafe']`, NFC to `['café']` [VERIFIED: prototype run]. Adding `unicodedata.normalize("NFC", ...)` is one line but is not in D-08; leave it as a new-ticket idea.
3. `lower()`, not `casefold()` (D-08 says lowercase). `'İ'.lower()` becomes `i` plus U+0307, and the combining mark splits the token (`İstanbul` gives `['i', 'stanbul']`). Deterministic, so accepted.
4. No stopword removal, no stemming (not in D-08).

Only `chunk.text` is tokenized. Speaker names are stored for citation but are not searchable terms (IDX-001: "BM25 index over the chunks"; the chunk text is the document).

## Runtime State Inventory

Not applicable: this is a greenfield feature phase, not a rename or migration. The only runtime artefact is `index/index.json`, which a rebuild fully replaces.

## Common Pitfalls

### Pitfall 1: Shuffled input is only deterministic after an explicit sort
**What goes wrong:** `Path.iterdir()` order is filesystem-dependent. Without a sort, two checkouts can write different chunk numbering, so different bytes.
**Why it happens:** A tmp directory populated in reverse order does not reliably change `iterdir()` order on APFS or ext4, so a naive "create files in another order" test can pass without a sort.
**How to avoid:** Sort in `collect_transcripts`. Prove it by monkeypatching `Path.iterdir` to return the entries reversed and shuffled, then compare bytes.
**Warning signs:** Prototype: building from the reversed meeting list gave a different hash from the sorted one, while 20 shuffled-then-sorted lists all matched [VERIFIED: prototype run]. The sort carries the weight, so the test must exercise it.

### Pitfall 2: `mkstemp` makes the index mode 0600
**What goes wrong:** `tempfile.mkstemp` creates the file with mode `0o600`. After `os.replace`, the index would be `0600` while a plain write gives `0o644` under a normal umask [VERIFIED: prototype run: "mkstemp mode 0o600", "write_bytes mode 0o644"]. A rebuild would then change the file mode silently.
**How to avoid:** Use a fixed temp name `index.json.tmp` in the same folder and `Path.write_bytes` (default mode from umask), then `os.replace`. A fixed name is fine for a single-process CLI; a crash leaves at most one stale `.tmp` that the next run overwrites. Test that after a successful run the folder lists exactly `["index.json"]`.

### Pitfall 3: Hash-seed-dependent order
**What goes wrong:** Anything built from a `set` of terms or chunk ids changes order between processes. A same-process "build twice" test cannot see it (same seed).
**How to avoid:** `sort_keys=True`, ascending `chunk_index` built by in-order iteration (postings lists are naturally ascending). Test with two subprocesses at `PYTHONHASHSEED=1` and `PYTHONHASHSEED=2` and compare SHA-256. Prototype: identical for seeds 1, 2, 3 and random [VERIFIED: prototype run].

### Pitfall 4: `a.txt` and `a.vtt` share a meeting id
**What goes wrong:** meeting id is the file name without extension (ING-003), so both files yield the same `meeting_id`. Citations become ambiguous.
**How to avoid:** Fail with a clear message naming both files, exit 1, write nothing. Recommended; see Open Question 1.

### Pitfall 5: Empty folder, or no utterances at all
**What goes wrong:** `total_length / num_chunks` divides by zero in the searcher, and `mnv index empty/` would "succeed" with a useless index and overwrite a good one.
**How to avoid:** Raise `IndexBuildError` for "no `.txt` or `.vtt` files" and for "files found but zero chunks". Both exit 1 and leave any existing index untouched (the failure happens before the write). A single transcript with zero chunks among others is fine: it appears in `meetings` with `chunks: 0`.

### Pitfall 6: Tracebacks on bad input
**What goes wrong:** `read_txt` raises `UnicodeDecodeError` on invalid UTF-8 (STATE.md Phase 02: "invalid UTF-8 raises"). `Path.iterdir()` raises `FileNotFoundError` / `NotADirectoryError` on a bad folder. `mkdir` raises `FileExistsError` if `index` is a regular file.
**How to avoid:** Check `folder.is_dir()` first. Wrap reading in `try/except (OSError, UnicodeDecodeError)` and re-raise `IndexBuildError(f"cannot read {path.name}: {exc}")`. Wrap the save the same way (`OSError`). The CLI catches only `IndexBuildError` (plus the OS errors converted above), prints `mnv: error: ...` to stderr and returns 1. Do not catch bare `Exception`.

### Pitfall 7: The `mnv` console script exists only after a sync
**What goes wrong:** Adding `[project.scripts]` does nothing until the environment is re-synced. `uv run --no-sync mnv` in an old environment fails with "Failed to spawn: mnv ... No such file or directory" [VERIFIED: prototype run in the worktree's existing venv].
**How to avoid:** `uv run <anything>` re-syncs automatically when `pyproject.toml` changed, and it also worked offline from the cache [VERIFIED: `uv run --offline mnv index data` in a scratch copy built the project, installed the script and printed the script's output]. CI runs `uv sync --locked`. Adding `[project.scripts]` did not change `uv.lock`: `uv sync --locked --offline` passed and `diff` against the original `uv.lock` was empty [VERIFIED: scratch copy run]. So the human-gated change is exactly three lines in `pyproject.toml` and no lock edit.
Also: a script's return value becomes the exit code (`main()` returning 3 gave shell rc 3 [VERIFIED: scratch run]), so `main` must return an `int`.

### Pitfall 8: Tests that write into the repo's `index/`
**What goes wrong:** The default output folder is relative (`index/`), and the output-folder flag is a deferred idea. A test that calls `main(["index", "data"])` from the repo root writes `index/` into the working tree.
**How to avoid:** Every CLI test uses `monkeypatch.chdir(tmp_path)` and passes the input folder as an absolute path (`DATA_DIR`). Subprocess tests set `cwd=tmp_path`. Library tests call `save_index(index, tmp_path / "idx")` directly (a normal parameter of the library function, not a CLI flag). Do not add `--out`.

### Pitfall 9: Weakening a test to get past the blocked reader
**What goes wrong:** Skipping, stubbing or `xfail`-ing the `.vtt` cases when the reader is absent breaks D-01 and CLAUDE.md ("Never skip or weaken a test").
**How to avoid:** Task 0 of the plan is a gate: confirm the ING-002 reader exists on the branch (`uv run python -c "from mnv.ingest import <name>"` with the real name read from `src/mnv/ingest.py`). If absent, stop and report `blocked`. Do not write tests or code around the gap.

## Code Examples

### Hand-computable fixture (ASCII, no reader needed)
Built from `Chunk` objects directly (frozen dataclass, fields in the order `meeting_id, speakers, start_seconds, text` [VERIFIED: src/mnv/chunking.py:27-31]):

```python
A = [Chunk("a", ["Ann"], 0, "Database database outage"),
     Chunk("a", ["Ann", "Bo"], 30, "The outage, the fix!")]
B = [Chunk("b", ["Cy"], 5, "Fix-it: DB_pool 80%")]
meetings = [("a.txt", A), ("b.vtt", B)]
```
Hand-computed expectations (checked against the prototype's behaviour: the same three chunks plus one Cyrillic word gave `total_length` 13, so without it 12):

| Chunk | Tokens | length |
|-------|--------|--------|
| 0 | database, database, outage | 3 |
| 1 | the, outage, the, fix | 4 |
| 2 | fix, it, db, pool, 80 | 5 |

- `num_meetings = 2`, `num_chunks = 3`, `total_length = 12`, `avgdl = 12 / 3 = 4.0`.
- df: `database` 1, `outage` 2, `the` 1, `fix` 2, `it` 1, `db` 1, `pool` 1, `80` 1. (`DB_pool` splits into `db`, `pool`; `Fix-it` splits into `fix`, `it`; `80%` becomes `80`.)
- tf: `database` in chunk 0 is 2, `the` in chunk 1 is 2.
- Postings: `outage` is `[[0, 1], [1, 1]]`, `fix` is `[[1, 1], [2, 1]]`, `database` is `[[0, 2]]`.
- Add a name-order pair to the sort test: `a-b.txt` sorts before `a.txt` and `a.txt` before `a.vtt`.

### Sample-data expectations for `mnv index data`
- Meetings: 3 (`2026-11-03-weekly-sync`, `2026-11-10-product-review`, `2026-11-17-incident-retro`) [VERIFIED: ls data/].
- Chunks: weekly-sync 2, product-review 1 [VERIFIED: prototype run with the real `read_txt` and `chunk_utterances`]. incident-retro 1 is ILLUSTRATIVE only: my prototype used a throwaway stub parser, not the ING-002 reader (6 cues, about 100 words, under the 120-word limit). The plan must recompute this with the real reader and then hard-code the number. Expected total is 4 chunks, to be confirmed.
- Token totals from the same prototype (`total_length` 373, 216 distinct terms) are illustrative and should not be asserted.

### CLI skeleton
```python
# src/mnv/cli.py  (skeleton)
import argparse, sys
from pathlib import Path
from mnv.index import DEFAULT_INDEX_DIR, INDEX_FILE, IndexBuildError, index_folder

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mnv", description="Local search over meeting transcripts")
    sub = parser.add_subparsers(dest="command", required=True)
    index_parser = sub.add_parser("index", help="build and save a BM25 index")
    index_parser.add_argument("folder", type=Path)
    args = parser.parse_args(argv)           # usage errors: SystemExit(2), argparse prints to stderr
    try:
        index = index_folder(args.folder, DEFAULT_INDEX_DIR)
    except IndexBuildError as exc:
        print(f"mnv: error: {exc}", file=sys.stderr)
        return 1
    print(f"meetings: {index['num_meetings']}")
    print(f"chunks: {index['num_chunks']}")
    print(f"saved: {DEFAULT_INDEX_DIR / INDEX_FILE}")
    return 0
```
Output wording is free (CONTEXT does not fix it); labelled lines avoid "1 meetings" plural logic and are easy to assert with a regex. `pyproject.toml` addition (human-gated path, D-09): 
```toml
[project.scripts]
mnv = "mnv.cli:main"
```
The `[project.scripts]` form was verified working with this build backend (hatchling) in the scratch copy.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Classic Okapi idf `ln((N - df + 0.5)/(df + 0.5))`, which goes negative when df > N/2 | Non-negative variant `ln(1 + (N - df + 0.5)/(df + 0.5))` (Lucene-style) | Common practice for years [ASSUMED] | Matters to SRCH-001 only: with 4 chunks in the sample data, a term in 3 of 4 chunks would get a negative classic idf. Persisting `df` and `N` (not `idf`) leaves that choice to SRCH-001. |

**Deprecated/outdated:** nothing relevant in the standard library for this phase.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | The ING-002 reader will be `read_vtt(path)` (and `parse_vtt(text)`) in `src/mnv/ingest.py`, returning `Transcript` | Pattern 1 | Names or location differ. Plan must re-read `ingest.py` after the reader lands (D-01 already requires this). |
| A2 | `os.replace` is atomic and overwrites an existing destination on one filesystem | Don't Hand-Roll | Low. Well-known POSIX behaviour. Not re-fetched this session. |
| A3 | Lucene-style non-negative idf is common practice | State of the Art | None for this phase. SRCH-001 decides. |
| A4 | Unicode alphanumeric tokenization is preferable to ASCII for this organisation's transcripts (possibly non-English) | Tokenizer decision | If transcripts are English-only, ASCII would remove the interpreter coupling and lose nothing. Needs user confirmation (Open Question 2). |
| A5 | A fixed `index.json.tmp` name is safe because the CLI is single-process | Pitfall 2 | Two concurrent `mnv index` runs in one folder could collide. Not a stated use case. |
| A6 | incident-retro yields 1 chunk | Code Examples | Computed from a stub parser, not the real reader. Recompute at plan time. |

## Open Questions

1. **Duplicate meeting ids (`a.txt` and `a.vtt` in one folder)**
   - What we know: ING-003 defines meeting id as file name without extension, and D-04 reuses it. No source covers a clash.
   - What's unclear: whether to fail, suffix the id, or let both through.
   - Recommendation: fail with a message naming both files (exit 1, nothing written). Smallest behaviour, explicit, testable. Record in the plan as a Claude's-discretion choice.

2. **Unicode vs ASCII tokenizer (D-08 says "non-alphanumeric characters")**
   - What we know: D-08 does not say which alphabet. Unicode keeps non-English words searchable. ASCII is independent of the Python version's Unicode tables.
   - What's unclear: whether the transcripts are English only.
   - Recommendation: Unicode (`[^\W_]+`), as above, and flag it in the plan summary so the user can overrule. If overruled to ASCII, the change is the regex and the tokenizer name string only.

3. **Exit code for operational errors**
   - Recommendation: 1 for missing folder, empty folder, unreadable file and duplicate ids; argparse keeps 2 for usage errors. SRCH-001's "no match exits 0" is unrelated.

4. **Per-file chunk counts in the printed output?** Not required (D-06 asks for meeting and chunk totals). Do not add.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | `uv sync`, `uv run`, console script creation | ✓ | 0.13.8 | — |
| Python (project env) | Everything | ✓ | 3.12.16 via `uv run` (CI uses 3.11; keep code 3.11-compatible: no `Path.walk`, no `itertools.batched`) | — |
| pytest, ruff | Tests, lint | ✓ | 42 tests passed, ruff clean on the current branch [VERIFIED: `uv run pytest -q`, `uv run ruff check .`] | — |
| Network | Not needed | n/a | `uv run --offline` works from cache | — |
| ING-002 `.vtt` reader | `.vtt` files in the folder (D-01) | ✗ (not on this branch) | — | None. Execution reports `blocked`. No stub, no skip (D-01). |

**Missing dependencies with no fallback:** the ING-002 reader. Lane t3 has `.planning/phases/07-.../07-RESEARCH.md` and `07-VALIDATION.md` on `harness/20261205-204632-bb49e2/t3` and no `src/mnv/ingest.py` change yet (the t3 `ingest.py` listing is the base file) [VERIFIED: `git ls-tree` and `git log` on the t3 branch: latest commits are docs only].

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest `>=8` (installed 8.x via dev group) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options] testpaths = ["tests"]` [VERIFIED: pyproject.toml:18-19] |
| Quick run command | `uv run pytest tests/test_index.py tests/test_cli_index.py -q` |
| Full suite command | `uv run pytest` and `uv run ruff check .` (CI-001 runs both) |

### How to test the CLI without network
- Primary: call `main(argv)` in-process with `monkeypatch.chdir(tmp_path)` and `capsys` (fast, covers exit codes and printed counts). Use absolute input paths.
- One end-to-end test through the real console script: `Path(sys.executable).parent / "mnv"` run with `subprocess.run([...], cwd=tmp_path, env={**os.environ, "PYTHONHASHSEED": "1"}, capture_output=True, text=True)`. This proves the `[project.scripts]` entry works and doubles as the hash-seed determinism check (run twice with seeds 1 and 2, compare SHA-256 of `index/index.json`). `sys.executable`'s folder is the venv `bin` whether the run is `uv run pytest` or `.venv/bin/pytest`; under `uv run` it was also on `PATH` [VERIFIED: scratch run, `shutil.which('mnv')` returned the venv script].
- Entry-point wiring without a subprocess: `tomllib.load` of `pyproject.toml` and assert `data["project"]["scripts"] == {"mnv": "mnv.cli:main"}`.
- Do not assert on stderr text from `uv` itself ("Using CPython ...", "Installed ...") when running via `uv run mnv`; use the venv script instead.

### Phase Requirements to Test Map
| Req / ticket check | Behavior | Test Type | Automated Command | File Exists? |
|-----------|----------|-----------|-------------------|-------------|
| IDX-001 scenario | `mnv index data` saves `index/index.json`, prints `meetings: 3`, `chunks: <N>` (N recomputed with the real reader) | integration (real `data/`) | `uv run pytest tests/test_cli_index.py::test_index_sample_data -q` | ❌ Wave 0; blocked until ING-002 lands |
| Ticket: index exists, every transcript represented | `meetings` lists every `.txt`/`.vtt` file name; `num_meetings` equals file count; a zero-chunk transcript is still listed | unit (tmp folder) | `... tests/test_index.py::test_every_transcript_represented -q` | ❌ Wave 0 |
| Ticket: two builds byte-identical | Build twice into two folders, compare SHA-256 | unit | `... ::test_two_builds_are_byte_identical -q` | ❌ Wave 0 |
| Ticket: byte-identical across processes | Real script, `PYTHONHASHSEED` 1 vs 2, same SHA-256 | e2e subprocess | `... tests/test_cli_index.py::test_console_script_is_hashseed_independent -q` | ❌ Wave 0 |
| Ticket: shuffled input order gives same output | Monkeypatch `Path.iterdir` to yield reversed and shuffled; bytes equal baseline; pair `a-b.txt` < `a.txt` < `a.vtt` | unit | `... ::test_listing_order_does_not_change_output -q` | ❌ Wave 0 |
| Ticket: hand-computed stats | On the ASCII `Chunk` fixture: `total_length 12`, `num_chunks 3`, `total_length / num_chunks == 4.0`, df and lengths per table above, `DB_pool` splits | unit | `... ::test_statistics_match_hand_computation -q` | ❌ Wave 0 |
| D-08 | `tokenize` lowercases, splits on `_`, punctuation and `-`; Cyrillic word survives; `k1 == 1.5`, `b == 0.75` saved in `params` | unit | `... ::test_tokenizer_and_params -q` | ❌ Wave 0 |
| Ticket: rebuild over existing index equals fresh build | Build corpus X into folder P, then build the target corpus over P; bytes equal a fresh build of the target into Q. Use a different X so merging stale state would show | unit | `... ::test_rebuild_over_existing_equals_fresh -q` | ❌ Wave 0 |
| Atomic overwrite | After success the output folder lists exactly `["index.json"]`; if `os.replace` is monkeypatched to raise `OSError`, the old bytes are intact and the error is reported | unit | `... ::test_save_is_atomic -q` | ❌ Wave 0 |
| Failed rebuild keeps old index | Good build, then empty folder: exit 1, old bytes unchanged | CLI | `... tests/test_cli_index.py::test_failed_build_keeps_existing_index -q` | ❌ Wave 0 |
| Ticket: counts printed | stdout matches `meetings: (\d+)` and `chunks: (\d+)` equal to the saved `num_meetings` / `num_chunks` | CLI | `... ::test_prints_counts -q` | ❌ Wave 0 |
| Discretion: missing folder | `main(["index", str(tmp_path / "nope")])` returns 1, stderr names the folder, no traceback, no `index/` created | CLI | `... ::test_missing_folder_is_a_clear_error -q` | ❌ Wave 0 |
| Discretion: empty folder / no utterances | Returns 1 with a clear message, nothing written | CLI | `... ::test_empty_folder_is_a_clear_error -q` | ❌ Wave 0 |
| Discretion: duplicate stems | `a.txt` + `a.vtt` returns 1, message names both | CLI | `... ::test_duplicate_meeting_id_is_an_error -q` | ❌ Wave 0 |
| Discretion: bad UTF-8 file | Returns 1, names the file, no traceback | CLI | `... ::test_unreadable_file_is_a_clear_error -q` | ❌ Wave 0 |
| D-02 | Subfolder files ignored; `.TXT` ignored | unit | `... ::test_only_top_level_lowercase_suffixes -q` | ❌ Wave 0 |
| D-09 | `[project.scripts]` maps `mnv` to `mnv.cli:main`; usage error (no subcommand) exits 2 | unit | `... ::test_entry_point_declared -q` | ❌ Wave 0 |
| Saved data enough for SRCH-001 | Every chunk row has `meeting_id`, `speakers`, `start_seconds`, `text`, `length` | unit | `... ::test_chunk_rows_carry_citation_fields -q` | ❌ Wave 0 |

Tests must assert behaviour (bytes, counts, exit codes, printed text), not private helpers. Do not add production parameters or hooks only for tests (the `/test-audit` skill rule). `save_index(index, directory)` is a legitimate library parameter.

### Sampling Rate
- **Per task commit:** `uv run pytest tests/test_index.py tests/test_cli_index.py -q` plus `uv run ruff check .`
- **Per wave merge:** `uv run pytest` (suite ran in 0.05 s before this phase)
- **Phase gate:** full suite and ruff green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] Gate: ING-002 reader present on the branch (otherwise `blocked`)
- [ ] `tests/test_index.py`, `tests/test_cli_index.py`
- [ ] No framework install needed (pytest and ruff already in the dev group)
- [ ] The `pyproject.toml` `[project.scripts]` edit is a human-gated path: isolate it in one task so the harness can route it for approval

## Security Domain

`security_enforcement` is enabled (`.planning/config.json`: `"security_enforcement": true`, ASVS level 1, block on high) [VERIFIED: .planning/config.json].

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Local CLI, no accounts |
| V3 Session Management | no | No sessions |
| V4 Access Control | no | Reads the caller's own files |
| V5 Input Validation | yes | Validate the folder argument (exists, is a directory), accept only `.txt`/`.vtt` regular files, handle invalid UTF-8 as a clean error |
| V6 Cryptography | no | None used in product code. `hashlib.sha256` appears only in tests. |
| V12 Files and Resources | yes | Write only to the fixed `index/` folder via temp file plus `os.replace`; never execute or deserialize with `pickle`; JSON only |

### Known Threat Patterns for a local stdlib CLI

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Unsafe deserialization when SRCH-001 loads the index | Tampering / Elevation | JSON, never `pickle` |
| Path confusion (symlink named `x.txt` pointing elsewhere) | Information disclosure | Low: the user chose the folder and `is_file()` follows links by design. Accept; do not add scope. |
| Crash mid-write leaving a corrupt index | Denial of service (self) | Temp file + `os.replace` |
| Index copies transcript text in plaintext | Information disclosure | `/index/` is git-ignored [VERIFIED: .gitignore:6 `/index/`]. Keep it local; do not log transcript text on errors, only file names. |
| Very large input files | Denial of service | Local tool, user-chosen input. Accept. |

## Sources

### Primary (HIGH confidence)
- `openspec/changes/add-search-core/specs/index/spec.md` (IDX-001), `specs/ingest/spec.md` (ING-001..003), `specs/search/spec.md` (SRCH-001), `proposal.md`, `tasks.md` — read this session
- `src/mnv/ingest.py`, `src/mnv/chunking.py`, `pyproject.toml`, `.gitignore` — opened with Read this session; discrete values quoted above
- `.planning/phases/08-.../08-CONTEXT.md`, `.planning/REQUIREMENTS.md`, `.planning/STATE.md`, `.planning/config.json`, `CLAUDE.md`
- Prototype runs in the session scratchpad (outside the repo): format and hashing, shuffle, hash seeds, regex vs `isalnum` on CPython 3.12.16 and 3.15.2, `uv run` and `[project.scripts]` behaviour, `uv.lock` unchanged

### Secondary (MEDIUM confidence)
- `git show harness/20261205-204632-bb49e2/t3:.planning/phases/07-.../07-RESEARCH.md` — unmerged lane t3 proposal for the `.vtt` reader. Subject to change.

### Tertiary (LOW confidence)
- Python `os.replace` semantics and Lucene-style idf from training knowledge ([ASSUMED] A2, A3). The Python docs fetch did not reach the `os.replace` entry.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH. Stdlib only; no packages.
- Architecture and format: HIGH. Prototyped; determinism checks ran.
- `.vtt` reader interface: MEDIUM-LOW. Unmerged. Re-read once it lands.
- Pitfalls: HIGH. Most were reproduced.

**Research date:** 2026-12-06
**Valid until:** 2026-12-20 for the reader interface (lane t3 is moving); the rest is stable for 30 days.
