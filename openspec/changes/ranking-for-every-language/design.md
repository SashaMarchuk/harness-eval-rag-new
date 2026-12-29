# Design: ranking for every language

## D1. Why score fusion
Bruch et al. (arXiv 2210.11934) found a tuned convex combination of normalised scores better than reciprocal rank fusion, and it needs only a few labelled questions to tune its one weight. It also lets the keyword term be switched off per item without changing the vector term.

## D2. Tuning on two sets
One set is not enough. The questions of BEN-001 share few words with their answers on purpose, so tuning on them alone picks a weight near 0 and switches keyword search off. A trial with the default embedder (recall@5):

| Ranking | BEN-001 (240 questions) | QMSum validation and test (70 real meetings, 481 questions) |
| --- | ---: | ---: |
| reciprocal rank fusion | 0.558 | 0.311 |
| convex, keyword weight 0.1 | 0.671 | 0.211 |
| convex, keyword weight 0.5 | 0.600 | 0.355 |
| convex, keyword weight 0.6 | 0.592 | 0.382 |
| convex, keyword weight 0.7 | 0.558 | 0.397 |

The weight is therefore the one from 0 to 1 in steps of 0.1 that maximises the smaller of the two mean recall@5 gains over rrf (ties: larger mean gain, then larger weight). It is tuned with 5-fold cross-validation grouped by meeting (seed 0) in each set; fold n of one set goes with fold n of the other. The default is the weight most folds picked (ties: the larger weight). QMSum is read at the pinned commit of QLT-003 and is not committed.

Tune with the cached default embedder. After selection, check only the chosen weight on the separate QMSum training split in one store. Never use this split to select weights.

Ingest all 70 validation and test meetings into one store for tuning and the quality gate. Search the entire store for every question. The folds split questions by meeting and keep all meetings searchable in every fold. The weekly QLT-003 check keeps its per-meeting stores.

## D3. Language guard
A meeting in another language than the question cannot match the question's keywords, so the weighted sum takes points from it for no reason. When the question's language and the language of an item's indexed text are known and different, the item's fused score is its normalised vector score alone, neither raised nor lowered by the keyword term. An earlier version of this design only removed the keyword term and kept the factor `1 - weight`; that lowers exactly the items it should help.

In a trial with `potion-multilingual-128M` and weight 0.5, recall@5 on the 54 cross-language questions of BEN-001 was 0.02 with reciprocal rank fusion, 0.02 with the earlier version and 0.56 with this rule. With the default English embedder the guard changes little, because its vectors do not match across languages.

The language of an item is known when the detector gives at least 0.9 for its text, the language of the question when it gives at least 0.4 (design D4 of `translate-to-english`). Only the items in the ranked lists are detected. The rule looks at the indexed text, so in english mode it only concerns text that was kept in its original language.

## D4. Decisions by the milestone 10 rule
Every quality claim uses the paired bootstrap and the decision rule of `audit-open-alternatives` design D4 (archived in milestone 10). Timings on a shared machine are noisy (the milestone 10 replay reversed a chunking cost win), so cost claims are repeated in alternating order before they count.

## D5. Embedder per language mode
The two modes need different things: in english mode all text is English and a small model is enough; in multilingual mode questions and meetings differ in language. RNK-003 therefore decides the default embedder for each mode on its own. A changed default must not break a store: when no embedder is configured (no `models` section, `--embedder` or `MNV_EMBEDDER`), a command follows the embedder that the store records, as the language mode does.

In multilingual mode a candidate qualifies when the lower bound of its recall@5 gain is above 0 on the cross-language questions of BEN-001 and the questions of BEN-007 together, and above -0.03 on QMSum; the largest gain wins, and the audit and the README name its loss on questions in the language of the meeting.

In english mode with recorded translations a candidate replaces potion-base-8M only when the lower bound of its recall@5 gain is above 0 on one of BEN-001 and QMSum and above -0.02 on the other.

Recall@5 with convex fusion at 0.5 in multilingual mode, trial by the lead before the work.

| Questions | 8M | 128M | Gain |
| --- | ---: | ---: | --- |
| BEN-001 cross-language (54) | 0.056 | 0.537 | +0.481 [+0.333, +0.630] |
| BEN-007, questions in de, es, fr, uk (60) | 0.267 | 0.700 | +0.433 [+0.283, +0.583] |
| QMSum validation and test, 70 meetings in one store (481) | 0.352 | 0.352 | +0.000 [-0.022, +0.023] |
| BEN-001 without cross-language (186) | 0.742 | 0.656 | -0.086 [-0.134, -0.043] |

One rule over all questions keeps the small model in multilingual mode, because most questions of BEN-001 are in the language of the meeting; the mode exists for the others.

After potion-base-32M passed the first English rule and before measuring the training split, the lead added one condition. A candidate with a larger download than potion-base-8M must also have a lower bound above 0 on the QMSum training split in one store.

The lead measured 1,095 questions against all 162 training meetings in one store with convex fusion at 0.5. Recall@5 was 0.3651 for 8M and 0.3642 for 32M. The gain was -0.0009 [-0.0114, +0.0096]. The store files were 118 MB and 240 MB respectively. The larger model has 512 dimensions and a 125 MB download against 30 MB. The condition is not met. English keeps potion-base-8M and multilingual uses potion-multilingual-128M.
