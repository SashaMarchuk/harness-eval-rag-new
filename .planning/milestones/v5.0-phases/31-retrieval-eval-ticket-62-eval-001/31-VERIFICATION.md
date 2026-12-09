---
phase: 31-retrieval-eval-ticket-62-eval-001
verified: 2026-12-09T18:05:20Z
status: passed
score: 5/5 must-haves verified
behavior_unverified: 0
overrides_applied: 0
covered_files: [".github/workflows/ci.yml", ".planning/phases/31-retrieval-eval-ticket-62-eval-001/31-01-PLAN.md", ".planning/phases/31-retrieval-eval-ticket-62-eval-001/31-01-SUMMARY.md", "pyproject.toml", "src/mnv/cli.py", "src/mnv/embeddings.py", "src/mnv/eval.py", "src/mnv/semantic.py", "src/mnv/store.py", "tests/eval/retrieval.json", "tests/test_cli_semantic.py", "tests/test_embeddings.py", "tests/test_eval.py"]
covered_digest: "v4:sha256:eb44fc199b15e15e7a7137d4d9819ffbe093bb634cfad527ae7750c6160010b6"
---

# Phase 31 retrieval eval verification

## Corrective worker validation and prepared PR evidence

The independent validator found 60 model loads and 8,577 bytes of progress on stderr at `883d848`. The [owner's follow-up](https://github.com/SashaMarchuk/harness-eval-rag-new/issues/62#issuecomment-7557726388) was exercised on code commit `348aab6`. The default regression counts backend construction and query encoding while checking all three layer cutoffs. The opt-in console regression uses the installed entry point and checks both streams, including the diagnostic from an empty offline cache.

| Installed eval on a fresh sample store | Exit | Stdout bytes | Stderr bytes | utterance_hit@5 | segment_hit@3 | meeting_hit@1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cached model2vec, default paths | 0 | 62 | 0 | 0.95 | 1.00 | 0.80 |
| Hash | 0 | 62 | 0 | 0.80 | 0.90 | 0.75 |

The cached revision was `bf8b056651a2c21b8d2565580b8569da283cab23`. Reproduce the default-path check from the worktree root:

```sh
set -eu
root=$PWD
work=$(mktemp -d "$root/.verify62.XXXXXX")
trap 'rm -r -- "$work"' EXIT
cd "$work"
mkdir -p tests/eval
cp "$root/tests/eval/retrieval.json" tests/eval/
export HF_HUB_OFFLINE=1
unset HF_HUB_DISABLE_PROGRESS_BARS
"$root/.venv/bin/mnv" ingest "$root/data" --embedder model2vec
"$root/.venv/bin/mnv" eval >eval.out 2>eval.err
test ! -s eval.err
printf '%s\n' 'utterance_hit@5: 0.95' 'segment_hit@3: 1.00' 'meeting_hit@1: 0.80' | cmp - eval.out
```

Locked offline sync and Ruff passed. Default pytest passed 558 tests with 4 model tests deselected. The offline model suite passed all 4.

## Initial phase verification (historical)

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

## Milestone closeout verification

Verified on merged `main` at `1fe57a5e8ed5b793fc520fe99b43bc4978063e84`. Implementation PR #65 is merged. The milestone integration review traced EVAL-001 through `tests/test_eval.py` and the installed CLI reproduction for both backends. Locked offline sync, Ruff, 726 default tests and four opt-in model tests passed. See the v5.0 milestone audit for the cross-phase evidence.

The phase-level evidence above was recorded on `2026-12-09T16:19:46Z` with fingerprint `v4:sha256:74d18ea7e9f0837a1ce1f640e669a362af3238433a1b74bb1fa0525fe76d820e`.
