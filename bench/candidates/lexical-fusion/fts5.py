"""SQLite FTS5 over the shared keyword tokens, with reciprocal rank fusion."""

import sqlite3
from contextlib import closing

from lexical_search import Adapter as SharedAdapter

PACKAGES = {}


class Adapter(SharedAdapter):
    def build_lexical(self, index, documents):
        self.database = index / "fts5.sqlite"
        self.item_ids = sorted(documents)
        with closing(sqlite3.connect(self.database)) as connection:
            connection.execute(
                "CREATE VIRTUAL TABLE windows USING fts5(body, tokenize='unicode61 remove_diacritics 0')"
            )
            connection.executemany(
                "INSERT INTO windows(rowid, body) VALUES (?, ?)",
                (
                    (rowid, " ".join(documents[item_id]))
                    for rowid, item_id in enumerate(self.item_ids, start=1)
                ),
            )
            connection.commit()

    def lexical_scores(self, terms):
        expression = " OR ".join(f'"{term}"' for term in dict.fromkeys(terms))
        if not expression:
            return {}
        with closing(sqlite3.connect(self.database)) as connection:
            hits = connection.execute(
                "SELECT rowid, -bm25(windows) FROM windows WHERE windows MATCH ?",
                (expression,),
            )
            return {self.item_ids[rowid - 1]: score for rowid, score in hits if score > 0}
