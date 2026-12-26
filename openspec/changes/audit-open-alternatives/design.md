# Design: benchmark and audit

## D1. Why a new set first
The milestone 9 set is saturated (recall@5 = 1.00), so no candidate can score higher. The new set must leave headroom: the default configuration must score recall@5 at or below 0.85 on it. A set where the default already scores higher is not hard enough and is extended first.

## D2. Synthetic, varied, reproducible
Meetings are written for this project (no real data), spread over the readers the project supports and over several languages, with distractor meetings on near topics. Questions are written as a user would ask them, many without the words of the answer. Gold evidence uses utterance ranges (EVAL-003), so it survives re-chunking.

## D3. Candidates stay out of the project
A candidate runs through `uv run --with <package>` from `bench/`, so `pyproject.toml` and `uv.lock` do not change during the audit. A winning candidate becomes a later ticket that adds it properly.

## D4. A number, not an opinion
Quality differences are judged with a paired bootstrap over questions (10,000 resamples, fixed seed) on the gain in recall@5 over the current component. A candidate wins on quality only when the lower bound of the 95% interval is above zero. It wins on cost only when it is non-inferior, meaning the lower bound is above -0.02, and it is at least 30% better on build time, query p95, peak memory or install size. Everything else keeps the current component.

## D5. Offline and honest
Tests and CI never download weights. Real-model benchmark runs are manual, on cached weights, and their machine, versions and date are recorded next to each number. What was not measured is written as not measured.
