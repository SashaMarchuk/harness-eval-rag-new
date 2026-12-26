# Audit every component against open alternatives (milestone 10)

## Why
Each part of the pipeline was chosen once and never measured against what exists today. The current eval set has 3 meetings and 20 questions and scores recall@5 of 1.00, so it cannot show that anything is better. Before new features, the project needs a harder, larger eval set and a repeatable benchmark that decides each component by numbers.

## What changes
- A larger synthetic benchmark set: many meetings, formats and languages, with hard questions and a recorded baseline that leaves headroom (BEN-001, BEN-002).
- A benchmark runner outside the package that measures quality, speed, memory and size of a configuration or a candidate component, without adding dependencies to the project (BEN-003).
- One audit per area: chunking, embeddings, vector store, lexical search and fusion, reranking, eval metrics, transcript readers and packaging (BEN-004).
- One decision report: each component is kept or replaced by the BEN-005 rule. Replacements become later milestones.
- CI split so the full suite and the benchmark gate stay within their time limits (BEN-006).

## Impact
- New `bench/` folder, `tests/eval/bench/` data and `docs/audit/`. No change to `src/mnv` behaviour and no new runtime dependency.
- CI gains a benchmark job on the hash embedder.

## Non-goals
- No replacement of any component in this milestone; the report only decides.
- No paid model service. Candidates run locally on CPU.
- No real meeting data; the set is synthetic, written for this project.
