# Design: ranking for every language

## D1. Why score fusion
Bruch et al. (arXiv 2210.11934) found a tuned convex combination of normalised scores better than reciprocal rank fusion, and it needs only a few labelled questions to tune its one weight. It also lets the keyword term be switched off per item without changing the vector term.

## D2. Tuning without leaking
The weight is tuned with 5-fold cross-validation grouped by meeting (seed 0) on the BEN-001 set: each fold picks the weight from 0 to 1 in steps of 0.1 that maximises mean recall@5 on the other folds, and is scored on its own questions. The default is the weight most folds picked (ties: the larger weight, keeping keyword search). The milestone 10 tuning used the saturated 20-question set, where every weight tied, so its weight 0 is not used.

## D3. Language guard
Keyword matches across languages are almost always accidents (names, numbers). The keyword term of an item counts only when the question's detected language equals the language of the item's indexed text (in english mode, TRN-003, all indexed text is English, so the guard never fires there), or when either detection is not confident; this keeps names and numbers useful within a language.

## D4. Decisions by the milestone 10 rule
Every quality claim uses the paired bootstrap and the decision rule of `audit-open-alternatives` design D4 (archived in milestone 10). Timings on a shared machine are noisy (the milestone 10 replay reversed a chunking cost win), so cost claims are repeated in alternating order before they count.
