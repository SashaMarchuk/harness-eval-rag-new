---
status: passed
---

# Corrective worker verification

GSD quick plan check covered the owner comment, EVAL-001 references, the failed verdict and the offline checks. The command-path probe reported zero blockers or warnings.

| Command | Result |
| --- | --- |
| `uv sync --locked --offline` | 41 packages resolved, 38 checked |
| `uv run --offline ruff check .` | All checks passed |
| `uv run --offline pytest -q tests/test_eval.py` | 13 passed, 2 deselected |
| `uv run --offline pytest` | 558 passed, 4 deselected |
| `HF_HUB_OFFLINE=1 uv run --offline pytest -m model` | 4 passed, 558 deselected |
| `git diff --check` | Passed |

The installed eval ran offline with default paths on a freshly ingested model store. The byte comparison matched 0.95, 1.00 and 0.80 in the prescribed format. Stderr was empty and the exit status was 0. The empty-cache subprocess returned 1 and reported the pinned model's load error on stderr. The hash store reproduced 0.80, 0.90 and 0.75. See [phase 31 verification](../../phases/31-retrieval-eval-ticket-62-eval-001/31-VERIFICATION.md) for the reproducible PR evidence.
