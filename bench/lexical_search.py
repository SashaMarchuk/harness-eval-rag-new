"""Shared single-store ranking and tuning for the lexical audit."""
import os
import tempfile
from contextlib import closing
from pathlib import Path

import numpy as np
from candidates.embeddings.current import Adapter as Reference
from run import ROOT, evaluate, read_gold

from mnv.embeddings import MODEL_ID, REVISION
from mnv.find import (
    bm25_scores,
    check_store_embedder,
    hits_for_store,
    load_candidates,
    merge_hits,
    open_find_store,
    open_store_embedder,
)
from mnv.terms import keyword_tokens


class Adapter(Reference):
    def build(self, meetings, index):
        super().build(meetings, index)
        self.ref = self.stores[0]
        with closing(open_find_store(self.ref)) as conn:
            loaded = load_candidates(conn, self.filters)
        self.candidates = {key: item for key, (item, _) in loaded.items()}
        self.embeddings = {key: vector for key, (_, vector) in loaded.items()}
        self.build_lexical(index, {
            key: keyword_tokens(item.text) for key, item in self.candidates.items()
        })

    def build_lexical(self, index, documents):
        pass

    def lexical_scores(self, terms):
        with closing(open_find_store(self.ref)) as conn:
            return bm25_scores(conn, terms, self.filters)

    def rank(self, lexical, vector):
        hits = hits_for_store(self.ref.collection, self.candidates, lexical, vector)
        return [hit.item_id for hit in merge_hits(hits, 10)]

    def query(self, text):
        label = f"store {self.ref.store_dir.as_posix()}"
        with closing(open_find_store(self.ref)) as conn:
            check_store_embedder(conn, role=self.role, label=label)
            with open_store_embedder(conn, role=self.role, label=label) as backend:
                query = backend.embed_query(text)
        scores = self.lexical_scores(keyword_tokens(text))
        lexical = {key: score for key, score in scores.items() if key in self.candidates}
        vector = {key: float(np.dot(value, query)) for key, value in self.embeddings.items()}
        return [
            (item.meeting_id, *self.positions[item.item_type, key])
            for key in self.rank(lexical, vector)
            for item in [self.candidates[key]]
        ]


def tune(adapter, meetings, gold):
    grid = {}
    for step in range(11):
        adapter.weight = step / 10
        with tempfile.TemporaryDirectory() as temp:
            result = evaluate(adapter, meetings, Path(temp) / "index", gold, [])
        grid[adapter.weight] = result["metrics"]["recall@5"]
    return grid, max(grid, key=grid.get)


def main():
    from importlib import import_module

    if os.getenv("MNV_EMBEDDER") == "model2vec":
        from huggingface_hub import try_to_load_from_cache

        if os.getenv("HF_HUB_OFFLINE") != "1":
            raise SystemExit("Set HF_HUB_OFFLINE=1")
        for filename in ("config.json", "tokenizer.json", "model.safetensors"):
            cached = try_to_load_from_cache(MODEL_ID, filename, revision=REVISION)
            if not isinstance(cached, str) or not Path(cached).is_file():
                raise SystemExit(f"Missing pinned {filename}")
    elif os.getenv("MNV_EMBEDDER") != "hash":
        raise SystemExit("Select hash or model2vec")
    gold = read_gold(ROOT / "tests/eval/retrieval-gold.jsonl")
    if len(gold) != 20 or len({row["qid"] for row in gold}) != 20:
        raise SystemExit("Expected 20 distinct tuning questions")
    adapter = import_module("candidates.lexical-fusion.convex").Adapter()
    print(tune(adapter, ROOT / "data", gold))


if __name__ == "__main__":
    main()
