import ir_measures as ir
from candidates.metrics.current import Adapter as Ranking
from candidates.metrics.projection import project

PACKAGES = {
    "ir_measures": "ir-measures==0.4.3",
    "pytrec_eval": "pytrec-eval-terrier==0.5.11",
}


class Adapter(Ranking):
    def score(self, relevant, hits, cutoffs):
        gold, run = project(relevant, hits)
        measures = {
            "recall@5": ir.R(rel=1) @ 5,
            "recall@10": ir.R(rel=1) @ 10,
            "mrr@10": ir.RR(rel=1) @ 10,
            "ndcg@10": ir.nDCG @ 10,
        }
        scores = ir.calc_aggregate(list(measures.values()), gold, run)
        return {name: scores[metric] for name, metric in measures.items()}
