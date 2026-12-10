# Phase 32 configuration and roles pattern map

Mapped 2026-12-10. Paths are relative to the repository root. New module and test names below are proposed.

## File Classification

| New or modified file | Role | Data flow | Closest tracked analog | Match |
|---|---|---|---|---|
| `src/mnv/config.py` | Configuration loader | File I/O, transform | `src/mnv/eval.py:21–47` | Partial loader match |
| `src/mnv/cli.py` | Controller | Request-response | Existing parser and ingest handler at lines 33–43, 72–85, 95–106 | Exact |
| `tests/test_config.py` | Test | File I/O, transform | Temporary input setup in `tests/test_cli_ingest.py:43–58` | Partial fixture match |
| `tests/test_cli_config.py`, `tests/test_cli_ingest.py` | Test | Request-response | `tests/test_cli_ingest.py:17–35` | Exact |
| `pyproject.toml`, `uv.lock` | Packaging | Dependency resolution | Existing dependency list and locked PyYAML entry, respectively | In place |
| `README.md`, `AGENTS.md` | Documentation | Static reference | README Development section and AGENTS Rules section | In place |

The task group's additional `openspec/config.yaml` update belongs to OpenSpec ownership under the repository's GSD rules.

## Pattern Assignments

- **Loader.** Use the UTF-8 read and domain-error boundary in `src/mnv/eval.py:21–32`. It reads with `path.read_text(encoding="utf-8")` and maps decoding failures to `raise EvalError(f"cannot read {path}: invalid UTF-8") from exc`. For YAML, use configuration-specific diagnostics built from a field path or parser location. The subsequent type checks at lines 34–46 identify the offending entry without interpolating its value.
- **CLI.** Follow `subparsers = parser.add_subparsers(dest="command", required=True)` in `src/mnv/cli.py:37` for nested dispatch. Lines 95–106 show where the ingest guard belongs, before `lines = ingest(args.path, args.store, args.embedder)`. The handler prints a single domain error to stderr and returns 1. Flattening a raw YAML exception would still expose its input excerpt.
- **Embedder selection.** Use `src/mnv/embeddings.py:79–88` for the existing precedence convention, `selected = os.environ.get("MNV_EMBEDDER", "model2vec") if name is None else name`. The selector returns a class. Construction starts separately at lines 91–97. Configuration inspection can describe a role without constructing its backend.
- **Unit tests.** Write synthetic YAML under `tmp_path` using the file creation pattern `(data / "README.md").write_text("unrelated\n", encoding="utf-8")` in `tests/test_cli_ingest.py:48`. Isolate environment overrides per case with pytest's monkeypatch fixture.
- **Console tests.** Reuse the subprocess shape in `tests/test_cli_ingest.py:17–25` and assert streams independently as at lines 31–35. Lines 73–79 also demonstrate checking file bytes and directory contents after an invocation.

```python
return subprocess.run(
    [str(MNV), *args], cwd=cwd, env=env, capture_output=True, text=True, check=False
)
```

## Shared Patterns

The test suite's autouse fixture selects the hash embedder. Clear its environment variable in ingest tests that exercise the configured role. Keep the loader and console tests independent of model initialization and use the accepted field descriptions when checking the README table for drift.

## No Analog Found

The tracked application has no YAML configuration loader or schema-aware environment merger. Use the safe-loader approach in `32-RESEARCH.md` for those parts. For the field contract and defaults, consult CFG-001 through CFG-003 in `openspec/changes/add-providers-and-readers/specs/providers/spec.md`.
