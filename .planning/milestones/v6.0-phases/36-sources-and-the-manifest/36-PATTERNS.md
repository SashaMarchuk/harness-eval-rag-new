# Phase 36: Sources and the manifest - Pattern Map

**Mapped:** 2026-12-13
**Files analyzed:** 14 (5 source/config, 9 tests and docs)
**Analogs found:** 13 / 14

All paths are repo-relative. All analogs are git-tracked source.

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|---|---|---|---|---|
| `src/mnv/config.py` (modify) | config | transform (YAML/env -> dataclass) | itself: `models` handling | exact (extend in place) |
| `src/mnv/manifest.py` (new) | model/store | CRUD (SQLite) | `src/mnv/store.py` (DuckDB meetings, sha256 unchanged check) | role-match |
| `src/mnv/sources.py` (new) | service | file-I/O + batch | `src/mnv/store.py:264-275` ingest loop; `src/mnv/index.py:108-134` atomic write | role-match |
| `src/mnv/gdrive.py` (new) | service/integration | request-response (lazy optional import) | none in repo for lazy optional extras | no analog |
| `src/mnv/cli.py` (modify) | controller | request-response | itself: `ingest` subcommand + `_dispatch` | exact |
| `pyproject.toml` (modify) | config | — | itself `[project]` table | exact |
| `uv.lock` (regenerate) | config | — | `uv lock` only, never hand-edit | n/a |
| `README.md` (modify) | docs | — | `## Configuration` table | exact |
| `tests/test_sources_config.py` (new) | test | unit | `tests/test_config.py` | exact |
| `tests/test_manifest.py` (new) | test | unit | `tests/test_store.py` | role-match |
| `tests/test_cli_sync.py` (new) | test | integration via `main()`/console | `tests/test_cli_ingest.py` | exact |
| `tests/test_cli_add.py` (new) | test | integration | `tests/test_cli_ingest.py` | exact |
| `tests/test_gdrive.py` (new) | test | unit with `sys.modules` fakes | `tests/conftest.py:36-45` (monkeypatch of `sys.modules`) + RESEARCH "Fake Google modules" | partial |
| `tests/test_config_docs.py` (extend) | test | — | itself lines 17-40 | exact |
| `tests/test_console_script.py` (extend) | test | — | itself `test_entry_point_declared` | exact |

## Pattern Assignments

### `src/mnv/config.py` (config, transform)

**Analog:** itself. Extend; do not add a parallel parser.

**Field descriptor** (lines 60-66). Widen `default` to hold the suffix tuple:
```python
@dataclass(frozen=True)
class Field:
    accepts: Callable[[Any], bool]
    default: str | int | None = None
    required: bool = False
    scalar: bool = True
```
List-valued precedent (line 110): `"argv": Field(_argv, required=True, scalar=False),` -> use for `suffixes`, `folder_ids`.

**Public schema accessor precedent** (line 118): `def provider_fields(role: str, provider: str) -> dict[str, Field]:` -> add an analogous public `source_fields(type)` / constants so `tests/test_config_docs.py` derives rows from them.

**Config dataclass** (lines 149-175). Add `data_dir` and `sources` with defaults (only one `Config(` call exists, line 504). Mirror `validate_complete` for a `validate_sources()`:
```python
def validate_complete(self) -> None:
    """Require the provider and its mandatory options before use."""
    for role, declaration in self.models.items():
        if declaration.provider is None:
            raise ConfigError(f"missing required key models.{role}.type")
        for name, description in provider_fields(role, declaration.provider).items():
            if description.required and name not in declaration.options:
                raise ConfigError(f"missing required key models.{role}.{name}")
```

**Points to change** (line numbers from RESEARCH, verified against `grep`):
- `_file_models` lines 276-282: only `models` allowed at top level. Allow `data_dir`, `sources`; keep `_key_path("", name, secrets)` for unknown keys.
- `_declared_credentials` line 307 and `_resolve_credentials` line 344 (models-only parse at line 350): add `sources.*.credentials_env`.
- `_apply_overrides` line 416 (check at ~425-433): accept `MNV_DATA_DIR` (1 part) and `MNV_SOURCES__<NAME>__<KEY>` (3 parts); keep scalar rule at 441-442.
- `load_config` lines 480-505 (assembly):
```python
credentials, diagnostic_names = _resolve_credentials(file_models, overrides, environ)
secrets = credential_values(diagnostic_names, environ)
models = _file_models(document, secrets)
_apply_overrides(models, overrides, environ, credentials, secrets)
roles = {role: _build_role(role, models.get(role, "off"), secrets) for role in ROLE_DEFAULTS}
return Config(roles, credentials, diagnostic_names)
```
- Env-name regex to reuse for `credentials_env`: line 22 `_ENV_NAME = re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*")`.

---

### `src/mnv/manifest.py` (store, CRUD)

