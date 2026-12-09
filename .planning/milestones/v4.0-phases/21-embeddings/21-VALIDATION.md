---
phase: "21"
slug: embeddings
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-12-09"
---

# Phase 21 validation

Use EMB-001 and EMB-002 in the [embeddings delta](../../../openspec/changes/add-layered-embeddings/specs/embeddings/spec.md). The #44 working brief is checked below. All execution results start pending.

## Test infrastructure and sampling

Pytest uses `pyproject.toml` and the existing CI runs `uv sync --locked`, `uv run ruff check .` and `uv run pytest` on Python 3.11. Run the focused command after each task and the offline CI commands after each wave. The selection and ranking checks run after the marked test exists. Measure the focused run at execution, with a target below 60 seconds.

| Task | Wave | Source | Threat ref | Automated check | Evidence pending |
|---|---|---|---|---|---|
| 21-01-01 | 1 | EMB-001, proposal Impact | T-21-01, T-21-SC | `uv lock --check`, `uv sync --locked`, `uv run pytest -q tests/test_embeddings.py::test_hash_vector` | Lock, identity and independent vector oracle |
| 21-01-02 | 1 | EMB-001, EMB-002, D3 | T-21-01, T-21-02 | `MNV_EMBEDDER=model2vec HF_HUB_OFFLINE=0 uv run pytest -q tests/test_embeddings.py tests/test_ci_workflow.py` | Test environment, batch edges and fresh-process equality |
| 21-02-01 | 2 | EMB-001, EMB-002, D2 | T-21-03, T-21-04 | `uv run pytest -q tests/test_embeddings.py` and `HF_HUB_OFFLINE=1 uv run pytest -m model` | Real factory precedence and errors, pinned loader call trace, actual ranking |
| 21-02-02 | 2 | #44 docs and checks, EMB-002 | T-21-02 | Documentation comparison, marker selection and offline CI commands below | All three documents, distinct selections, complete suite, PR result |

**Wave 0 coverage.** Pytest and Ruff already exist. Write the first red test in 21-01-01, create the fixture in 21-01-02, then add the model test in 21-02-01 before running the two-mode collection gate. A selected model test with missing weights is a failed run.

## Offline CI replay

On the project Mac, run from the checkout with the uv package cache provisioned. This applies the CI commands to a fresh Hugging Face cache and denies network access for those commands and their children. Use an equivalent network-disabled environment on Linux.

```sh
(
  set -eu
  cache_dir=$(mktemp -d)
  trap 'rm -rf "$cache_dir"' EXIT
  export HF_HOME="$cache_dir" HF_HUB_CACHE="$cache_dir/hub" HUGGINGFACE_HUB_CACHE="$cache_dir/hub"
  export UV_OFFLINE=1 HF_HUB_OFFLINE=1
  sandbox-exec -p '(version 1) (allow default) (deny network*)' sh -ec '
    uv sync --locked
    uv run ruff check .
    uv run pytest
  '
  test -z "$(find "$cache_dir" -type f -print -quit)"
)
```

The ordinary suite must pass from this cold model cache. Verify the positive hash oracle, zero rows, ordered batches and fresh-process comparison all executed. For the model failure test in 21-02-01, set both HF cache variables and HF_HOME to the temporary paths in the child environment before importing the HF client. Pass the explicit model selection. Assert the typed error has one line naming the model. A warm cache elsewhere must not satisfy the lookup.

## Marker selection and quality run

Run the following assertion with the normal uv environment. It checks collected node IDs so a successful collection with the wrong selection cannot pass.

```sh
UV_OFFLINE=1 uv run python - <<'PY'
import subprocess
import sys

def selected(*args):
    output = subprocess.check_output(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", *args], text=True
    )
    return {line.strip() for line in output.splitlines() if "::" in line}

ordinary, model = selected(), selected("-m", "model")
ranking = "tests/test_embeddings_model.py::test_real_model_ranks_paraphrase"
assert "tests/test_embeddings.py::test_hash_vector" in ordinary
assert ranking in model and ranking not in ordinary
assert ordinary.isdisjoint(model)
PY
```

With the approved snapshot already cached, export `HF_HUB_OFFLINE=1` and `UV_OFFLINE=1` in the shell and run `uv run pytest -m model`. Capture the command and actual pytest result for the ticket's PR description per change tasks.md. Confirm the selected ranking test used the real encoder on the exact triple in EMB-002 and asserted strictly higher cosine. Collection, a double, and a skip each provide insufficient evidence for this check.

