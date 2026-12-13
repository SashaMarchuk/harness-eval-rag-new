# Phase 36: Sources and the manifest - Research

**Researched:** 2026-12-13
**Domain:** Python CLI (argparse), strict YAML config loader extension, SQLite (WAL) manifest, recursive folder walk without symlinks, Google Drive v3 through an optional extra, offline fakes
**Confidence:** MEDIUM. In-repo facts were read this session, and stdlib behaviour was probed on CPython 3.11.18. Drive facts come from the 2.204.1 wheel source and the official docs. Schema, cache layout and output lines are design recommendations. Both Google packages are SUS. Superseded at planning: no human check is planned, because the owner approved both packages in the OpenSpec proposal (see "Package Legitimacy Audit").

<user_constraints>
## User Constraints

There is no CONTEXT.md. The decisions below come from the ticket, a person's answer (ticket #77 comment 7) and the classification step. The orchestrator passed them, and they are locked. They are copied verbatim.

### Locked Decisions
- Source file id: relative path for folder sources (POSIX separators), Drive file id for Drive sources, resolved absolute path for files added with `mnv add`. For `mnv add` the meeting id still comes from the file NAME by the SRC-004 id rule (`notes/Weekly Sync.txt` -> `weekly-sync`).
- `mnv add --source NAME` where NAME is configured in `sources`: one error line, exit code 1. Any other name (default `upload`) works.
- `mnv add` on an unaccepted suffix or a dot-prefixed name: one error line (SRC-002), exit 1.
- New config keys: `sources` (mapping keyed by source name, like `models`, so CFG-001 env overrides `MNV_SOURCES__<NAME>__PATH` work) and top-level `data_dir` (default `.mnv`). config.py currently rejects every top-level key except `models`; tests/test_config_docs.py enforces the README configuration table matches the loader, so the table must gain these keys.
- Relative paths resolve against the working directory (existing convention: index.py DEFAULT_INDEX_DIR = Path("index"), mnv.yaml looked up in cwd).
- Folder rename/move = new key (old row `removed`, keeps its id; new key gets a new id, clash suffix if needed). Only Drive ids survive renames.
- Readers (#76, phase 35) are NOT merged on main. Build on what main has. Accept `format` (source field) and `mnv add --format` and record/pass them through; do not validate against reader names that do not exist yet. The carried-over checks (configured format reaches the reader via sync; `mnv add --format` honored; one-line SRC-009 parse summary per file read) stay pending until #76 lands. AGENTS.md forbids skipping or weakening tests, so research how to represent pending checks honestly (e.g. not adding them now and tracking them, or strict xfail) and recommend one.
- Drive is tested with a fake client injected by the test; no network, and the base install and base tests must work without the gdrive extra installed (lazy import).
- Ticket acceptance checks (each must be testable): Drive fake (Doc in subfolder exported as text/plain, .vtt downloaded, both cached, only scope drive.readonly, list calls set supportsAllDrives and includeItemsFromAllDrives); folder with a.txt/README.md/.DS_Store/notes.pdf (a.txt new, others skipped; with suffixes [.txt,.md] README.md also new); sync twice (two new then two unchanged, two manifest rows, all columns); changed + removed with cache copy deleted; one unreadable file -> error line, others cached, exit 1; `mnv add "notes/Weekly Sync.txt"` -> row source upload, id weekly-sync; id clash across two sources -> `weekly-sync-` + first 8 hex of sha256("<source>\n<source file id>"); Drive rename same id -> no new row, id unchanged; add --source configured -> error exit 1; add unaccepted/dot file -> error line.

### Claude's Discretion
Everything the locked list leaves open. That covers the output line format, manifest table and column names, cache file names, suffix case, the source-name rule, errored-file rows, the module split and the test layout. This file recommends an answer for each. The answers of an earlier run (commits 1ba0437 and b92f62a on another branch) were checked again here. They are recommendations only, not decisions.

### Deferred Ideas (OUT OF SCOPE)
These two bullets are the researcher's reading of scope, not decisions from the ticket. The planner may question them.
- Parsing transcripts during sync, reader choice and the parse report (SRC-005 to SRC-009, ticket #76).
- Writing synced meetings into the DuckDB layer store or the BM25 index. SRC-001 to SRC-004 do not ask for it. The proposal non-goals also rule out a new store format and scheduled sync.
</user_constraints>

<phase_requirements>
## Phase Requirements

The full text is only in `openspec/changes/add-providers-and-readers/specs/sources/spec.md`. Read it there, not here.

| ID | Title | Research Support |
|----|-------|------------------|
| SRC-001 | Configured sources | Config extension, Folder walk, Drive (API facts, fake modules), README table |
| SRC-002 | Accepted files | Accepted-file rule, skipped lines, `mnv add` refusals |
| SRC-003 | Sync and the manifest | Manifest schema (WAL), sync algorithm, atomic cache writes, unreadable-file test |
| SRC-004 | Upload and meeting ids | Id rule and clash suffix, `mnv add`, Drive rename, folder move |
</phase_requirements>

## Summary

Phase 36 adds three things on top of `main`.
1. Two new top-level config keys, `data_dir` and `sources`, go into the strict loader in `src/mnv/config.py`.
2. A stdlib `sqlite3` manifest at `<data_dir>/manifest.sqlite` runs in WAL mode, next to a byte cache under `<data_dir>/cache/<source>/`.
3. Two commands are added: `mnv sync [--source NAME]` and `mnv add <file> [--source NAME] [--format READER]`.

Google Drive is an optional extra `gdrive` and is imported lazily. The base virtualenv has no `google*` package (checked: `ls .venv/lib/python3.12/site-packages | grep -i ^google` prints nothing). Tests fake the Google modules in `sys.modules`.

The config loader is the riskiest part, more than SQLite or Drive. Today it rejects every top-level key except `models`. It also rejects every `MNV_` override that is not `models.<role>[.<key>]`. Its credential logic sees only `models`. The new `credentials_env` field ends in `_env`, so CFG-003 reaches it too. The README table test computes its expected rows from the loader, so it must be extended in the same plan that adds the keys.

`mnv sync` in this phase **only copies bytes and records the manifest**. The readers do not exist on `main`. For the three carried-over reader checks, this research recommends **not writing tests that guess at #76**. Instead, test what #77 owns now: `format` is stored on the manifest row. Track the three checks as an explicit pending item that closes when #76 merges. Rationale is in "Pending #76 checks".

**Primary recommendation:** Build three new modules.
- `mnv/manifest.py`: schema, WAL, id rule and row updates.
- `mnv/sources.py`: accepted rule, folder walk, sync loop and add.
- `mnv/gdrive.py`: lazy Google imports, credentials, recursive list, export and download.

Extend `config.py` with a declarative source field schema, so the loader, the overrides and the README table test share one source of truth. Fake Drive by installing fake `google.*` and `googleapiclient.*` modules with `monkeypatch.setitem(sys.modules, ...)`.

## Project Constraints (from CLAUDE.md / AGENTS.md)

`CLAUDE.md` holds only `@AGENTS.md`. AGENTS.md was read this session:
- Commands: `uv sync`, `uv run pytest`, `uv run ruff check .`. Ruff `line-length = 100` (`pyproject.toml`).
- "Tests and CI never call a network model or download model weights." The default suite uses the `hash` embedder through the autouse fixture `offline_embedder` in `tests/conftest.py`.
- "Every change comes with tests. Never skip or weaken a test."
- "Do only what the ticket asks. Put extra ideas in a new ticket."
- "Never write a local user folder (`/Users/<name>/...`, `/home/<name>/...`) into a tracked file, plans included: write `~/...` instead." `tests/test_no_local_paths.py` scans every tracked file with `/(?:Users|home)/(?!<)[A-Za-z0-9._-]+/`. Tests that need an absolute path, such as the upload key and its clash hash, must compute it from `tmp_path` at run time.
- PRs and code comments are in English.
- PRC-001: a screenshot is needed only for UI paths. `UI_PATH_GLOBS` in `.github/scripts/check_pr_media.py:15-23` lists `"src/mnv/templates/**"`, `"src/mnv/static/**"`, `"src/mnv/web.py"`, `"src/mnv/web/**"`, `"**/*.html"`, `"**/*.css"` and `"**/*.js"` [VERIFIED: read this session]. This phase touches none of them, so no screenshot is needed.
- Requirement text lives only in `openspec/`. GSD never edits `openspec/`.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| `data_dir` and `sources` schema, env overrides, unknown keys, `credentials_env` redaction | Config (`mnv/config.py`) | README table and `tests/test_config_docs.py` | CFG-001 and CFG-003 live in the loader |
| Accepted rule, folder walk, sync loop, add | Domain (`mnv/sources.py`) | — | Filesystem and manifest orchestration, no network |
| Manifest schema, meeting id assignment, status | Storage (`mnv/manifest.py`, stdlib `sqlite3`) | — | "Unique across the service" becomes a DB constraint |
| Drive list, recurse, export, download | Integration (`mnv/gdrive.py`, lazy import) | — | Optional extra; the base install never imports Google |
| Argument parsing, output lines, exit codes, redaction | CLI (`mnv/cli.py`) | — | Reuses `_print_output` and `_command_error` |
| Parsing transcripts, DuckDB store, BM25 index | Out of scope | #76 and later milestones | Sync only caches bytes and writes the manifest |

## Standard Stack

### Core (no new base dependency)
| Library | Version | Purpose | Why |
|---------|---------|---------|-----|
| `sqlite3` (stdlib) | SQLite 3.53.1 on CPython 3.11.18 and 3.12.16 [VERIFIED: probe] | Manifest in WAL mode | The spec names SQLite; no new dependency |
| `os.scandir` (stdlib) | — | Recursive walk that never follows symlinks | It is the only walk API whose entries report `is_symlink()` (probe below) |
| `hashlib.sha256` (stdlib) | — | Content hash and clash suffix | The spec says SHA-256 |
| `pyyaml` | `"pyyaml==6.0.4",` (`pyproject.toml:16`) [VERIFIED: read] | Config | Existing loader |

### Optional extra `gdrive`
| Library | Latest on PyPI | Purpose |
|---------|----------------|---------|
| `google-api-python-client` [WARNING: flagged as suspicious — verify before using.] (planning: owner-approved in the OpenSpec proposal, no checkpoint; see Package Legitimacy Audit) | 2.204.1, uploaded 2026-12-10, `requires_python >=3.10`. Earlier: 2.203.0 (2026-12-03), 2.204.0 (2026-12-08) [CITED: PyPI JSON API] | `build("drive", "v3")`, `files().list / get_media / export_media` |
| `google-auth` [WARNING: flagged as suspicious — verify before using.] (planning: owner-approved in the OpenSpec proposal, no checkpoint; see Package Legitimacy Audit) | 2.63.5, uploaded 2026-12-10, `requires_python >=3.10`. Earlier: 2.63.3 (2026-12-04), 2.63.4 (2026-12-08) [CITED: PyPI JSON API] | Service-account and authorized-user credentials |

The package names come from the OpenSpec proposal: "the Google API client (`google-api-python-client`, `google-auth`) as an optional extra `gdrive`" [CITED: openspec/changes/add-providers-and-readers/proposal.md]. `google-api-python-client` 2.204.1 already requires `google-auth!=2.24.0,!=2.25.0,<3.0.0,>=1.32.0`, `google-auth-httplib2`, `httplib2`, `google-api-core` and `uritemplate` [CITED: PyPI requires_dist]. List both packages in the extra anyway, as the proposal says.

```toml
# pyproject.toml (new table)
[project.optional-dependencies]
gdrive = [
    "google-api-python-client==<pinned>",
    "google-auth==<pinned>",
]
```
```bash
uv lock                 # needs PyPI once; plan 36-05 Task 3 runs it, no human checkpoint
uv sync --locked        # CI does exactly this; it installs no extras
uv sync --extra gdrive  # local manual use only
```
- **Version choice** (research text said: the human checkpoint's call). **Superseded at planning:** there is no human checkpoint. The owner approved the two package names in the OpenSpec proposal (`proposal.md`, section "Impact"). The locked decision says to pin current versions, so plan 36-05 Task 3 pins `google-api-python-client==2.204.1` and `google-auth==2.63.5`, the wheels this research read. The seven-day option below (A15) is not adopted. No `exclude-newer` exists in `pyproject.toml` or `uv.lock` [VERIFIED: grep, no match]. A bare floor therefore locks the newest release, which is three days old today. One option is to pin `==` releases at least seven days old: 2.203.0 and 2.63.3. That is a supply-chain caution, not a requirement [ASSUMED].
- `uv.lock` must be regenerated with `uv lock`. Otherwise CI's `uv sync --locked` (`.github/workflows/ci.yml`, step "Sync dependencies") fails. #76 also edits `pyproject.toml` (`python-docx`) and `uv.lock`. If both are in flight, re-run `uv lock` after the merge; never hand-merge the lock.

## Package Legitimacy Audit

Seam: `gsd-tools query package-legitimacy check --ecosystem pypi google-api-python-client google-auth`, run this session.

| Package | Registry | Age (latest) | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|--------------|-----------|-------------|---------|-------------|
| google-api-python-client | PyPI | 2.204.1 published 2026-12-10 (3 days); monthly releases | seam: unknown | github.com/googleapis/google-api-python-client | [SUS] (`too-new`, `unknown-downloads`) | Flagged; no checkpoint: owner approval in the OpenSpec proposal replaces it (locked decision, plan 36-05) |
| google-auth | PyPI | 2.63.5 published 2026-12-10 (3 days) | seam: unknown | github.com/googleapis/google-cloud-python/tree/main/packages/google-auth | [SUS] (`too-new`, `unknown-downloads`) | Flagged; no checkpoint: same owner approval (plan 36-05) |

**Packages removed due to [SLOP] verdict:** none.
**Packages flagged as suspicious [SUS]:** `google-api-python-client` and `google-auth`. The signals are recency and a missing download count only. The names match the OpenSpec proposal and the official Google repositories. PyPI wheels have no postinstall hook. CI never installs the extra.

**Planning resolution (2026-12-13): owner approval in the OpenSpec proposal replaces the human checkpoint.** The `[SUS]` verdicts above stay as the seam reported them. The owner chose both packages in `openspec/changes/add-providers-and-readers/proposal.md` (section "Impact"), so the locked decision removes the `checkpoint:human-verify`; the plans run unattended. That approval covers the package names only. The versions follow the locked "pin current versions": plan 36-05 Task 3 pins `google-api-python-client==2.204.1` and `google-auth==2.63.5` and runs `uv lock`. Threat `T-36-SC` in plan 36-05 records the remaining controls: exact pins, lock regenerated by `uv lock`, no extras in CI and lazy imports. Every other mention of a human checkpoint in this file is superseded by this note.

## Architecture Patterns

### System Architecture Diagram

```
 mnv sync [--source N]                                  mnv add FILE [--source N] [--format R]
        |                                                            |
        v                                                            v
 load_config(): data_dir, sources{name: SourceConfig}         load_config()
        |  no sources / unknown --source -> one error, exit 1        |  N in config.sources -> one error, exit 1
        v                                                            |  dot-name or suffix not in default list -> one error, exit 1
 for each selected source, in name order:                            v
   LIST entries                                               one entry: key = str(Path(FILE).resolve())
     folder: os.scandir recursion, symlinks -> skipped               |
     gdrive: lazy import -> credentials(drive.readonly)             |
             -> files.list(q, fields, pageToken,                     |
                supportsAllDrives, includeItemsFromAllDrives)        |
                recurse into subfolders                              |
   listing incomplete (any error, incompleteSearch)?                 |
     -> error line(s), exit 1, removal pass DISABLED for the source  |
        |                                                            |
        v                                                            v
   per entry: accepted? --no--> "skipped" line (no row)
        | yes
        v
   FETCH bytes (read_bytes / get_media / export_media text/plain) --fail--> "error" line, exit 1, continue
        |
        v
   BEGIN IMMEDIATE: row exists, not removed, same sha256? -> "unchanged"
        | else
        v
   atomic write cache/<source>/<name>; upsert row; new key -> assign meeting id
   (slug; taken -> slug-<8 hex of sha256("<source>\n<key>")>) -> "new" | "changed"; COMMIT
        |
        v
   removal pass (only when the listing was complete; only origin='sync' rows of this source):
     rows not listed or listed-but-skipped -> status removed, delete cache copy -> "removed"
        |
        v
   exit code: 1 if any error line, else 0
```

### Recommended Project Structure
```
src/mnv/
├── config.py      # + DATA_DIR_DEFAULT, source field schema, SourceConfig, Config.data_dir / Config.sources
├── manifest.py    # NEW: open_manifest() (WAL), schema, meeting_slug(), clash ids, row upserts, mark_removed
├── sources.py     # NEW: DEFAULT_SUFFIXES, accepted(), walk_folder(), sync(), add_file(), line format
├── gdrive.py      # NEW: SCOPES, lazy imports, open_drive(), list_tree(), fetch()
└── cli.py         # + "sync" and "add" subcommands and dispatch
tests/
├── test_sources_config.py  # NEW: SRC-001 config keys, overrides, unknown keys, credentials_env
├── test_manifest.py        # NEW: WAL, columns, id rule, clash, uniqueness
├── test_cli_sync.py        # NEW: SRC-002/SRC-003 scenarios through main()
├── test_cli_add.py         # NEW: SRC-004 upload, configured-source refusal, SRC-002 refusals, format recorded
├── test_gdrive.py          # NEW: SRC-001 Drive scenario, Drive rename, extra missing; fake Google modules
├── test_config_docs.py     # EXTEND: README table covers data_dir and sources.*
└── test_console_script.py  # EXTEND: optional-dependencies == {"gdrive": [...]}
```
`test_sources_config.py` may instead extend `tests/test_config.py`. One file per concern keeps the run fast.

### Config extension (the riskiest part)

What exists today [VERIFIED: src/mnv/config.py, read this session]:
- Lines 276-282:
  ```python
  def _file_models(document: dict, secrets: set[str]) -> dict:
      for name in document:
          if name != "models":
              key = _key_path("", name, secrets)
              raise ConfigError(f"unknown key {key}")
      if "models" not in document:
          return {"embed": {"type": ROLE_DEFAULTS["embed"]}}
  ```
  Every top-level key except `models` is an error. A file holding only `sources` must still get the default models from line 282.
- Lines 425-433, in `_apply_overrides`:
  ```python
  normalized_name = name.lower()
  parts = normalized_name[4:].split("__")
  ...
  if len(parts) not in (2, 3) or parts[0] != "models" or parts[1] not in ROLE_DEFAULTS:
      raise ConfigError(f"unknown key {path}")
  ```
  `MNV_DATA_DIR` has one part (`["data_dir"]`), and `MNV_SOURCES__TEAM__PATH` has a non-`models` head. Both fail today. The names are lower-cased before matching, so **source names must be lower-case** to be reachable by an override.
- Lines 441-442: `if not description.scalar:` / `raise ConfigError(f"{path} does not accept a scalar override")`. Line 110, `"argv": Field(_argv, required=True, scalar=False),`, is the precedent for list fields. `suffixes` and `folder_ids` follow it.
- Lines 62-67:
  ```python
  class Field:
      accepts: Callable[[Any], bool]
      default: str | int | None = None
      required: bool = False
      scalar: bool = True
  ```
  The `default` type must widen to hold the suffix tuple.
- Lines 307-320, `_declared_credentials(models: dict)`, iterate `for role in ROLE_DEFAULTS:` and collect `key.endswith("_env")` values. Lines 344-355, `_resolve_credentials`, parse only `MNV_` names whose `parts[0] == "models"` (line 350). Both see only `models`.
- Lines 493-496: every environment name starting with `MNV_`, except `MNV_CONFIG` and `MNV_EMBEDDER`, is an override.
- Line 504, `return Config(roles, credentials, diagnostic_names)`, is the only `Config(` call in `src/` and `tests/` [VERIFIED: grep]. New dataclass fields with defaults are safe.
- Lines 149-153: `Config` is `@dataclass(frozen=True)` with `models`, `credential_names` and `diagnostic_credential_names`.

Recommended schema. The shape is locked (a mapping keyed by name, top-level `data_dir`). The field names come from SRC-001. Validation rules are [ASSUMED].

| Key | Rule | Default | Scalar override |
|-----|------|---------|-----------------|
| `data_dir` | non-empty string, relative to cwd | `.mnv` | yes, `MNV_DATA_DIR` |
| `sources` | mapping `name -> mapping` | no sources | no (mapping) |
| `sources.<name>.type` | `folder` or `gdrive` | Required | yes |
| `sources.<name>.path` (`folder`) | non-empty string, relative to cwd | Required | yes |
| `sources.<name>.folder_ids` (`gdrive`) | non-empty list of `[A-Za-z0-9_-]+` | Required | no (list) |
| `sources.<name>.credentials_env` (`gdrive`) | env name, same `_ENV_NAME` regex as line 22 | Required | yes |
| `sources.<name>.format` | non-empty string, not checked against reader names | Optional | yes |
| `sources.<name>.suffixes` | non-empty list of strings starting with `.` | `[.txt, .vtt, .srt, .json, .docx]` | no (list) |

- **Source name rule:** recommend `[a-z0-9]+(?:[-_][a-z0-9]+)*`. It is lower-case because of line 425 and has no `__` because of the split on line 426. It has no `/`, `.` or `..`, because the name becomes a directory under `cache/`. Apply the same rule to `mnv add --source`. Shells cannot `export` a name with `-`, but `env 'MNV_SOURCES__MY-NOTES__PATH=x' mnv sync` works. A README note can suggest `_` [ASSUMED].
- **Unknown keys:** route every unknown name through `_key_path` so the error names the key and stays redacted, for example `unknown key sources.team.pth`. A field of the other type (`path` on a `gdrive` source) is an unknown key, as `_file_models` does per provider (lines 294-303).
- **Overrides for an undeclared source:** follow the models precedent. `tests/test_config.py::test_model_override_without_declared_provider` (lines 6-12) lets `MNV_MODELS__SUMMARIZE__MODEL` create options. Completeness (type plus required fields) is then checked separately. Recommend a `Config.validate_sources()`, called by `mnv sync` and by `mnv config check`. Load-time checks stay for keys and value shapes.
- **`credentials_env` is a credential (CFG-003).** CFG-003 says "Secrets SHALL be read only from environment variables named in configuration fields ending in `_env`" and "A secret value SHALL NOT be written to any output". Include `sources.*.credentials_env` in `_declared_credentials` and in the `_resolve_credentials` metadata parse. Then (a) a variable named `MNV_DRIVE_KEY` is not misread as an override, and (b) the key-file path is redacted by `_print_output`. A path can also reveal a user name. Mirror `test_superseded_credential_reference_releases_scalar_override` (`tests/test_config.py:116-135`, parametrized `"reference"` / `"role"`) for sources. Whether a path counts as a "secret value" is a reading of CFG-003 [ASSUMED]; the redacting reading is the safe one.
- **`mnv config check` output stays five role lines.** `tests/test_cli_config.py::test_config_check_defaults` asserts exactly `"embed: model2vec"`, `"summarize: off"`, `"answer: off"`, `"judge: off"`, `"classify: off"` [VERIFIED: read]. It may also run `validate_sources()` and fail with one line naming a missing key.

### README table (CFG-001 "One reference table")

`tests/test_config_docs.py::test_readme_configuration_table_matches_loader` [VERIFIED: read]:
- It builds `expected` only from `models`.
- It parses the rows after the `## Configuration` heading as `path, scope, provider, default`.
- It expands `scope` through `scopes = {"All": ..., "Chat": ..., "Embed": ...}`. With `scope == "—"` it keeps the literal path: `paths = [...] if scope != "—" else [path]`.
- It asserts `documented == expected`.

Recommended rows (Roles column `—`, Provider column = source type or `Any`):

| Key | Roles | Provider | Default or presence |
| --- | --- | --- | --- |
| `data_dir` | — | Any | `.mnv` |
| `sources` | — | Any | No sources |
| `sources.<name>.type` | — | Any | Required |
| `sources.<name>.path` | — | `folder` | Required |
| `sources.<name>.folder_ids` | — | `gdrive` | Required |
| `sources.<name>.credentials_env` | — | `gdrive` | Required |
| `sources.<name>.format` | — | Any | Optional |
| `sources.<name>.suffixes` | — | Any | `[.txt, .vtt, .srt, .json, .docx]` |

Extend the test so the source part of `expected` comes from the new public schema constants: common fields, per-type fields, types and the `data_dir` default. Do not use a copied literal list; the test-audit skill rejects copied inventories. Add a short README paragraph:
- `<name>` uses lower-case letters, digits, and single `-` or `_`.
- Relative `data_dir` and `path` are relative to the working directory.
- `credentials_env` names a variable that holds the path of a service-account or authorized-user JSON file.
- Install the extra with `uv sync --extra gdrive`.

### Accepted files and folder walk (SRC-001, SRC-002)

Probe (CPython 3.11.18; tree `a.txt`, `sub/b.txt`, `.hidden/h.txt`, `linkdir -> ../outside`, `linkfile.txt -> ../outside/o.txt`) [VERIFIED: probe this session]:
```
os.walk  ['.hidden/h.txt', 'a.txt', 'linkfile.txt', 'sub/b.txt']   # symlinked FILE still yielded
rglob    ['.hidden/h.txt', 'a.txt', 'linkfile.txt', 'sub/b.txt']   # same
scandir  [('file', '.hidden/h.txt'), ('file', 'a.txt'), ('symlink', 'linkdir'),
          ('symlink', 'linkfile.txt'), ('file', 'sub/b.txt')]
```
`os.walk(followlinks=False)` and `Path.rglob` do not descend into a linked directory, but they still yield a linked **file**. Use `os.scandir` recursion. Check `entry.is_symlink()` first, then `is_dir(follow_symlinks=False)`, then `is_file(follow_symlinks=False)`. Anything else (FIFO, socket, device) is `skipped`.

Accepted rule (recommendation):
- `accepted(name, suffixes)` is true when `not name.startswith(".")` and `PurePosixPath(name).suffix in suffixes`.
- Probe: `Path("MEETING.TXT").suffix` is `.TXT`, `Path("a.tar.txt").suffix` is `.txt`, and `Path(".txt").suffix` and `Path("noext").suffix` are `''`.
- **Suffix case:** recommend an exact, case-sensitive match. It matches the scenario literally and the earlier repo decision in `.planning/STATE.md:40` ("`.txt` suffix case-sensitive"). `MEETING.TXT` is then skipped unless `suffixes` lists `.TXT`. This is an open question for the owner [ASSUMED].
- **Dot-directories** (`.git`, `.mnv`): do not enter them. Print one `skipped` line for the directory.
- **Symlinks:** print `skipped`. SRC-002 says other files "SHALL be skipped by sync with the line `skipped`".
- **`data_dir` inside a folder source:** the default `.mnv` is already skipped as a dot-directory. For a non-dot `data_dir`, compare resolved paths and skip that subtree.
- The source file id is the POSIX relative path (`"/".join(parts)`) on every OS (locked).

### Manifest (SRC-003, SRC-004)

SQLite facts:
- WAL persistence across reopen is shown by the probe below. "WAL does not work over a network filesystem" comes from sqlite.org/wal.html as quoted by the earlier run; it was not re-fetched this session [ASSUMED].
- Probe [VERIFIED: CPython 3.11.18]: `PRAGMA journal_mode=WAL` returns `('wal',)`, and after reopening `PRAGMA journal_mode` returns `('wal',)`.
- `sqlite3.connect(db, autocommit=True)` raises `'autocommit' is an invalid keyword argument for Connection()` on 3.11. **Do not use `autocommit=`.** CI runs Python 3.11 (`ci.yml`: `python-version: "3.11"`).

Recommended schema. The column meanings come from the SRC-003 "Manifest columns" scenario; names and extras are [ASSUMED]:
```sql
CREATE TABLE IF NOT EXISTS files (
    source          TEXT NOT NULL,
    source_file_id  TEXT NOT NULL,   -- relative POSIX path | Drive file id | resolved absolute path (add)
    name            TEXT NOT NULL,   -- file name as the source reports it (Drive: current name)
    modified_time   TEXT,            -- UTC ISO 8601
    size            INTEGER NOT NULL,-- byte length of the cached content (Drive size of a Doc is not the export size)
    sha256          TEXT NOT NULL,   -- of the cached bytes (Docs: the text/plain export)
    first_sync      TEXT NOT NULL,   -- UTC ISO 8601
    last_sync       TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('new','changed','unchanged','removed','error')),
    meeting_id      TEXT NOT NULL UNIQUE,
    origin          TEXT NOT NULL CHECK (origin IN ('sync','add')),
    format          TEXT,            -- source `format` or `mnv add --format`; NULL = auto (for #76)
    cache_path      TEXT,            -- relative to data_dir; NULL once removed
    created_time    TEXT,            -- Drive createdTime (UTC), SRC-008 date fallback for #76; optional
    PRIMARY KEY (source, source_file_id)
);
```
- `meeting_id UNIQUE` turns "Ids SHALL be unique across the whole service" into a constraint. Removed rows keep their id, so an id is never reused and old citations never point at another meeting.
- `origin`: the removal pass reads only `origin = 'sync'` rows. Suppose someone configures a source named `upload` after `mnv add`. Then sync must not mark the added rows `removed` or delete their cache copies.
- `format` is where the locked "record/pass them through" becomes observable today. See "Pending #76 checks".
- `cache_path` is stored because a Drive rename can change the suffix (`a.vtt` -> `a.srt`, same id). Then the old cache copy must be deleted.
- **Unchanged rows still refresh metadata.** On `unchanged`, update `name`, `modified_time`, `last_sync`, `status` and `format`. If the source `format` changes while the bytes stay the same, the row then shows the new value. Without this, the "format recorded" test passes while #76 later reads a stale value.
- Connection: `sqlite3.connect(path, timeout=30, isolation_level=None)`. Run `PRAGMA journal_mode=WAL` once and fail if it does not return `wal`. Then use explicit `BEGIN IMMEDIATE` ... `COMMIT` **per file**. IMMEDIATE takes the write lock before the id lookup, so two concurrent runs cannot pick the same id. A failing file never rolls back the others. Wrap the connection in `contextlib.closing`; `with conn:` alone does not close it.
- `PRAGMA user_version = 1` leaves room for later migrations [ASSUMED].

### Meeting ids (SRC-004)

Rule from the scenario: "the name without suffix, lower-cased, each run of characters other than letters, digits and `-` replaced by `-`, trimmed of `-` (an empty result gives `meeting`)".
```python
def meeting_slug(name: str, *, strip_suffix: bool = True) -> str:
    stem = PurePosixPath(name).stem if strip_suffix else name
    stem = unicodedata.normalize("NFC", stem).lower()
    slug = re.sub(r"(?:[^\w-]|_)+", "-", stem).strip("-")
    return slug or "meeting"

def clash_hex(source: str, source_file_id: str) -> str:
    return hashlib.sha256(f"{source}\n{source_file_id}".encode("utf-8")).hexdigest()
```
Probe on CPython 3.11.18 [VERIFIED]:
- `'Weekly Sync.txt' -> weekly-sync`, `'Нарада.txt' -> нарада`, and NFD `'Зустріч й.txt' -> зустріч-й`.
- `'___.txt' -> meeting` and `'a__b--c.txt' -> a-b--c`: the `__` run becomes one `-`, and the existing `--` is kept because `-` is allowed.
- A Doc `'Q3 plan v2.1'` gives `q3-plan-v2-1` with `strip_suffix=False` and `q3-plan-v2` with stripping.
- `"weekly-sync-" + clash_hex("b", "Weekly Sync.txt")[:8]` gives `weekly-sync-57ea6b9d`.

Notes:
- `\w` keeps Unicode letters and digits, and `_` is treated as a separator. NFC first, because macOS can return decomposed names whose combining marks are not `\w`. Without NFC, NFD `й` gives `и-` [ASSUMED design choice].
- **Google Docs have no file suffix.** Call with `strip_suffix=False` for MIME `application/vnd.google-apps.document`.
- Assignment happens inside `BEGIN IMMEDIATE`:
  - If a row for `(source, key)` exists, keep its `meeting_id`, even when `name` changed (Drive rename).
  - Else use `slug`. If that is taken by any row, including a removed one, use `slug-<8 hex>`. If that is also taken, use 16 hex, then all 64 hex. That is deterministic and rare [ASSUMED].
- **Folder move under the locked rule:** moving `a/Weekly Sync.txt` to `b/Weekly Sync.txt` creates the new key while the old row still holds `weekly-sync`. The new key therefore gets `weekly-sync-<8 hex of sha256("team\nb/Weekly Sync.txt")>`, and the old row becomes `removed` with its id. Add a test for exactly this.
- A removed key that reappears keeps its meeting id and `first_sync`, prints `new` and sets status `new` [ASSUMED].
- Clash test for `mnv add`: the key is `str(Path(file).resolve())`. Build the expected hash from the same resolved `tmp_path` value at run time. On macOS `tmp_path` resolves under `/private/var/...`.

### Sync algorithm per source

1. **List.** Folder: a missing root, a non-directory root or `PermissionError` on the root gives one source error line. Drive: a missing extra, an unset credentials variable, a credentials load failure, `HttpError` or `GoogleAuthError` gives one source error line. Exit code 1, nothing marked `removed`; continue with the next source. A failure on a subfolder or a Drive page, or `incompleteSearch: true`, prints an error line. The listed files are still processed, but the **removal pass is skipped** for that source.
2. **Each entry, in sorted key order.** Not accepted gives `skipped`. Fetch the bytes; failure gives `error` and exit 1, then continue. Hash and compare, write the cache, commit the row, then print `new`, `changed` or `unchanged`.
3. **Removal pass** (complete listing only). An `origin='sync'` row of this source that is not removed becomes `removed` when its key is absent or listed-but-skipped. A file that is no longer accepted, after `suffixes` changed, is gone from the source's accepted set. An errored key **is** protected, because the file still exists. Delete the cache copy, set `cache_path` NULL, print `removed`.
4. **Errored rows.** An errored new key gets no row, because there is no SHA-256 and no cache copy. An errored existing row gets status `error` and keeps its SHA-256, cache copy and id [ASSUMED].
5. **No sources configured:** recommend one error line and exit 1, since the user most likely forgot the config [ASSUMED]. An unknown `--source NAME` gives one error line and exit 1.
6. Sources run in name order. In the clash scenario, "the second later than the first" is decided by the test running `--source a` and then `--source b`.

**Cache file name:** recommend `<data_dir>/cache/<source>/<first 16 hex of sha256(source_file_id)><suffix>`, with suffix `.txt` for exported Docs [ASSUMED]. Reasons:
- Drive names are not unique in a folder and are untrusted (path traversal).
- Upload ids are absolute paths.
- `A.txt` and `a.txt` collide on case-insensitive filesystems.

Keep the original suffix, because #76 picks `.docx` by suffix. The original name stays in the manifest (`name`), because SRC-008 takes a date from the file name.

**Atomic write:** follow the precedent in `src/mnv/index.py:118-126` [VERIFIED: read]:
```python
with NamedTemporaryFile(dir=directory, prefix=f".{INDEX_FILE}.", delete=False) as staged:
    temp = Path(staged.name)
    staged.write(contents)
os.replace(temp, target)
```
It removes `temp` in `finally` on failure. The dot prefix keeps a stray temp file out of any folder-source walk.

### Output lines

Existing conventions [VERIFIED: src/mnv/cli.py, read]:
- `_command_error` (lines 86-88) prints `print(f"mnv: error: {_diagnostic(message, secrets)}", file=sys.stderr)` and returns 1.
- `_print_output(secrets, *lines)` (lines 91-110) masks any line that holds a credential value. Use it for every sync and add line.
- Line 183: `except (ConfigError, IndexBuildError, SearchError, StoreError, EvalError, duckdb.Error, OSError) as exc:`. Add a new `SourceError` and `sqlite3.Error` here.
- `ingest` prints `f"{meeting_id}: unchanged"` (`src/mnv/store.py:274`).

The spec fixes only the status words. Recommend one line per file on stdout, tab-separated, status first [ASSUMED]:
`<status>\t<source>\t<label>[\t<meeting id or reason>]`
- Examples: `new\tteam\tsub/Weekly Sync.txt\tweekly-sync`, `skipped\tteam\tnotes.pdf`, `error\tteam\tb.txt\tpermission denied`.
- The label is the source file id for folder and upload, and the file name for Drive, because Drive ids are not readable.
- Pass every field through `strip_control_chars` (`src/mnv/search.py:107-109`; `CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")` at line 20) [VERIFIED: read]. A file name with a newline must not split or forge a line.
- `line.split("\t")[0]` makes each scenario trivial to assert.
- `mnv add` refusals and failures use `_command_error`: one `mnv: error:` line on stderr and exit 1 (locked).

### `mnv add`
- `--source` defaults to `upload`. It must pass the source-name rule and **must not** be a key in `config.sources` (locked: one error line, exit 1).
- FILE must exist and be a regular file. It is not a symlink, the same rule as the folder walk [ASSUMED]. Its name must pass `accepted(name, DEFAULT_SUFFIXES)`. Otherwise: one error line, exit 1 (locked).
- Key `str(Path(FILE).resolve())`, meeting id from the file name (locked), `origin='add'`, `format` = the `--format` value or NULL.
- Adding the same unchanged file again prints `unchanged` with the same id. After its bytes change it prints `changed` with the same id.
- `--format`: a non-empty string, stored only; it is not checked against reader names (locked).

### Pending #76 checks (recommendation)

The three carried-over checks are:
1. A configured source `format` reaches the reader through sync.
2. `mnv add --format` is honoured.
3. One SRC-009 summary line is printed per file read.

All three assert behaviour of code that does not exist on `main`: reader names, a reader entry point and a summary line shape. The current #76 branch of this run has only `35-CLASSIFY.md` [VERIFIED: `git log main..harness/20261213-141554-861d36/t76`]. Its classification says "Source-configured format, `mnv add --format`, one-line sync/add summary | out of scope here: ticket #77 ... #76 checks selection and report formatting through the reader interface".

**Recommendation: do not add strict-xfail tests. Test now what #77 owns, and track the three checks as an explicit pending item.**
- **Why not strict xfail.** Any xfail test must guess reader names and the summary shape. `strict=True` only catches an unexpected *pass*. If #76 chooses other names, the test keeps failing "as expected" forever, and the check looks covered when it is not. That is less honest than an open item. A test-only hook (`sources.READER = None`) to make the call observable would be a test-only production seam, which the project's test-audit rules reject. AGENTS.md "never skip or weaken a test" is not broken by not writing a test that cannot pass.
- **What to test now** (the observable part #77 owns):
  - A folder source with `format: webvtt` gives manifest rows with `format = 'webvtt'`.
  - `mnv add f.txt --format srt` gives a row with `format = 'srt'`.
  - Without either, `format IS NULL`.
  - The value is not validated: any non-empty string is accepted, and an empty string is a config or usage error.
  - The cache keeps the original suffix and the manifest keeps `name` and `created_time`. Together with `format`, these are what a reader needs.
- **How to track it:**
  - The phase VERIFICATION.md lists the three checks as "pending: blocked by #76 (SRC-005, SRC-009)", not as passed.
  - STATE.md "Deferred Items" gets one row: category `pending_checks`, status `blocked by #76`.
  - The planner asks the orchestrator to leave a ticket comment, or open a follow-up ticket, saying the integration that wires readers into `sync`/`add` must add these three tests.
  - The PR description says so too.

If a person still wants in-repo markers, the less bad form is `@pytest.mark.xfail(strict=True, raises=ModuleNotFoundError, reason=...)` around an import of the future reader module inside the test body. Then any other failure is reported as a real failure. It still guesses a module name, so it is not recommended.

### Drive (SRC-001, SRC-004 rename)

Verified against the `google-api-python-client` 2.204.1 wheel (bundled `drive.v3.json`, revision `20261123`) and `google-auth` 2.63.5 [VERIFIED: wheel source read this session; line numbers are for those versions]:
- `files.list` parameters: `corpora, corpus, driveId, includeItemsFromAllDrives, includeLabels, includePermissionsForView, includeTeamDriveItems, orderBy, pageSize, pageToken, q, spaces, supportsAllDrives, supportsTeamDrives, teamDriveId`.
- `files.get` (`supportsMediaDownload: true`) parameters: `acknowledgeAbuse, fileId, includeLabels, includePermissionsForView, supportsAllDrives, supportsTeamDrives`.
- `files.export` (`supportsMediaDownload: true`) parameters: `fileId, mimeType`. **There is no `supportsAllDrives` on export.**
- Global parameters include `fields` and `alt`. The scope list contains `https://www.googleapis.com/auth/drive.readonly`.
- `googleapiclient/discovery.py:1117`: `raise TypeError("Got an unexpected keyword argument {}".format(name))`. Passing `supportsAllDrives` to `export_media` therefore fails at run time, and **the fake must reject unknown kwargs too**.
- `discovery.py:1186-1187`: `if methodName.endswith("_media"):` / `model = MediaModel()`. `model.py:346-347`: `def deserialize(self, content): return content`. So `files().get_media(...).execute()` and `files().export_media(...).execute()` return raw bytes.
- `discovery.py:286-291`: `if static_discovery is None: if discoveryServiceUrl is None: static_discovery = True`. So `build("drive", "v3", credentials=...)` uses the bundled document and needs no discovery fetch.
- `googleapiclient/errors.py:35`: `class HttpError(Error):`.
- `google/auth/exceptions.py`: `class GoogleAuthError(Exception)` (line 18), with `TransportError` (31), `RefreshError` (35) and `DefaultCredentialsError` (44) as subclasses.
- `google/oauth2/service_account.py:305-320`: `def from_service_account_file(cls, filename, **kwargs):` ends in `return cls._from_signer_and_info(signer, info, **kwargs)`, so `scopes=` reaches the constructor.
- `google/oauth2/credentials.py:526`: `def from_authorized_user_file(cls, filename, scopes=None):`.
- `google/auth/_default.py:68`: "The {} method is deprecated because of a potential security risk." This is why the generic `load_credentials_from_file` is avoided.

From the `File` and `FileList` schemas in the same `drive.v3.json` [VERIFIED: wheel]:
- `FileList` properties: `files`, `incompleteSearch`, `kind`, `nextPageToken`.
- `File.name`: "This isn't necessarily unique within a folder."
- `File.size`: "Size in bytes of blobs and Google Workspace editor files. Won't be populated for files that have no size, like shortcuts and folders."
- `File.sha256Checksum`: "only populated for files with content stored in Google Drive; it's not populated for Docs Editors or shortcut files".
- `File.modifiedTime` and `File.createdTime` are RFC 3339 date-times.

From the official docs:
- "If not present or set to false, then shared drive items are not returned" (`includeItemsFromAllDrives`). `corpora` defaults to `user`, which "Queries files that the user has accessed, including both shared drive and My Drive files" [CITED: developers.google.com/workspace/drive/api/guides/enable-shareddrives].
- files.export: "the exported content is limited to 10 MB", and `drive.readonly` is one of the authorized scopes [CITED: developers.google.com/workspace/drive/api/reference/rest/v3/files/export].
- MIME types: Docs `application/vnd.google-apps.document`, folder `application/vnd.google-apps.folder`, shortcut `application/vnd.google-apps.shortcut` [CITED: developers.google.com/workspace/drive/api/guides/mime-types].

Prescriptive choices:
- **Scope:** `SCOPES = ("https://www.googleapis.com/auth/drive.readonly",)` as a single constant.
- **Credentials:** read the JSON `type` field yourself.
  - `"service_account"` -> `service_account.Credentials.from_service_account_file(path, scopes=SCOPES)`.
  - `"authorized_user"` -> `credentials.Credentials.from_authorized_user_file(path, scopes=SCOPES)`.
  - Anything else, an unreadable file or bad JSON is a source error. Never print the path; it is redacted as a credential value anyway.
- **List:** `files().list(q=f"'{folder_id}' in parents and trashed = false", fields="nextPageToken, incompleteSearch, files(id, name, mimeType, modifiedTime, createdTime, size)", pageSize=1000, pageToken=token, supportsAllDrives=True, includeItemsFromAllDrives=True)`. Loop until there is no `nextPageToken`.
  - **Do not pass `corpora`.** The default `user` covers My Drive and shared-drive items the account can access. The docs prefer `user` or `drive` over `allDrives` for efficiency. Whether `'<shared drive root id>' in parents` works under `corpora=user` was not tested against the live API [ASSUMED]; a manual check with the extra installed confirms it.
- **Recursion:** for folders (`application/vnd.google-apps.folder`), list children recursively. Track visited folder ids against cycles from multiple parents. Deduplicate files by id. Source file id = Drive id. The label is the path of names for display only.
- **Fetch:**
  - Docs (`application/vnd.google-apps.document`): `export_media(fileId=id, mimeType="text/plain").execute()`, cached with `.txt`, accepted by MIME type, never by suffix.
  - Non-Google files: `get_media(fileId=id, supportsAllDrives=True).execute()`, accepted by the suffix rule on `name`.
  - Shortcuts (`application/vnd.google-apps.shortcut`) are `skipped`; they are the Drive analogue of symlinks. So is every other `vnd.google-apps.*` type.
- **Do not use `MediaIoBaseDownload`.** `execute()` on a `_media` method already returns the bytes (verified above). Transcripts are small, and exports are capped at 10 MB. The chunked downloader would only make the fake harder.
- **Change detection:** always download and hash. `sha256Checksum` is not populated for Docs (schema quote above). A metadata shortcut is an optimisation the spec does not ask for.
- **Failures:** per-file `HttpError`, `GoogleAuthError` or `OSError` -> `error` line. List or auth failures -> source error. `ImportError` -> `source <name> needs the gdrive extra (uv sync --extra gdrive)`.
- **Lazy import:** all `google*` imports live inside `gdrive.py` functions. `mnv.cli` and `mnv.sources` may import `mnv.gdrive` at top level. Test that importing `mnv.cli` loads no `google`, `googleapiclient` or `httplib2` module (check `sys.modules` in a subprocess).
- **Folder ids** are interpolated into `q`. Validate them at config load against `[A-Za-z0-9_-]+` (injection guard). Child ids come from the API.
- Google Docs `text/plain` exports usually start with a UTF-8 BOM [ASSUMED]. Cache the bytes as they are; SRC-007 (#76) reads BOMs.

**Fake seam: `sys.modules` fakes.** The locked text says "a fake client injected by the test". SRC-001 says "whose client the test replaces with a fake". Recommend replacing the Google client library itself:
- Use `monkeypatch.setitem(sys.modules, name, fake_module)` for `google`, `google.oauth2`, `google.oauth2.service_account`, `google.oauth2.credentials`, `google.auth`, `google.auth.exceptions`, `googleapiclient`, `googleapiclient.discovery` and `googleapiclient.errors`.
- This is still "the test injects a fake client", and it observes the two contract points the ticket names at the real call boundary: the scopes passed to the credentials loader and the kwargs on `files().list`.
- A production hook such as `gdrive.CLIENT_FACTORY` would hide both, and the test-audit rules reject a seam that has no production caller.
- `monkeypatch` restores the real modules afterwards, so the fake works the same with or without the extra installed.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Drive HTTP and OAuth token refresh | raw `httpx` calls to `googleapis.com` | `google-api-python-client` + `google-auth` | Named by the proposal; JWT signing and token refresh are subtle |
| Credential type detection | generic loader or own OAuth flow | `from_service_account_file` / `from_authorized_user_file` | Official loaders; the generic loader is deprecated (`_default.py:68`) |
| Concurrency-safe id assignment | file locks or in-memory sets | SQLite `BEGIN IMMEDIATE` + `UNIQUE(meeting_id)` | The DB is the cross-process lock |
| Atomic cache write | write in place | `NamedTemporaryFile(dir=...)` + `os.replace` (precedent `index.py:118-126`) | Never a partial file |
| Config overrides and redaction for `sources` | a second parser | extend `Field`, `_key_path`, `_apply_overrides`, `_declared_credentials`, `_resolve_credentials` | CFG-001 and CFG-003 diagnostics stay identical |
| Output sanitising | new escaping | `strip_control_chars` + `_print_output` | Existing, tested behaviour |

**Key insight:** every new path through the loader must reuse `_key_path` and `redact_diagnostic`. The loader already handles hostile keys: non-string YAML keys and secrets encoded in key spellings. A parallel parser would quietly lose that.

## Runtime State Inventory

Not a rename or migration phase. New state is created only under `<data_dir>`. `.gitignore` lists `/index/` but not `.mnv/`. Running `mnv sync` in the repo creates `.mnv/`, so adding `/.mnv/` is a one-line hygiene change. The planner decides whether it fits "do only what the ticket asks".

## Common Pitfalls

### Pitfall 1: README table test breaks
`test_readme_configuration_table_matches_loader` builds `expected` only from `models`. New rows make `documented != expected`. **Avoid it:** extend the test in the same plan, deriving the source rows from the new schema constants.

### Pitfall 2: `uv.lock` and CI
Adding `[project.optional-dependencies]` without regenerating the lock breaks `uv sync --locked`. Run `uv lock` once, with network, and commit `uv.lock`. (Research said "after the SUS checkpoint"; superseded: plan 36-05 Task 3 runs it with no checkpoint, see Package Legitimacy Audit.) `tests/test_console_script.py::test_entry_point_declared` asserts `data["project"]["dependencies"] == [...]` exactly [VERIFIED: read]. The extra stays out of that list. Add an assertion on `optional-dependencies`.

### Pitfall 3: an `MNV_`-named credentials variable is parsed as an override
With `credentials_env: MNV_DRIVE_KEY`, every `MNV_*` name is parsed as an override today, giving `unknown key drive.key`. Teach `_declared_credentials` and `_resolve_credentials` about `sources.*.credentials_env`.

### Pitfall 4: a failed listing wipes the manifest
Never mark rows `removed` after an incomplete listing: a missing root, an unreadable subfolder, a Drive list error or `incompleteSearch`. Test it: sync, then make the root unreadable or missing, then sync again. Every row keeps its status and the cache stays intact.

### Pitfall 5: making a file unreadable portably (SRC-003 "One bad file")
- CI is `runs-on: ubuntu-latest` only.
- The repo notes: "A folder at the path is the portable way to get a read error (chmod is ignored by root)." (`tests/test_cli_search.py:80`) [VERIFIED: read]. That trick does not work here, because a folder inside a folder source is walked, not read.

Recommend: `path.chmod(0)`, then check `os.access(path, os.R_OK)`. Only if it is still readable (root) is `pathlib.Path.read_bytes` monkeypatched to raise `PermissionError(errno.EACCES, ...)` for that one path. Folder sync must then read with `Path.read_bytes()`, the same as `store.py:266` (`raw = source.read_bytes()`). Restore the mode in a fixture finaliser. GitHub-hosted runners run as a non-root user, so in CI the chmod branch fires [ASSUMED]. This is not a skip, so AGENTS.md holds.

### Pitfall 6: Google Docs and the "without suffix" rule
`Q3 plan v2.1` must not lose `.1`. Use `strip_suffix=False` for Docs, and never apply `suffixes` to Docs.

### Pitfall 7: a folder move collides with its own old row
Under the locked rename rule, the new key is processed while the old row still owns the slug, so the new key gets the clash id. A test that expects `weekly-sync` for the moved file is wrong. Expect `weekly-sync-<8 hex>`.

### Pitfall 8: upload rows and a later source named `upload`
Without `origin`, the removal pass for a newly configured `upload` source would mark every added file `removed` and delete its cache copy.

### Pitfall 9: Drive rename that changes the suffix
The same id gives the same row and id. The cache name can change with the suffix, so delete the old `cache_path` before storing the new one.

### Pitfall 10: Google modules imported at top level or in tests
CI installs no extras. A top-level `import googleapiclient` anywhere breaks collection. Every Drive test uses the fake modules.

### Pitfall 11a: the default `data_dir` appears in a test's source folder
`.mnv` is created under the working directory. If a test's working directory is also the folder source root, an extra `skipped` line for `.mnv/` breaks the "three others skipped" count. Keep the source folder beside the working directory (`tmp_path / "src"` with cwd `tmp_path`), or assert by label.

### Pitfall 11b: `_dispatch` falls through to `index`
`src/mnv/cli.py:187-202`: `_dispatch` ends with an unconditional `return _run_index(args, secrets)`. The new `sync` and `add` branches must come before that line.

### Pitfall 11: "extra missing" test leaves cached submodules
Set **every** Google module name to `None` in `sys.modules`. Setting only the parent can leave `googleapiclient.discovery` importable when the real extra is installed. Use `monkeypatch.setitem` for each name.

## Code Examples

### Fake Google modules (test side only)
The shapes are a test design [ASSUMED]. The allowed-kwarg sets mirror the 2.204.1 discovery document above.
```python
import sys
import types

import pytest

SCOPE = "https://www.googleapis.com/auth/drive.readonly"
_ALLOWED = {
    "list": {"corpora", "driveId", "includeItemsFromAllDrives", "orderBy", "pageSize",
             "pageToken", "q", "spaces", "supportsAllDrives", "fields"},
    "get_media": {"fileId", "supportsAllDrives", "acknowledgeAbuse", "fields"},
    "export_media": {"fileId", "mimeType", "fields"},
}


class _Request:
    def __init__(self, value):
        self._value = value

    def execute(self):
        if isinstance(self._value, Exception):
            raise self._value
        return self._value


class FakeFiles:
    def __init__(self, state):
        self.state = state

    def _call(self, method, kwargs, value):
        extra = set(kwargs) - _ALLOWED[method]
        if extra:  # the real client raises the same TypeError (discovery.py:1117)
            raise TypeError(f"Got an unexpected keyword argument {sorted(extra)[0]}")
        self.state.calls.append((method, kwargs))
        return _Request(value)

    def list(self, **kwargs):
        parent = kwargs["q"].split("'")[1]
        pages = self.state.tree.get(parent, [{"files": []}])
        index = int(kwargs.get("pageToken") or 0)
        page = pages[index]
        if not isinstance(page, Exception) and index + 1 < len(pages):
            page = {**page, "nextPageToken": str(index + 1)}
        return self._call("list", kwargs, page)

    def get_media(self, **kwargs):
        return self._call("get_media", kwargs, self.state.blobs[kwargs["fileId"]])

    def export_media(self, **kwargs):
        return self._call("export_media", kwargs, self.state.blobs[kwargs["fileId"]])


@pytest.fixture
def fake_drive(monkeypatch, tmp_path):
    state = types.SimpleNamespace(tree={}, blobs={}, calls=[], scopes=[])

    def module(name, **attrs):
        mod = types.ModuleType(name)
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, mod)
        return mod

    class Credentials:
        @classmethod
        def from_service_account_file(cls, filename, **kwargs):
            state.scopes.append(tuple(kwargs["scopes"]))
            return cls()

        @classmethod
        def from_authorized_user_file(cls, filename, scopes=None):
            state.scopes.append(tuple(scopes))
            return cls()

    class GoogleAuthError(Exception):
        pass

    class HttpError(Exception):
        pass

    service = types.SimpleNamespace(files=lambda: FakeFiles(state))
    sa = module("google.oauth2.service_account", Credentials=Credentials)
    uc = module("google.oauth2.credentials", Credentials=Credentials)
    oauth2 = module("google.oauth2", service_account=sa, credentials=uc)
    exc = module("google.auth.exceptions", GoogleAuthError=GoogleAuthError)
    auth = module("google.auth", exceptions=exc)
    module("google", oauth2=oauth2, auth=auth)
    discovery = module("googleapiclient.discovery", build=lambda *a, **k: service)
    errors = module("googleapiclient.errors", HttpError=HttpError)
    module("googleapiclient", discovery=discovery, errors=errors)
    state.HttpError = HttpError

    key = tmp_path / "key.json"
    key.write_text('{"type": "service_account"}', encoding="utf-8")
    monkeypatch.setenv("TEST_DRIVE_KEY", str(key))
    return state
```
- `state.tree`: `{folder_id: [page, ...]}`, where each page is `{"files": [{"id", "name", "mimeType", "modifiedTime", "createdTime", "size"}]}`. The fake adds `nextPageToken` itself when more pages follow, so paging is exercised and cannot loop. Bytes go in `state.blobs[file_id]`.
- This fixture was executed this session (pytest, CPython 3.12 venv) against a throwaway stub that lists recursively, exports a Doc in a subfolder and downloads a `.vtt`. The scope, list-flag and export assertions passed, and passing `supportsAllDrives` to `export_media` raised `TypeError`. The paging edit above was re-run as well.
- To make one file fail, put `state.HttpError("boom")` in `state.blobs`. To make a list fail, put an exception in place of a page in the list.
- SRC-001 assertions:
  - `state.scopes == [(SCOPE,)]`.
  - Every `("list", kw)` has `kw["supportsAllDrives"] is True and kw["includeItemsFromAllDrives"] is True`.
  - The Doc call is `("export_media", {"fileId": <doc id>, "mimeType": "text/plain"})`, for a Doc listed under a subfolder id.
  - The `.vtt` call is `get_media`.
  - Both cache files exist with the blob bytes.
- Run Drive tests under the existing `offline_network` fixture (`tests/conftest.py`), which turns any IP socket into `PermissionError`.

### Folder walk without following symlinks
```python
def walk_folder(root: Path, skip_dir: Path | None = None):
    """Yield (relative POSIX label, path or None). None means print 'skipped'."""
    def visit(directory: Path, prefix: str):
        with os.scandir(directory) as entries:
            for entry in sorted(entries, key=lambda e: e.name):
                label = prefix + entry.name
                if entry.is_symlink():
                    yield label, None
                elif entry.is_dir(follow_symlinks=False):
                    if entry.name.startswith(".") or (
                        skip_dir is not None and Path(entry.path).resolve() == skip_dir
                    ):
                        yield label + "/", None
                    else:
                        yield from visit(Path(entry.path), label + "/")
                elif entry.is_file(follow_symlinks=False):
                    yield label, Path(entry.path)
                else:
                    yield label, None  # FIFO, socket, device
    yield from visit(root, "")
```
An `OSError` from `os.scandir` on a subfolder must be caught by the caller of `visit` per directory. It is recorded as a listing error, which disables the removal pass (Pitfall 4).

### Manifest open (3.11-safe)
```python
def open_manifest(data_dir: Path) -> sqlite3.Connection:
    data_dir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(data_dir / "manifest.sqlite", timeout=30, isolation_level=None)
    if conn.execute("PRAGMA journal_mode=WAL").fetchone()[0] != "wal":
        conn.close()
        raise SourceError("manifest needs a local filesystem (WAL mode unavailable)")
    conn.executescript(SCHEMA)
    return conn
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `google.auth.load_credentials_from_file` | type-specific `from_service_account_file` / `from_authorized_user_file` | deprecation in current `_default.py` | Use the specific loaders |
| `supportsTeamDrives`, `includeTeamDriveItems`, `teamDriveId` | `supportsAllDrives`, `includeItemsFromAllDrives`, `driveId` | Drive v3 (old names still in the discovery list but deprecated) | Use only the new names |
| `sqlite3` `autocommit=` | `isolation_level=None` + explicit `BEGIN IMMEDIATE` | `autocommit` is 3.12+ only | CI is 3.11 |

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Source name rule `[a-z0-9]+(?:[-_][a-z0-9]+)*`, also for `mnv add --source` | Config | Too strict for some users; too loose breaks overrides or cache paths |
| A2 | `credentials_env` value (a key-file path) is treated as a credential and redacted | Config | Over-redaction of an output line that happens to contain the path |
| A3 | Output line format `status\tsource\tlabel[\tid or reason]` on stdout | Output lines | Only the status words are specified; any format meeting them is valid |
| A4 | Exact, case-sensitive suffix match | Accepted files | Users with `MEETING.TXT` see `skipped`; owner may prefer lower-casing |
| A5 | NFC normalisation before slugging | Meeting ids | Without it, decomposed macOS names get extra `-` |
| A6 | Hashed cache file names keeping the original suffix | Sync | Less readable cache; no spec rule exists |
| A7 | Manifest names and extras (`files`, `origin`, `format`, `cache_path`, `created_time`, `user_version`) | Manifest | Only column meanings are specified |
| A8 | Errored new file: no row; errored existing row: status `error`, keeps SHA, cache and id | Sync | A planner may want a row for every error |
| A9 | No sources configured: one error line, exit 1 | Sync | Could be a silent exit 0 instead |
| A10 | `size` = byte length of the cached content. Drive `size` of a Doc describes the editor file, not the `text/plain` export | Manifest | Differs from Drive `size` only for Docs |
| A11 | Clash fallback 8 -> 16 -> 64 hex digits | Meeting ids | Only matters on a second collision |
| A12 | Omitting `corpora` (default `user`) also lists children of a shared-drive root id | Drive | A shared-drive root folder id might need `corpora=drive` + `driveId`; check manually with the extra |
| A13 | Google Docs `text/plain` export starts with a UTF-8 BOM | Drive | No effect on #77 (bytes cached as-is) |
| A14 | GitHub-hosted runners run tests as non-root | Pitfall 5 | The root fallback covers it anyway |
| A15 | Pinning extras to releases at least 7 days old | Standard Stack | Supply-chain caution only. Not adopted: no human checkpoint (owner approval in the OpenSpec proposal); plan 36-05 Task 3 pins 2.204.1 and 2.63.5 per the locked "pin current versions" |
| A16 | Fake module shapes (page lists, `_Request`, fake credentials) | Code Examples | Executed this session against a stub, not the real client; the kwarg sets come from the real discovery document |
| A17 | A removed key that reappears keeps its id and prints `new` | Meeting ids | Could also be treated as a fresh meeting |
| A18 | A listed-but-no-longer-accepted file becomes `removed` | Sync | Could be kept instead |
| A19 | `mnv add` refuses a symlink, like the folder walk | `mnv add` | A user may expect a linked file to be added |
| A20 | The `unchanged` path refreshes `name`, `modified_time`, `last_sync` and `format` | Sync | A stale `format` would mislead #76 |

## Open Questions (RESOLVED)

Each item below was settled during planning on 2026-12-13. The original recommendation is kept, followed by the decision the plans apply.

1. **Pending #76 checks** — RESOLVED: no skip or xfail tests (locked decision); the checks are tracked as STATE.md rows. Plan 36-04 Task 3 adds three `pending_checks` rows with status `blocked by #76` to STATE.md "Deferred Items" and one "Blockers/Concerns" bullet. Plan 36-03 Task 2 (`test_sync_stores_source_format`) and plan 36-04 Task 2 (`test_add_stores_format`) test that `format` is stored today. The `raises=`-narrowed strict xfail alternative is not used. Original recommendation: no xfail tests; test `format` recording now and track the three checks as a pending item (see "Pending #76 checks").
2. **Suffix case** (A4) — RESOLVED: exact, case-sensitive match (locked decision); no owner confirmation is pending. Plan 36-01 Task 1 implements `accepted()` with an exact, case-sensitive suffix match. Plan 36-03 Task 1 tests it in `test_sync_suffix_case_is_exact`: `MEETING.TXT` is skipped under the default suffixes and is `new` with `suffixes: [.TXT]`.
3. **`mnv config check` and sources** — RESOLVED: the five role lines stay, and `validate_sources()` also runs. Plan 36-02 Task 2 calls `config.validate_sources()` in `_run_config_check` right after `validate_complete()`. `test_config_check_reports_incomplete_source` asserts one `mnv: error: missing required key sources.team.path` line and exit 1. `test_config_check_defaults` stays unchanged.
4. **`.gitignore` `/.mnv/`** — RESOLVED: out of scope for ticket #77. No phase-36 plan changes `.gitignore`. Plan 36-01 records a `/.mnv/` line as a follow-up idea for a new ticket (source audit note), as AGENTS.md says: "Put extra ideas in a new ticket". No phase-36 plan opens that ticket.
5. **Shared-drive root ids** (A12) — RESOLVED as a documented manual check; A12 stays `[ASSUMED]`. Plan 36-05 Task 1 never passes `corpora` and sets `supportsAllDrives` and `includeItemsFromAllDrives` on every list call; the fake-module test asserts both flags. Live behaviour for a shared-drive root folder id is a manual-only check in `36-VALIDATION.md` ("Manual-Only Verifications"), because tests never call the network. The README paragraph from plan 36-05 Task 3 says a Drive source "reads subfolders and shared drives"; it does not carry a separate caveat about shared-drive root ids.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| uv | all commands | ✓ | 0.13.8 | — |
| CPython 3.11 (CI version) | 3.11 probes | ✓ (uv-managed) | 3.11.18 | — |
| CPython (project venv) | local tests | ✓ | 3.12.16 | — |
| SQLite (linked) | manifest WAL | ✓ | 3.53.1 | — |
| `google*` packages in the venv | real Drive use | ✗ (expected) | — | Tests use fake modules; never needed in CI |
| PyPI network | `uv lock` once for the extra | ✓ (reached PyPI this session) | — | Blocking only for the lock step (plan 36-05 Task 3). No human checkpoint: owner approval in the OpenSpec proposal replaces it |

The local user is non-root, so `chmod 0` makes a file unreadable locally.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest >=8 (dev group); `[tool.pytest.ini_options]` in `pyproject.toml`: `testpaths = ["tests"]`, `addopts = "-m 'not model'"` |
| Config file | `pyproject.toml` |
| Quick run command | `uv run pytest -q tests/test_sources_config.py tests/test_manifest.py tests/test_cli_sync.py tests/test_cli_add.py tests/test_gdrive.py` |
| Full suite command | `uv run pytest && uv run ruff check .` |

Measured this session: `uv run --offline --frozen pytest -q tests/test_config.py tests/test_config_docs.py tests/test_cli_config.py` gives `122 passed in 22.55s`. Keep the new tests in-process (`main([...])` + `capsys` + `monkeypatch.chdir(tmp_path)`) to stay fast. Use at most one subprocess smoke test through the installed `mnv` script, following the `_check` helper in `tests/test_cli_config.py`.

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SRC-001 | `data_dir` / `sources` keys, defaults, unknown keys named, `MNV_DATA_DIR` and `MNV_SOURCES__<NAME>__<FIELD>` overrides, list fields reject scalar overrides, `credentials_env` reserved and redacted, name rule | unit | `uv run pytest -q tests/test_sources_config.py` | ❌ Wave 0 |
| SRC-001 | README table lists every new key with its default | unit | `uv run pytest -q tests/test_config_docs.py` | ✅ extend |
| SRC-001 | Drive fake: Doc in a subfolder exported `text/plain`, `.vtt` via `get_media`, both cached, scopes == only `drive.readonly`, every list call sets both all-drives flags; extra missing -> one source error, exit 1 | unit (fake modules) | `uv run pytest -q tests/test_gdrive.py` | ❌ Wave 0 |
| SRC-001 | Folder walk recursive; symlinked file and directory `skipped`, target never read | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k symlink` | ❌ Wave 0 |
| SRC-002 | `a.txt` new; `README.md`, `.DS_Store`, `notes.pdf` skipped; with `suffixes: [.txt, .md]` `README.md` new | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k accepted` | ❌ Wave 0 |
| SRC-002 | `mnv add notes.pdf` and `mnv add .hidden.txt`: one error line, exit 1, no row | CLI in-process | `uv run pytest -q tests/test_cli_add.py -k refuse` | ❌ Wave 0 |
| SRC-003 | Sync twice: two `new` then two `unchanged`, two rows, every column filled; `PRAGMA journal_mode` == `wal` | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k twice` | ❌ Wave 0 |
| SRC-003 | Changed + removed: lines `changed`, `removed`; removed cache copy gone | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k changed` | ❌ Wave 0 |
| SRC-003 | One unreadable file: `error` line, the other cached, exit 1 | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k unreadable` | ❌ Wave 0 |
| SRC-003 | Failed or incomplete listing (folder and Drive) removes nothing | CLI in-process | `uv run pytest -q tests/test_cli_sync.py tests/test_gdrive.py -k listing` | ❌ Wave 0 |
| SRC-004 | Id rule (`Weekly Sync.txt` -> `weekly-sync`, empty -> `meeting`, Unicode kept) | unit | `uv run pytest -q tests/test_manifest.py -k slug` | ❌ Wave 0 |
| SRC-004 | `mnv add "notes/Weekly Sync.txt"`: row source `upload`, id `weekly-sync`, key = resolved path | CLI in-process | `uv run pytest -q tests/test_cli_add.py -k upload` | ❌ Wave 0 |
| SRC-004 | Clash across two sources: `weekly-sync`, then `weekly-sync-` + 8 hex of sha256(`<source>\n<id>`); folder move gets the clash id, old row removed with its id | CLI in-process | `uv run pytest -q tests/test_cli_sync.py -k "clash or move"` | ❌ Wave 0 |
| SRC-004 | Drive rename, same id: no new row, id unchanged | unit (fake modules) | `uv run pytest -q tests/test_gdrive.py -k rename` | ❌ Wave 0 |
| SRC-004 | `add --source <configured>`: one error line, exit 1; added rows never removed by a later same-named source | CLI in-process | `uv run pytest -q tests/test_cli_add.py -k source` | ❌ Wave 0 |
| locked (format) | Source `format` and `add --format` stored on the row; NULL otherwise; not validated | CLI in-process | `uv run pytest -q tests/test_cli_sync.py tests/test_cli_add.py -k format` | ❌ Wave 0 |
| locked (extra) | `optional-dependencies == {"gdrive": [...]}`; base `dependencies` unchanged; importing `mnv.cli` loads no Google module | unit | `uv run pytest -q tests/test_console_script.py tests/test_gdrive.py -k "entry_point or lazy"` | ✅ extend / ❌ |
| pending (#76) | Format reaches reader via sync; `add --format` honoured; one SRC-009 line per file | tracked, not tested | — (VERIFICATION.md + STATE.md Deferred Items) | n/a |

### Sampling Rate
- **Per task commit:** the quick run command, plus any touched existing test file.
- **Per wave merge:** `uv run pytest && uv run ruff check .`.
- **Phase gate:** the full suite is green. A clean `uv sync --locked` succeeds, which proves `uv.lock` matches `pyproject.toml`.

### Wave 0 Gaps
- [ ] `tests/test_sources_config.py`: SRC-001 config behaviour
- [ ] `tests/test_manifest.py`: schema, WAL, slug, clash, uniqueness
- [ ] `tests/test_cli_sync.py`: SRC-002 and SRC-003 scenarios, unreadable-file helper, listing-failure safety, move clash, format recorded
- [ ] `tests/test_cli_add.py`: SRC-004 upload, configured-source refusal, SRC-002 refusals, origin protection, format recorded
- [ ] `tests/test_gdrive.py`: fake Google modules fixture, SRC-001 Drive scenario, rename, extra missing, lazy import
- [ ] Extend `tests/test_config_docs.py` and `tests/test_console_script.py`
- No framework install needed.

## Security Domain

`security_enforcement: true`, `security_asvs_level: 1` (`.planning/config.json`) [VERIFIED: read].

### Applicable ASVS Categories
| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes (Drive) | `google-auth` service-account or authorized-user credentials; least-privilege scope `drive.readonly` |
| V3 Session Management | no | — |
| V4 Access Control | yes (read-only) | Only `drive.readonly`; no write method is called |
| V5 Input Validation | yes | Strict config schema (`Field.accepts`), Drive id regex before `q` interpolation, source-name regex before use as a path, accepted-file rule |
| V6 Cryptography | no | SHA-256 is a content hash only (`hashlib`) |
| V7 Errors and Logging | yes | `_print_output` / `_command_error` redaction; one-line errors; `credentials_env` value redacted |
| V12 Files and Resources | yes | No symlink following, hashed cache names, atomic writes, `data_dir` subtree excluded |

### Known Threat Patterns
| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Drive query injection through `folder_ids` (a `'` in an id) | Tampering | Validate `[A-Za-z0-9_-]+` at config load |
| Path traversal through Drive names or upload paths in the cache | Tampering | Hashed cache names; untrusted names are never joined into paths |
| Symlink escape from a folder source | Information disclosure | `os.scandir` + `is_symlink()` first; never follow |
| Key-file path or credential leaking in output | Information disclosure | `credentials_env` in the credential names; all output through `_print_output` / `_command_error` |
| Control characters in file names forging output lines | Spoofing | `strip_control_chars` on every printed field |
| Mass deletion after a transient listing failure | Denial of service (data loss) | Removal only after a complete, successful listing |
| Over-broad Drive scope | Elevation of privilege | One scope constant, asserted by test |

## Sources

### Primary (read or probed this session)
- `src/mnv/config.py` (whole file), `src/mnv/cli.py` (whole file), `src/mnv/ingest.py`, `src/mnv/index.py:1-60,118-126`, `src/mnv/store.py:255-290`, `src/mnv/search.py:20,107-109`
- `tests/conftest.py`, `tests/test_config_docs.py`, `tests/test_cli_config.py:1-120`, `tests/test_config.py:6-12,116-135`, `tests/test_console_script.py:1-60`, `tests/test_cli_search.py:70-90`, `tests/test_no_local_paths.py`, `tests/test_cli_ingest.py:1-40`
- `.github/workflows/ci.yml`, `.github/scripts/check_pr_media.py:10-30`, `pyproject.toml`, `.gitignore`, `README.md`, `AGENTS.md`, `.planning/config.json`, `.planning/STATE.md`, `.planning/REQUIREMENTS.md`, `.planning/ROADMAP.md`
- `openspec/changes/add-providers-and-readers/{proposal.md,design.md,tasks.md,specs/sources/spec.md,specs/providers/spec.md}`
- `google_api_python_client-2.204.1` wheel: `googleapiclient/discovery.py`, `model.py`, `errors.py`, `discovery_cache/documents/drive.v3.json` (revision 20261123)
- `google_auth-2.63.5` wheel: `google/oauth2/service_account.py`, `google/oauth2/credentials.py`, `google/auth/exceptions.py`, `google/auth/_default.py`
- Probes on CPython 3.11.18: scandir/walk/rglob symlinks, sqlite WAL and `autocommit`, slug rule, clash hash, suffix behaviour
- gsd seams: `package-legitimacy check` (SUS, SUS), `classify-confidence` (webfetch LOW, context7 MEDIUM)

### Secondary (official docs through WebFetch; seam rates webfetch LOW, so tagged CITED)
- developers.google.com/workspace/drive/api/guides/enable-shareddrives
- developers.google.com/workspace/drive/api/reference/rest/v3/files/export
- sqlite.org/wal.html; developers.google.com/workspace/drive/api/reference/rest/v3/files (cited from the earlier run, not re-fetched)
- PyPI JSON API (versions, upload dates, requires_python, requires_dist)

### Tertiary (input only, re-checked where used)
- Earlier run's research and plans (commits 1ba0437 and b92f62a, read with `git show`): used for the edge list (origin column, PC-6 removal of no-longer-accepted files, PC-7 incomplete listing). Their decisions are not treated as locked.
- `harness/20261213-141554-861d36/t76:.planning/phases/35-readers/35-CLASSIFY.md`: #76 defers the format and summary checks to #77.

Process note: the `research-plan` / `research-store` cache seam was not used. Lookups went straight to wheel source, PyPI, two WebFetch calls and local probes. Graphify is disabled for this project.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH for the stdlib parts (probed). MEDIUM for the Google extra (wheel source verified; the SUS verdict stands, and owner approval in the OpenSpec proposal replaces the human check, see Package Legitimacy Audit).
- Architecture: MEDIUM. The module split, schema and line format are recommendations grounded in the code that was read and the verified API facts.
- Pitfalls: HIGH. Each rests on a line read, a probe or a wheel or doc quote.

**Research date:** 2026-12-13
**Valid until:** 2027-01-12. Re-check the Google package versions at lock time. (Planning note: plan 36-05 Task 3 pins 2.204.1 and 2.63.5 and does not loosen the pins, so no separate re-check step is planned.)