**Analog:** `src/mnv/store.py` (unchanged-by-hash check, `StoreError` style, `closing`).

**Hash compare pattern** (`store.py:264-275`):
```python
for source in sources:
    meeting_id = source.stem
    try:
        raw = source.read_bytes()
    except OSError as exc:
        raise StoreError(f"cannot read {source.name}: {exc.strerror}") from exc
    digest = sha256(raw).hexdigest()
    previous = conn.execute(
        "SELECT source_sha256 FROM meetings WHERE meeting_id = ?", [meeting_id]
    ).fetchone()
    if previous == (digest,):
        lines.append(f"{meeting_id}: unchanged")
        continue
```
**Error class pattern:** module-level `class StoreError(Exception)` -> define `ManifestError`/`SourceError` the same way and add it to the `cli.py` except tuple.
**Connection:** stdlib `sqlite3.connect(path, timeout=30, isolation_level=None)`, `PRAGMA journal_mode=WAL` must return `wal`, `BEGIN IMMEDIATE`/`COMMIT` per file, wrap in `contextlib.closing` (store.py already uses `closing(...)`). Do NOT pass `autocommit=` (Python 3.11 CI). Schema, `meeting_slug`, `clash_hex`: copy from RESEARCH "Manifest" and "Meeting ids".

---

### `src/mnv/sources.py` (service, file-I/O + batch)

**Analog 1:** atomic write `src/mnv/index.py:108-134`:
```python
target = directory / INDEX_FILE
temp = None
try:
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=directory, prefix=f".{INDEX_FILE}.", delete=False) as staged:
        temp = Path(staged.name)
        staged.write(contents)
    os.replace(temp, target)
    temp = None
except OSError as exc:
    raise IndexBuildError(f"cannot save the index in {directory}: {exc}") from exc
finally:
    if temp is not None:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            # Preserve the original write or replace error if cleanup also fails.
            pass
```
Keep the dot prefix on the temp name (keeps it out of folder walks).

**Analog 2:** per-file read with `Path.read_bytes()` (store.py:266). Use `read_bytes` so the root-user fallback in tests can monkeypatch it (RESEARCH Pitfall 5).

**Output sanitising:** `strip_control_chars` from `src/mnv/search.py:107-109` (`CONTROL_RE` line 20). Return lines; let `cli.py` print them through `_print_output`.

**Walk:** `os.scandir` recursion, `is_symlink()` first (RESEARCH probe). No repo analog.

---

### `src/mnv/gdrive.py` (integration, request-response)

**No analog.** No module in `src/mnv` lazily imports an optional extra. Follow RESEARCH "Drive" section: all `google*` imports inside functions; `SCOPES = ("https://www.googleapis.com/auth/drive.readonly",)`; `files().list(..., supportsAllDrives=True, includeItemsFromAllDrives=True)`; `export_media(fileId, mimeType="text/plain")` without `supportsAllDrives`; `ImportError` -> one source error line naming `uv sync --extra gdrive`.

---

### `src/mnv/cli.py` (controller, request-response)

**Analog:** itself, `ingest` subcommand.

**Imports** (lines 22-35): add `from mnv.sources import ...` / `SourceError` beside `from mnv.store import StoreError`. Never import google here.

**Subparser pattern** (ingest, ~lines 100-104):
```python
ingest_parser = subparsers.add_parser("ingest", help="save transcript layers in DuckDB")
ingest_parser.add_argument("path", type=Path)
ingest_parser.add_argument("--store", type=Path, default=DEFAULT_INDEX_DIR)
ingest_parser.add_argument("--embedder", choices=("hash", "model2vec", "openai"))
```
**Error boundary** (main, end):
```python
secrets = credential_values(config.diagnostic_credential_names, os.environ)
try:
    return _dispatch(args, config, secrets)
except (ConfigError, IndexBuildError, SearchError, StoreError, EvalError, duckdb.Error, OSError) as exc:
    return _command_error(str(exc), secrets)
```
Add `SourceError`, `sqlite3.Error`.

**Dispatch** (`_dispatch`): add `sync`/`add` branches BEFORE the final `return _run_index(args, secrets)` (Pitfall 11b).

**Error + output helpers** (lines 47-71): `_command_error(message, secrets)` prints `mnv: error: ...` to stderr and returns 1; `_print_output(secrets, *lines)` masks credential values. Use both for every sync/add line.

---

### `pyproject.toml` / `uv.lock`

Add `[project.optional-dependencies] gdrive = [...]` (versions decided at the human checkpoint, both packages flagged SUS). Run `uv lock`; CI runs `uv sync --locked`. Do not touch `[project].dependencies` (asserted exactly by `tests/test_console_script.py`).

---

### `README.md`

Extend the `## Configuration` table with the 8 rows in RESEARCH "README table" (Roles column `—`). Row shape is parsed as `path, scope, provider, default`.

