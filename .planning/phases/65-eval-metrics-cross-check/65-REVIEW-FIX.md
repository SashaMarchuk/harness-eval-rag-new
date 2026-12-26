---
phase: 65-eval-metrics-cross-check
iteration: 1
status: complete
fixed: 2
remaining: 0
---

# Metrics review fixes

The initial review in commit 8651a56 (metrics review findings) recorded two failures. Commit eab7473 (empty input handling) fixed both in the benchmark runner.

- CR-01 (empty judgments). The reference scorer now excludes these rows before library dispatch.
- CR-02 (empty rankings). The reference scorer handles judged misses before ranx attempts to sort an empty array.

The regression test checks both outputs and rejects library calls on empty inputs. The final review found no open issues. All 240 benchmark rows had judgments and hits. The trec replay matched the committed scores, fingerprints, counts, tags and sizes.
