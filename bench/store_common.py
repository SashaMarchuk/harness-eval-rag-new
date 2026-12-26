"""Window vector indexes with shared ingestion, keyword search and span mapping."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import numpy as np
from candidates.store.current import Adapter

from mnv.find import (
    bm25_scores,
    hits_for_store,
    load_candidates,
    merge_hits,
    open_find_store,
    store_ref,
)
from mnv.semantic import check_store_embedder, open_store_embedder
from mnv.store import STORE_FILE
from mnv.terms import keyword_tokens


def matches_reference(reference, candidate):
    def quality(report):
        return (
            report["n"], report["excluded"], report["metrics"], report["tags"],
            sorted(report["rows"], key=lambda row: row["qid"]),
        )

    return quality(reference) == quality(candidate)


class NativeAdapter(Adapter):
    def build(self, meetings, index):
        index.mkdir()
        self.ref = store_ref(index)
        with TemporaryDirectory() as temp:
            source = Path(temp) / "staging"
            super().build(meetings, source)
            with closing(open_find_store(self.stores[0])) as conn:
                loaded = load_candidates(conn, self.filters)
            self.keys = list(loaded)
            vectors = np.asarray([vector for _, vector in loaded.values()], dtype=np.float32)
            self.build_index(index, vectors)

            # Persist only the shared query data. The native index owns the window vectors.
            with closing(duckdb.connect(str(index / STORE_FILE))) as conn:
                path = str(source / STORE_FILE).replace("'", "''")
                conn.execute(f"ATTACH '{path}' AS staging (READ_ONLY)")
                for table in ("store_info", "terms", "term_docs", "meetings", "windows", "utterances"):
                    columns = "*"
                    if table in ("meetings", "windows", "utterances"):
                        columns = "* REPLACE (NULL AS embedding)"
                    conn.execute(f"CREATE TABLE {table} AS SELECT {columns} FROM staging.{table}")

    def query(self, text):
        with closing(open_find_store(self.ref)) as conn:
            label = f"store {self.ref.store_dir.as_posix()}"
            check_store_embedder(conn, role=self.role, label=label)
            with open_store_embedder(conn, role=self.role, label=label) as backend:
                query = backend.embed_query(text)
            loaded = load_candidates(conn, self.filters)
            items = {key: item for key, (item, _) in loaded.items()}
            scores = bm25_scores(conn, keyword_tokens(text), self.filters)
        keywords = {key: value for key, value in scores.items() if key in items}
        vectors = {self.keys[int(key)]: float(score) for key, score in self.scores(query)}
        if vectors.keys() != items.keys():
            raise ValueError("incomplete vector scores")
        hits = hits_for_store(self.ref.collection, items, keywords, vectors)
        return [
            (hit.meeting_id, *self.positions[hit.item_type, hit.item_id])
            for hit in merge_hits(hits, 10)
        ]
