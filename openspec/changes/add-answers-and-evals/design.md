# Design: answers and per-stage evals

## Context
Builds on milestones 6 to 8. Everything stays testable offline with fake providers, scripted judges and recorded replies.

## D1. Answers: cited claims, support checks, abstention
- The answer model returns claims, each with the ids of the retrieved items it relies on. A claim without a valid citation is marked without any model call. This makes "every claim cited" mechanical instead of a prompt hope.
- Support checks use the `classify` contract (question and text to a probability), so a yes/no classifier service, a chat model, or a local NLI model can do it. Vectara's HHEM-2.1-Open (Apache-2.0, about 0.1B parameters) is English-only, so the README must say that a support model has to cover the transcripts' languages.
- Reranking is optional and uses the `classify` role asked whether a passage helps answer the question (pointwise relevance, as Qwen3-Reranker does); there is no standard rerank API to target.
- Abstention cannot use the fused score: reciprocal rank fusion depends only on ranks, so the top hit of any query scores about 1/61 + 1/61. The answer abstains when no hit has a keyword match and the best vector score is below a threshold tuned per embedder, when the best classify relevance is low, or when the model cites nothing.

## D2. Evals per stage, without an eval library
- Retrieval metrics follow BEIR / pytrec_eval definitions (recall@k, MRR, nDCG). Answer faithfulness follows the ragas definition (supported claims over claims), re-implemented so ragas is not a dependency; context precision here is the plain share of relevant passages sent (ragas weights it by rank); answer relevancy is dropped (it needs extra generations and an embedder and adds little). No standard exists for meeting extraction; we define type match plus utterance-range overlap with one-to-one matching, then precision, recall and F1.
- Gold evidence is written as utterance ranges, not window ids, so a gold file survives re-chunking.
- LLM judges are not deterministic even at temperature 0, so CI replays recorded replies of every chat role and checks the arithmetic with a scripted judge; only retrieval runs live (with the `hash` embedder).
- CI thresholds are not invented: the ticket first measures retrieval on the committed gold file, then sets each threshold 2 questions below the measured value, as milestone 5 did.
