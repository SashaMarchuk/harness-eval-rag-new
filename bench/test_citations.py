from contextlib import closing

from citations import measure

from mnv.find import open_find_store, store_ref
from mnv.store import ingest
from mnv.windows import LayerSettings


def test_first_complete_window_and_one_vote_per_question(tmp_path):
    source = tmp_path / "test.txt"
    source.write_text("A: red\nB: blue\nC: green\nD: green\n")
    store = tmp_path / "index"
    ingest(source, store, "hash", layers=LayerSettings(window_max_tokens=4))

    def span(first, last):
        return {"meeting_id": "test", "first": first, "last": last}

    questions = [
        # Position two belongs to both of the first two windows.
        {"query": "red", "relevant": [span(2, 2)]},
        # Only the second window contains both positions.
        {"query": "green", "relevant": [span(2, 3)]},
        # Identical vectors in the third window tie at positions three and four.
        {"query": "green", "relevant": [span(4, 4)]},
        {"query": "blue", "relevant": [span(1, 1), span(2, 2)]},
        # No window contains all three positions.
        {"query": "red", "relevant": [span(1, 3)]},
    ]
    with closing(open_find_store(store_ref(store))) as conn:
        assert conn.execute(
            "SELECT w.position, list(u.position ORDER BY u.position) FROM windows w "
            "JOIN utterances u ON list_contains(u.window_ids, w.window_id) "
            "GROUP BY w.position ORDER BY w.position"
        ).fetchall() == [(1, [1, 2]), (2, [2, 3]), (3, [3, 4])]
        assert measure(conn, questions) == {
            "questions": 5, "excluded": 1, "first": 2, "nearest": 2
        }
