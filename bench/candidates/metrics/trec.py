import pytrec_eval
from candidates.metrics.current import Adapter as Ranking
from candidates.metrics.projection import project

PACKAGES = {"pytrec_eval": "pytrec-eval-terrier==0.5.11"}


class Adapter(Ranking):
    def score(self, relevant, hits, cutoffs):
        gold, run = project(relevant, hits[:10])
        evaluator = pytrec_eval.RelevanceEvaluator(
            gold, {"recall.5,10", "recip_rank", "ndcg_cut.10"}, relevance_level=1
        )
        scores = evaluator.evaluate(run)["q"]
        return {
            "recall@5": scores["recall_5"],
            "recall@10": scores["recall_10"],
            "mrr@10": scores["recip_rank"],
            "ndcg@10": scores["ndcg_cut_10"],
        }
