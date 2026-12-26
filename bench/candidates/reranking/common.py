from dataclasses import replace

from candidates.embeddings.current import Adapter as Retrieval

from mnv.answer import _rank
from mnv.config import load_config
from mnv.find import find


class Pool(Retrieval):
    def query(self, text):
        hits = find(self.stores, text, self.filters, 20, role=self.role)
        return [
            (hit.meeting_id, *self.positions[hit.item_type, hit.item_id])
            for hit in self.rank(text, hits)
        ]


class Baseline(Pool):
    def build(self, meetings, index):
        super().build(meetings, index)
        config = load_config()
        self.config = replace(config, answer=replace(config.answer, rerank="off"))

    def rank(self, text, hits):
        return _rank(self.config, text, hits)[0]