---

### `tests/test_sources_config.py` (test, unit)

**Analog:** `tests/test_config.py` lines 1-27:
```python
import pytest

from mnv.config import ConfigError, load_config


def test_model_override_without_declared_provider(tmp_path):
    path = tmp_path / "mnv.yaml"
    path.write_text("models: {summarize: {model: small}}", encoding="utf-8")
    config = load_config(path, environ={"MNV_MODELS__SUMMARIZE__MODEL": "large"})

    assert config.models["summarize"].options["model"] == "large"


def test_timeout_override_and_typo(tmp_path):
    ...
    with pytest.raises(ConfigError, match=r"models\.summarize\.timout_s"):
        load_config(path, environ=environ)
```
Always pass `environ={...}` explicitly. Mirror `test_superseded_credential_reference_releases_scalar_override` (`tests/test_config.py:116-135`) for `sources.*.credentials_env`.

---

### `tests/test_cli_sync.py`, `tests/test_cli_add.py` (test, integration)

**Analog:** `tests/test_cli_ingest.py` lines 1-35:
```python
from mnv.cli import main

MNV = Path(sys.executable).with_name("mnv")


def run_mnv(
    cwd: Path, *args: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(MNV), *args], cwd=cwd, env=env, capture_output=True, text=True, check=False
    )


def test_console_script_ingests_product_review(tmp_path):
    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW), "--embedder", "hash")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
```
For in-process tests use `monkeypatch.chdir(tmp_path)` + `main([...])` + `capsys`. Keep the source folder at `tmp_path / "src"` (Pitfall 11a). Compute any absolute path from `tmp_path` at run time (`tests/test_no_local_paths.py`). Unreadable file: `chmod(0)` + `os.access` fallback (Pitfall 5).

---

### `tests/test_manifest.py`

**Analog:** `tests/test_store.py` (direct DB assertions). Open the sqlite file with stdlib `sqlite3` and assert `PRAGMA journal_mode` == `wal`, columns, `UNIQUE(meeting_id)`, slug and clash rule (`weekly-sync-57ea6b9d` for `("b", "Weekly Sync.txt")`).

---

### `tests/test_gdrive.py`

**Partial analog:** `tests/conftest.py:38` uses `monkeypatch.setattr(sys.modules[__name__], ...)`. Use `monkeypatch.setitem(sys.modules, name, fake)` for every google module name (Pitfall 11: set all to `None` for the "extra missing" test). Fake classes: copy RESEARCH "Fake Google modules" (fake rejects unknown kwargs like `discovery.py:1117`). Lazy-import check: subprocess `import mnv.cli` and assert no `google`/`googleapiclient`/`httplib2` in `sys.modules`.

---

### `tests/test_config_docs.py` (extend)

**Analog:** itself lines 17-30:
```python
def test_readme_configuration_table_matches_loader(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    defaults = load_config(environ={})
    expected = {("models", "Any"): "Built-in roles"}
    for role, declaration in defaults.models.items():
        ...
        for provider in _providers(role):
            for name, description in provider_fields(role, provider).items():
```
Add source rows built from the new public schema constants (not a copied literal list). `scope == "—"` keeps the literal path.

### `tests/test_console_script.py` (extend)

Add `assert set(data["project"]["optional-dependencies"]) == {"gdrive"}` (or exact list) next to the existing exact `dependencies` assertion in `test_entry_point_declared`.

## Shared Patterns

### Error reporting and exit code
**Source:** `src/mnv/cli.py` `_command_error` / `_diagnostic` (lines 42-48).
**Apply to:** every `mnv add` refusal, unknown `--source`, no sources configured, source-level failures.
```python
def _command_error(message: str, secrets: set[str]) -> int:
    print(f"mnv: error: {_diagnostic(message, secrets)}", file=sys.stderr)
    return 1
```

### Credential redaction
**Source:** `src/mnv/cli.py` `_print_output` (lines 51-71) and `src/mnv/config.py` `redact_diagnostic` (line 228), `_key_path` (line 240).
**Apply to:** all sync/add stdout lines and all config errors for `sources.*`.

### Atomic file write
**Source:** `src/mnv/index.py:108-134` (excerpt above). **Apply to:** cache copies.

### Offline tests
**Source:** `tests/conftest.py` (autouse offline embedder, audit-hook network guard). **Apply to:** all new tests; no test imports real Google modules.

## No Analog Found

| File | Role | Data Flow | Reason |
|---|---|---|---|
| `src/mnv/gdrive.py` | integration | request-response | No lazily imported optional extra exists yet; use RESEARCH "Drive" section |

## Metadata

**Analog search scope:** `src/mnv/`, `tests/`, `pyproject.toml`
**Files scanned:** 10
**Pattern extraction date:** 2026-12-13
