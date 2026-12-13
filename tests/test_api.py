"""Tests for API-001: the search endpoint.

The requirement text lives in openspec/specs/api/spec.md.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import BAD_K, BAD_QUERY, INDEX_UNAVAILABLE, create_app
from mnv.chunking import Chunk
from mnv.index import build_index, index_folder, save_index

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture
def client(tmp_path):
    index_folder(DATA_DIR, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


def test_scenario_charged_twice_finds_weekly_sync_first(client):
    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 200
    results = response.json()
    assert isinstance(results, list)
    assert results[0]["meeting_id"] == "2026-11-03-weekly-sync"


def test_fields_of_each_result(client):
    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 200
    assert response.json() == [
        {
            "meeting_id": "2026-11-03-weekly-sync",
            "title": "Weekly sync \u2014 2026-11-03",
            "speaker": "Anna",
            "start_seconds": 5,
            "time": "00:00:05",
            "snippet": (
                "Morning everyone. Three items today: the onboarding flow, the billing bug "
                "and the Q4 hiring plan. On onboarding, the new welcome email went out on "
                "Friday...."
            ),
        },
        {
            "meeting_id": "2026-11-10-product-review",
            "title": "Product review \u2014 2026-11-10",
            "speaker": "Lena",
            "start_seconds": 3,
            "time": "00:00:03",
            "snippet": (
                "Let's review the search feature demo. Tom, go ahead. Search now covers "
                "tickets and docs. Median latency is 180 milliseconds. What about meeting "
                "notes? Sales..."
            ),
        },
    ]


def test_title_uses_meeting_id_for_vtt(client):
    response = client.get("/api/search", params={"q": "database connections outage"})

    results = response.json()
    assert len(results) == 1
    assert (results[0]["meeting_id"], results[0]["title"]) == (
        "2026-11-17-incident-retro",
        "2026-11-17-incident-retro",
    )


@pytest.mark.parametrize(
    "lines",
    [["#", "[00:00:01] Ann: zebra crossing"], ["[00:00:01] Ann: zebra crossing"]],
    ids=["empty_heading", "no_heading"],
)
def test_title_uses_meeting_id_without_heading(tmp_path, lines):
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "x.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    index_folder(folder, tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"))

    results = client.get("/api/search", params={"q": "zebra"}).json()

    assert len(results) == 1
    assert (results[0]["meeting_id"], results[0]["title"]) == ("x", "x")


def test_unavailable_old_format_index_returns_503(tmp_path):
    index = index_folder(DATA_DIR, tmp_path / "index")
    index["version"] = 1
    for row in index["meetings"]:
        del row["title"]
    save_index(index, tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
    assert "mnv index" in INDEX_UNAVAILABLE


RAW_DAMAGE = {
    "not_json": b"{not json",
    "invalid_utf8": b"\xff\xfe\x00",
    "deeply_nested_json": b"[" * 2000 + b"0" + b"]" * 2000,
    "json_list": b"[]",
    "json_null": b"null",
    "json_string": b'"SECRET"',
    "json_object_empty": b"{}",
    "version_only": b'{"version": 2}',
    "transcript_marker": b'{"version": 2, "meetings": [], "chunks": [{"text": "SECRET"}]}',
}


def write_damaged_index(index_dir: Path, damage: str) -> None:
    """Leave index_dir / index.json in the named damaged state."""
    if damage == "index_path_is_a_folder":
        (index_dir / "index.json").mkdir(parents=True)
        return
    index_dir.mkdir(parents=True)
    if damage == "missing_file":
        return
    if damage in RAW_DAMAGE:
        (index_dir / "index.json").write_bytes(RAW_DAMAGE[damage])
        return
    index = build_index(
        [("m.txt", [Chunk("m", ["Ann"], 0, "alpha SECRET")])], {"m.txt": "SECRET title"}
    )
    if damage == "meeting_row_not_object":
        index["meetings"] = ["SECRET"]
    elif damage == "title_not_text":
        index["meetings"][0]["title"] = ["SECRET"]
    elif damage == "title_with_lone_surrogate":
        index["meetings"][0]["title"] = "SECRET\ud800"
    elif damage == "posting_negative_chunk":
        index["postings"]["alpha"] = [[-1, 1]]
    elif damage == "posting_past_chunks":
        index["postings"]["alpha"] = [[99, 1]]
    elif damage == "posting_bad_frequency":
        index["postings"]["alpha"] = [[0, 0]]
    elif damage == "speakers_empty":
        index["chunks"][0]["speakers"] = []
    elif damage == "speaker_not_text":
        index["chunks"][0]["speakers"] = [42]
    elif damage == "unknown_meeting":
        index["chunks"][0]["meeting_id"] = "unknown"
    elif damage == "non_string_meeting_id":
        index["chunks"][0]["meeting_id"] = ["SECRET"]
    elif damage == "non_finite_time":
        index["chunks"][0]["start_seconds"] = float("inf")
    elif damage == "bad_statistics":
        index["total_length"] += 1
    elif damage == "zero_chunks":
        index["num_chunks"] = 0
    else:
        raise ValueError(damage)
    (index_dir / "index.json").write_bytes(json.dumps(index).encode("utf-8"))


DAMAGES = [
    "missing_file",
    "not_json",
    "invalid_utf8",
    "deeply_nested_json",
    "index_path_is_a_folder",
    "json_list",
    "json_null",
    "json_string",
    "json_object_empty",
    "version_only",
    "meeting_row_not_object",
    "title_not_text",
    "title_with_lone_surrogate",
    "posting_negative_chunk",
    "posting_past_chunks",
    "posting_bad_frequency",
    "speakers_empty",
    "speaker_not_text",
    "unknown_meeting",
    "non_string_meeting_id",
    "non_finite_time",
    "bad_statistics",
    "zero_chunks",
    "transcript_marker",
]


@pytest.mark.parametrize("damage", [pytest.param(d, id=d) for d in DAMAGES])
def test_unavailable_index_returns_503(tmp_path, damage):
    write_damaged_index(tmp_path / "index", damage)
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "alpha"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
    for forbidden in ("Errno", "SECRET", tmp_path.as_posix()):
        assert forbidden not in response.text


def test_invalid_postings_are_detected_also_for_queries_with_no_matches(tmp_path):
    write_damaged_index(tmp_path / "index", "posting_negative_chunk")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "zebra"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}


def test_app_starts_without_index_and_reports_unavailable(tmp_path):
    app = create_app(tmp_path / "index")
    assert not (tmp_path / "index").exists()
    client = TestClient(app)

    response = client.get("/api/search", params={"q": "billing"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
    assert not (tmp_path / "index").exists()


def test_lazy_index_built_after_start_is_served(tmp_path):
    client = TestClient(create_app(tmp_path / "index"))
    assert client.get("/api/search", params={"q": "charged twice"}).status_code == 503

    index_folder(DATA_DIR, tmp_path / "index")

    response = client.get("/api/search", params={"q": "charged twice"})
    assert response.status_code == 200
    assert response.json()[0]["meeting_id"] == "2026-11-03-weekly-sync"


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({}, id="missing"),
        pytest.param({"q": ""}, id="empty"),
        pytest.param({"q": "   "}, id="spaces"),
        pytest.param({"q": "\t\n "}, id="tabs_newlines"),
    ],
)
def test_bad_q_returns_400(client, params):
    response = client.get("/api/search", params=params)

    assert response.status_code == 400
    assert response.json() == {"detail": BAD_QUERY}


def test_bad_q_wins_over_missing_index(tmp_path):
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": ""})

    assert response.status_code == 400
    assert response.json() == {"detail": BAD_QUERY}


@pytest.mark.parametrize(
    "q",
    [pytest.param("zebra", id="unknown_word"), pytest.param("!!!", id="punctuation_only")],
)
def test_no_match_returns_empty_list(client, q):
    response = client.get("/api/search", params={"q": q})

    assert response.status_code == 200
    assert response.json() == []


@pytest.fixture
def many_client(tmp_path):
    chunks = [Chunk("m", ["Ann"], 10 * i, f"alpha {i}") for i in range(25)]
    save_index(build_index([("m.txt", chunks)], {"m.txt": "Many"}), tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


def test_k_default_is_5(many_client):
    response = many_client.get("/api/search", params={"q": "alpha"})

    assert response.status_code == 200
    assert [item["start_seconds"] for item in response.json()] == [0, 10, 20, 30, 40]


@pytest.mark.parametrize(
    ("k", "expected"),
    [
        pytest.param("1", 1, id="one"),
        pytest.param("7", 7, id="seven"),
        pytest.param("20", 20, id="twenty"),
        pytest.param("05", 5, id="leading_zero"),
    ],
)
def test_k_limits_results(many_client, k, expected):
    response = many_client.get("/api/search", params={"q": "alpha", "k": k})

    assert response.status_code == 200
    assert [item["start_seconds"] for item in response.json()] == [10 * i for i in range(expected)]


@pytest.mark.parametrize(
    "k",
    [
        pytest.param("0", id="zero"),
        pytest.param("-1", id="negative"),
        pytest.param("21", id="above_max"),
        pytest.param("abc", id="word"),
        pytest.param("", id="empty"),
        pytest.param("1_0", id="underscore"),
        pytest.param("5.0", id="decimal"),
        pytest.param(" 5", id="leading_space"),
        pytest.param("+5", id="plus_sign"),
        pytest.param("\u0665", id="arabic_indic_digit"),
        pytest.param("9" * 5000, id="huge"),
    ],
)
def test_k_rejects_bad_values_with_400(client, k):
    response = client.get("/api/search", params={"q": "charged twice", "k": k})

    assert response.status_code == 400
    assert response.json() == {"detail": BAD_K}


def test_bad_k_wins_over_missing_index(tmp_path):
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "alpha", "k": "0"})

    assert response.status_code == 400
    assert response.json() == {"detail": BAD_K}


def test_bad_q_is_checked_before_k(client):
    response = client.get("/api/search", params={"q": "", "k": "0"})

    assert response.status_code == 400
    assert response.json() == {"detail": BAD_QUERY}


def save_null_chunks(index_dir: Path) -> dict:
    """Save one chunk with a null speaker and start, and one with a name then a null speaker."""
    index = build_index(
        [
            ("a.txt", [Chunk("a", [None], None, "alpha")]),
            ("b.txt", [Chunk("b", ["Bo", None], 3, "alpha beta")]),
        ]
    )
    save_index(index, index_dir)
    return index


def test_index_with_null_speakers_and_starts_is_served(tmp_path):
    """ING-002: null speakers and null starts in the saved chunks are valid, not a 503."""
    save_null_chunks(tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "alpha"})

    assert response.status_code == 200
    cited = {
        r["meeting_id"]: (r["speaker"], r["start_seconds"], r["time"]) for r in response.json()
    }
    assert cited == {"a": ("Unknown", None, "--:--:--"), "b": ("Bo", 3, "00:00:03")}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("speakers", [5]),
        ("speakers", []),
        ("start_seconds", "5"),
        ("start_seconds", -1),
        ("start_seconds", True),
    ],
    ids=["number-speaker", "empty-speakers", "string-start", "negative-start", "bool-start"],
)
def test_chunk_with_wrong_speaker_or_start_type_returns_503(tmp_path, field, value):
    """ING-002 allows only null as a missing speaker or start; other wrong values give 503."""
    index = save_null_chunks(tmp_path / "index")
    index["chunks"][0][field] = value
    (tmp_path / "index" / "index.json").write_text(json.dumps(index), encoding="utf-8")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "alpha"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
