"""Offline checks for summary evaluation."""

import duckdb
import pytest

from mnv import role_contracts, summary_eval
from mnv.config import load_config
from mnv.embeddings import HashEmbedder
from mnv.eval import EvalError
from mnv.find import store_ref
from mnv.store import STORE_FILE, create_store_schema


@pytest.fixture
def store(tmp_path):
    embedder = HashEmbedder()
    with duckdb.connect(str(tmp_path / STORE_FILE)) as conn:
        create_store_schema(conn, embedder, None)
        for meeting in ("launch", "other"):
            conn.execute(
                "INSERT INTO meetings VALUES (?, ?, NULL, [], NULL, 'Extractive', [], [], "
                "'source', 'digest', NULL, ?)",
                [meeting, meeting, embedder.embed_query("Extractive").tolist()],
            )
        conn.execute("CREATE TABLE meeting_notes(meeting_id VARCHAR, summary VARCHAR)")
        conn.execute("INSERT INTO meeting_notes VALUES ('launch', 'Ship Friday.')")
    return store_ref(tmp_path)


def test_coverage(store, monkeypatch):
    config = load_config()
    points = ["Ship", "Friday", "Release", "Monday"]
    seen = []

    def judge(rubric, statement, texts, *, config):
        seen.append((rubric, statement, texts))
        return {"verdict": int(statement != "Monday")}

    monkeypatch.setattr(role_contracts, "judge", judge)
    row = {"meeting_id": "launch", "key_points": points}
    assert summary_eval.valid_row(row)
    assert summary_eval.score_row(row, config, [store], {})["coverage"] == 0.75
    assert seen == [("expressed", point, ["Ship Friday."]) for point in points]


@pytest.mark.parametrize("row", [
    None, {}, {"meeting_id": " ", "key_points": []},
    {"meeting_id": "launch", "key_points": "text"},
    {"meeting_id": "launch", "key_points": [" "]},
    {"meeting_id": "launch", "key_points": [False]},
])
def test_invalid_row(row):
    assert not summary_eval.valid_row(row)


def test_undefined_coverage(store):
    empty = {"meeting_id": "launch", "key_points": []}
    assert summary_eval.valid_row(empty)
    assert summary_eval.score_row(empty, load_config(), [store], {})["coverage"] is None
    missing = {"meeting_id": "other", "key_points": ["Release"]}
    assert summary_eval.score_row(missing, load_config(), [store], {})["coverage"] is None


def test_meeting_resolution(store):
    row = {"meeting_id": "launch", "key_points": []}
    with pytest.raises(EvalError, match="ambiguous"):
        summary_eval.score_row(row, load_config(), [store, store], {})
    with pytest.raises(EvalError, match="unknown"):
        summary_eval.score_row({**row, "meeting_id": "unknown"}, load_config(), [store], {})


@pytest.mark.parametrize(("text", "expected"), [
    ("One. Two! Three? Four", ["One.", "Two!", "Three?", "Four"]),
    ("3.14 is fine.\tOK!Now?", ["3.14 is fine.", "OK!Now?"]),
    ("\n  First\r\n\n Second\n  Third  ", ["First", "Second", "Third"]),
    ("   \n ", []),
])
def test_sentences(text, expected):
    assert summary_eval.sentences(text) == expected


def test_sentence_evidence(store, monkeypatch):
    embedder = HashEmbedder()
    with duckdb.connect(str(store.store_dir / STORE_FILE)) as conn:
        conn.execute("UPDATE meeting_notes SET summary = 'Apple. Pear?'")
        conn.execute("INSERT INTO meeting_notes VALUES ('other', 'Apple.')")
        for number, text in enumerate(["Apple", "Apple tree", "Apple tree leaves",
                                       "Pear", "Pear tree", "Pear tree leaves", "Apple"]):
            meeting = "other" if number == 6 else "launch"
            conn.execute(
                "INSERT INTO segments VALUES (?, ?, ?, 0, 1, [], [], [], ?, ?)",
                [str(number), meeting, number, text, embedder.embed_query(text).tolist()],
            )
    seen = []

    def judge(rubric, statement, texts, *, config):
        seen.append((rubric, statement, texts))
        return {"verdict": int(statement == "Apple.")}

    monkeypatch.setattr(role_contracts, "judge", judge)
    rows = [{"meeting_id": "launch", "key_points": []},
            {"meeting_id": "other", "key_points": []}]
    assert summary_eval.score_row(rows[0], load_config(), [store], {}) == {
        "coverage": None, "faithfulness": 0.5,
    }
    assert summary_eval.score_row(rows[1], load_config(), [store], {})["faithfulness"] == 1
    assert seen == [
        ("supported", "Apple.", ["Apple", "Apple tree", "Apple tree leaves"]),
        ("supported", "Pear?", ["Pear", "Pear tree", "Pear tree leaves"]),
        ("supported", "Apple.", ["Apple"]),
    ]

    def unexpected(*args, **kwargs):
        pytest.fail("dry run loaded a model")

    monkeypatch.setattr(summary_eval, "open_store_embedder", unexpected)
    monkeypatch.setattr(role_contracts, "judge", unexpected)
    rows[0]["key_points"] = ["Apple", "Pear"]
    assert summary_eval.calls(rows, load_config(), [store]) == {"judge": 5, "embed": 3}


@pytest.mark.parametrize(("limit", "expected"), [(4, 1), (10, 2)])
def test_remote_dry_run_counts_probe_and_submitted_queries(store, monkeypatch, limit, expected):
    path = store.store_dir / "settings.yaml"
    path.write_text(
        "models:\n  embed: {type: openai, base_url: local, model: example, "
        f"query_prefix: 'Q', max_input_chars: {limit}}}\n"
    )
    with duckdb.connect(str(store.store_dir / STORE_FILE)) as conn:
        conn.execute("UPDATE store_info SET value = 'openai:example:384' WHERE key = 'embedder'")
        conn.execute(
            "INSERT INTO segments VALUES ('s', 'launch', 0, 0, 1, [], [], [], 'Ship', ?)",
            [[0] * HashEmbedder.dimension],
        )
        conn.execute("UPDATE meeting_notes SET summary = 'Shipping.'")
    monkeypatch.setattr(summary_eval, "open_store_embedder", lambda *args, **kw: pytest.fail("loaded model"))
    rows = [{"meeting_id": "launch", "key_points": []}, {"meeting_id": "other", "key_points": []}]
    assert summary_eval.calls(rows, load_config(path), [store]) == {"judge": 1, "embed": expected}


def test_exclusions(store):
    from mnv.retrieval_eval import aggregate

    rows = [{"meeting_id": meeting, "key_points": []} for meeting in ("launch", "other")]
    scores = [summary_eval.score_row(row, load_config(), [store], {}) for row in rows]
    assert aggregate(scores) == (
        {"coverage": None, "faithfulness": None}, {"coverage": 2, "faithfulness": 2}
    )
