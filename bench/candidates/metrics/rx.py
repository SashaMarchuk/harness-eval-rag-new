import ranx
from candidates.metrics.current import Adapter as Ranking
from candidates.metrics.projection import project

PACKAGES = {"ranx": "ranx==0.3.21"}


class Adapter(Ranking):
    def score(self, relevant, hits, cutoffs):
        gold, run = project(relevant, hits)
        metrics = ["recall@5-l1", "recall@10-l1", "mrr@10-l1", "ndcg@10"]
        scores = ranx.evaluate(gold, run, metrics)
        return {key.removesuffix("-l1"): value for key, value in scores.items()}