## Documentation comparison

The #44 ticket worker owns the single `openspec/config.yaml` metadata edit outside GSD. Apply it within the ticket, preserve the rest of the YAML, then run this read-only check from the repo root. The README and context line should use the named backend and the terms exercised below. Compare both against the full policy in the proposal for first real use, offline tests and the marker exception. Inspect `git diff -- openspec/config.yaml` while the change is uncommitted, or the corresponding commit diff.

```sh
python3 - <<'PY'
from pathlib import Path

proposal = Path("openspec/changes/add-layered-embeddings/proposal.md").read_text()
rule = next(line.removeprefix("  > ") for line in proposal.splitlines()
            if line.startswith("  > Keep it small and deterministic"))
assert "- " + rule in Path("AGENTS.md").read_text().splitlines()
readme = Path("README.md").read_text().casefold()
config = Path("openspec/config.yaml").read_text().splitlines()
context = config[config.index("context: |") + 1].casefold()
for document in (readme, context):
    for term in ("model2vec", "hash", "hugging face", "no api keys", "paid services"):
        assert term in document, term
assert "plus layered embeddings in a local duckdb store" in context
assert "bm25" in context
for command in ("uv sync", "uv run pytest", "uv run pytest -m model", "uv run ruff check ."):
    assert command in readme, command
PY
```

## Phase 24 integration handoff

The CLI currently dispatches `index`, `search` and `serve`. Ticket #47 owns the real ingest entry point. Use the Phase 21 production selector and error type there. In `tests/test_cli_ingest.py`, invoke the installed `mnv` in a temporary working directory with a real transcript path and a fresh store directory for each subprocess.

| Phase 24 subprocess | Required observation |
|---|---|
| `mnv ingest data --embedder bert` | Nonzero usage failure on stderr before model or store creation. |
| `MNV_EMBEDDER=model2vec mnv ingest data --embedder hash` with a cold offline cache | Exit 0. Read `store_info.embedder` by its key and verify `hash-256-v1`. Repeat using only `MNV_EMBEDDER=hash`. |
| `mnv ingest data --embedder model2vec` with `MNV_EMBEDDER=hash`, `HF_HUB_OFFLINE=1` and fresh HF_HOME/HF_HUB_CACHE | Exit 1, exactly one stderr line naming `minishlab/potion-base-8M`, and no `index/layers.duckdb`. Repeat with flag and MNV_EMBEDDER both absent to cover the runtime default. |

Check an existing store's backend identity before model initialization per STO-002. Phase 25 selects the query backend from the stored identity per SEM-001. These consumers have separate roadmap tickets. Library-level checks from Phase 21 do not close their command scenarios.

## Source coverage

| Source | Item | Plan or owner | Planned evidence |
|---|---|---|---|
| GOAL | Ticket #44, working-brief checks | 21-01, 21-02 and #44 metadata worker | Hash oracle, offline CI replay, selection, pin, document comparison |
| REQ | EMB-001 | 21-01 and 21-02 | Hash data, real adapter and selector. Phase 24 owns the subprocess checks above. |
| REQ | EMB-002 | 21-01 and 21-02 | Fixture, marker selection, cold-cache error, ranking and PR evidence. Phase 24 owns CLI error rendering. |
| RESEARCH | Interface, reuse of tokenizer, package/lock compatibility, loader allowlist and lazy imports | 21-01-01 and 21-02-01 | Real entry points, independent oracle and loader boundary tests |
| RESEARCH | Test isolation, CLI ownership and documentation ownership | 21-01-02 and 21-02-02 | Network denial, both collections, three-document check, CLI handoff |
| CONTEXT | No Phase 21 CONTEXT.md or deferred decisions | Active proposal and design D2/D3/D7 supply the technical choices | Canonical references in both plans |

## Sign-off

- [ ] Each task command and its observed result are recorded.
- [ ] The default suite and CI checks passed in the isolated environment.
- [ ] The model test was selected explicitly, executed and its result recorded for the PR.
- [ ] All three document comparisons passed, including the ticket worker's metadata edit.
- [ ] The Phase 24 handoff is recorded with the remaining command checks.
