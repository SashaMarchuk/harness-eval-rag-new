---
phase: 31-retrieval-eval-ticket-62-eval-001
verified: 2026-12-09T15:46:00Z
status: passed
score: 5/5 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".github/workflows/ci.yml", ".planning/phases/31-retrieval-eval-ticket-62-eval-001/31-01-PLAN.md", ".planning/phases/31-retrieval-eval-ticket-62-eval-001/31-01-SUMMARY.md", "pyproject.toml", "src/mnv/cli.py", "src/mnv/eval.py", "src/mnv/semantic.py", "src/mnv/store.py", "tests/eval/retrieval.json", "tests/test_eval.py"]
covered_digest: "v4:sha256:05075aca3018ffe230610c40e26787cff673cd51ca9449231124ef91ed0ff9a7"
---

# Phase 31 retrieval eval verification

Initial verification of ticket 62 at `1919925`. The plan and roadmap map this phase to [EVAL-001](../../../openspec/changes/add-mcp-retrieval/specs/retrieval-eval/spec.md).

| Check | Status | Observed evidence |
| --- | --- | --- |
| Ordered fixture | Verified | `test_fixture_matches_canonical_questions` compared all 20 JSON entries against the numbered OpenSpec list in order, including exact question strings, utterance IDs, and meeting prefixes. |
| Installed CLI and output | Verified | The two console tests invoked the installed executable with default paths, a different question file, and a different store. They checked exit status 0, label order, two-decimal precision and exact three-line output. The one-question file produced three 1.00 rates on the full store and three 0.00 rates on the partial store. |
| Independent layer rankings | Verified | `evaluate` calls `semantic_search` for each question and layer. The ranker reads the backend from DuckDB, orders by descending similarity then item ID, and slices by limit. The evaluator reads each target utterance’s stored parent and divides the three hit counts by the row count. `test_layer_cutoffs_stored_parent_and_partial_store` passed with distinct rates of 2/4, 1/4 and 3/4. |
| Hash and pinned model gates | Verified | Default CI invokes `uv run pytest`. The default eval tests exercised hash with a conflicting environment selection and excluded the model test. The separately selected model test passed offline. The assertions compare unrounded utterance and segment rates against 0.70/0.80 for hash and 0.85/0.90 for model2vec. Both tests leave the meeting rate informational. |
| PR validation evidence | Verified | Both fresh-store CLI measurements reproduced all six values and the commands in the execution summary’s [Validation section](31-01-SUMMARY.md#validation). The shipping step owns placing them in the PR description. |

## Commands and measurements

`uv run pytest -q tests/test_eval.py` reported 13 passed and 1 deselected. `HF_HUB_OFFLINE=1 uv run pytest -q -m model tests/test_eval.py::test_model2vec_thresholds` reported 1 passed. The model loader used the cached `minishlab/potion-base-8M` revision `bf8b056651a2c21b8d2565580b8569da283cab23`.

```sh
set -e
evaldir=$(mktemp -d "$PWD/.verify31.XXXXXX")
trap 'rm -r -- "$evaldir"' EXIT
for backend in hash model2vec; do
    HF_HUB_OFFLINE=1 uv run mnv ingest data --embedder "$backend" --store "$evaldir/$backend"
    HF_HUB_OFFLINE=1 uv run mnv eval --store "$evaldir/$backend"
done
```

Both ingests and both evaluations exited 0. Each store contained three sample meetings, 28 utterances, and six segments.

| Backend | utterance_hit@5 | segment_hit@3 | meeting_hit@1 |
| --- | ---: | ---: | ---: |
| hash | 0.80 | 0.90 | 0.75 |
| model2vec | 0.95 | 1.00 | 0.80 |

## Artifact and wiring checks

GSD confirmed all four declared artifacts exist. Its key-link scanner recognized the fixture reference. Source inspection and runtime tests verified the three Python imports it missed. The handler passes both CLI paths to `mnv.eval.evaluate`, which uses `mnv.store.STORE_FILE` for the read-only parent lookup and `mnv.semantic.semantic_search` to score stored embeddings. The CLI prints the resulting rates. The changed files had no unresolved debt markers. No standalone probe or human check was declared.
