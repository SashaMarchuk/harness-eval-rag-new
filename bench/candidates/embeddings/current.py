import os
from contextlib import closing

from mnv.config import load_config
from mnv.find import Filters, find, open_find_store, resolve_stores
from mnv.retrieval_eval import _positions
from mnv.store import ingest

PACKAGES = {}


class Adapter:
    def build(self, meetings, index):
        config = load_config()
        self.settings = config.search
        self.role = config.models["embed"]
        embedder = os.getenv("MNV_EMBEDDER") or self.role.provider or "hash"
        if embedder not in {"hash", "model2vec"}:
            raise ValueError("select a local embedder")
        ingest(meetings, index, embedder, role=self.role, layers=config.layers)
        self.stores = resolve_stores(config, store=index)
        self.filters = Filters()
        with closing(open_find_store(self.stores[0])) as conn:
            self.positions = _positions(conn, self.filters.types)

    def query(self, text):
        hits = find(self.stores, text, self.filters, 10, role=self.role, settings=self.settings)
        return [
            (hit.meeting_id, *self.positions[hit.item_type, hit.item_id])
            for hit in hits
        ]
