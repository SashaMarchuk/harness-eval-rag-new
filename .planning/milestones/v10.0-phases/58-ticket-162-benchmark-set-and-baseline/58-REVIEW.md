---
phase: 58-ticket-162-benchmark-set-and-baseline
reviewed: 2026-12-26T08:23:02Z
depth: standard
files_reviewed: 45
files_reviewed_list:
  - docs/audit/baseline.json
  - tests/eval/bench/README.md
  - tests/eval/bench/answer-gold.jsonl
  - tests/eval/bench/meetings/baeckerei.txt
  - tests/eval/bench/meetings/book-counter.json
  - tests/eval/bench/meetings/bottle-plant.txt
  - tests/eval/bench/meetings/brass-rehearsal.srt
  - tests/eval/bench/meetings/canal-lock.txt
  - tests/eval/bench/meetings/ceramic-line.txt
  - tests/eval/bench/meetings/ceramica.txt
  - tests/eval/bench/meetings/clay-studio.txt
  - tests/eval/bench/meetings/costumes.vtt
  - tests/eval/bench/meetings/faros.srt
  - tests/eval/bench/meetings/glass-show.json
  - tests/eval/bench/meetings/harbor-east.srt
  - tests/eval/bench/meetings/harbor-west.vtt
  - tests/eval/bench/meetings/hill-radio.txt
  - tests/eval/bench/meetings/huerto.json
  - tests/eval/bench/meetings/ice-core.srt
  - tests/eval/bench/meetings/indoor-league.json
  - tests/eval/bench/meetings/kanu.txt
  - tests/eval/bench/meetings/lamp-assembly.vtt
  - tests/eval/bench/meetings/library-loans.txt
  - tests/eval/bench/meetings/market-stall.vtt
  - tests/eval/bench/meetings/mural-planning.vtt
  - tests/eval/bench/meetings/north-garden.txt
  - tests/eval/bench/meetings/oak-school.txt
  - tests/eval/bench/meetings/orchard-frost.json
  - tests/eval/bench/meetings/otter-count.vtt
  - tests/eval/bench/meetings/pine-school.json
  - tests/eval/bench/meetings/pottery-kiln.srt
  - tests/eval/bench/meetings/reef-dive.txt
  - tests/eval/bench/meetings/river-relay.srt
  - tests/eval/bench/meetings/roof-solar.json
  - tests/eval/bench/meetings/ruches.txt
  - tests/eval/bench/meetings/shadow-puppets.txt
  - tests/eval/bench/meetings/shoe-shop.srt
  - tests/eval/bench/meetings/south-garden.vtt
  - tests/eval/bench/meetings/sternwarte.json
  - tests/eval/bench/meetings/swim-trials.txt
  - tests/eval/bench/meetings/trail-cycling.txt
  - tests/eval/bench/meetings/velos.srt
  - tests/eval/bench/meetings/winter-shelter.vtt
  - tests/eval/bench/retrieval-gold.jsonl
  - tests/test_benchmark.py
findings:
  critical: 1
  warning: 1
  info: 0
  total: 2
  necessity: 0
status: issues_found
---

# Phase 58 benchmark code review

## Summary

Reviewed the benchmark data, test helpers and baseline against BEN-001 and BEN-002. Several queries can penalize correct retrieval.

## Narrative Findings (AI reviewer)

### CR-01: BLOCKER — Ambiguous distractor questions

**File:** `tests/eval/bench/retrieval-gold.jsonl:5,28,34`

**Issue:** Both ferry transcripts give the first crossing price at position 5. The question omits the direction and credits only the western ferry. Both gardens give a gathering point at position 4. The two questions use interchangeable terms for volunteers and their meeting place. Each credits only one garden.

**Fix:** Specify west for the fare and name each garden in its gathering question. Recheck paraphrase overlap and measure both baselines again.

### WR-01: WARNING — Evidence answers a different question

**File:** `tests/eval/bench/retrieval-gold.jsonl:99,111,220`

**Issue:** The rehearsal transcript marks a breath without naming a singer. The puppet transcript proposes asking a librarian to narrate the first act. It gives no confirmed reader for an introduction. The bicycle clinic gives the location of the inner tubes at the bakery without naming a custodian.

**Fix:** Ask where the breath mark goes, who the speaker plans to ask to narrate the opening act and where the tubes are waiting. Rerun both evaluations after editing.
