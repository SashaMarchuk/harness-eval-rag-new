from lexical_search import Adapter as Search

PACKAGES = {"bm25s": "bm25s==0.3.17"}


class Adapter(Search):
    def build_lexical(self, index, documents):
        import bm25s

        self.ids = sorted(documents)
        self.scorer = bm25s.BM25(method="lucene")
        if self.ids:
            self.scorer.index([documents[key] for key in self.ids], show_progress=False)

    def lexical_scores(self, terms):
        if not terms or not self.ids:
            return {}
        scores = self.scorer.get_scores(terms)
        return {key: float(score) for key, score in zip(self.ids, scores, strict=True) if score > 0}
