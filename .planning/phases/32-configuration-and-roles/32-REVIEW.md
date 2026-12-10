---
phase: 32-configuration-and-roles
reviewed: 2026-12-10T12:16:04Z
depth: standard
files_reviewed: 12
files_reviewed_list:
  - AGENTS.md
  - README.md
  - openspec/config.yaml
  - pyproject.toml
  - uv.lock
  - src/mnv/cli.py
  - src/mnv/config.py
  - tests/test_cli_config.py
  - tests/test_cli_ingest.py
  - tests/test_config.py
  - tests/test_config_docs.py
  - tests/test_console_script.py
findings:
  critical: 1
  warning: 1
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

## Narrative Findings (AI reviewer)

### CR-01 · Ingest can disclose a credential after a role override

In `src/mnv/cli.py`, ingest checks only the merged roles before using the legacy embedder selector. If a file declares `MNV_EMBEDDER` as a credential and an environment override disables that role, the backend can echo the credential in its unknown-embedder diagnostic. Retain the loader's reservation of this variable through ingest selection.

### WR-01 · Malformed tagged scalars can escape the CLI error handler

In `src/mnv/config.py`, the YAML error boundary misses the built-in index and attribute exceptions PyYAML raises for malformed explicit numeric and timestamp tags. Translate these errors into the existing sanitized diagnostic for both files and scalar overrides.
