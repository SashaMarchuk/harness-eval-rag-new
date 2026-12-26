# Phase 60 | Chunking audit

Read the change's proposal, design, task group 3 and benchmark spec. The runner in bench/run.py loads a file by name. It reads PACKAGES with ast.literal_eval before importing the adapter. The default set is tests/eval. Pass --set tests/eval/bench explicitly. The runner times build and query and calculates installed bytes from declared distributions.

The embeddings/current.py adapter already calls ingest with the configured layers and uses find and _positions for spans. Reuse it for the reference. src/mnv/layers.py imports build_windows directly. A scoped patch at that lookup during ingest can isolate the experiment. Preserve Window.records, speaker metadata and the downstream segment logic. Check src/mnv/windows.py for split turns and overlap. Avoid changing the production package.

bench/compare.py pairs by qid and sorts measurements. Its display rounds intervals and percentages. Check decisions against full precision and show any rounding ambiguity. Zero reference cost gives undefined. Keep run metadata alongside the reports in the audit, since compare expects the runner's schema.

Use the operator's ranking order from the ticket. Record every eligible candidate, then rank by descending recall@5 lower bound, descending largest qualifying relative reduction, then ascending candidate name. Show the tie-break and separate fresh repeat costs from the original decision inputs.

## Package Legitimacy Audit

Checked registry JSON metadata on 2026-12-26. Confirm the resolved wheels, APIs, licenses and dependency closure at execution. Use local model inputs only.

| Package | Version | Registry | License | Releases | Latest upload | Status |
|---|---|---|---|---:|---|---|
| semchunk | 4.1.1 | https://pypi.org/pypi/semchunk/json | MIT | 36 | 2026-06-13 | Verified |
| pysbd | 0.3.4 | https://pypi.org/pypi/pysbd/json | MIT | 15 | 2021-02-11 | Verified |
| chonkie | 1.7.0 | https://pypi.org/pypi/chonkie/json | MIT | 62 | 2026-07-07 | Verified |

Check the older pysbd release against the project's Python version. Check chonkie's NumPy constraint against the shared environment. Keep the same embedding and scoring dependencies across runs. For repeated text, track offsets in order. Check zero-based record membership and stored gold positions separately.
