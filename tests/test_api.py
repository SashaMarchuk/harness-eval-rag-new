"""Tests for API-001: the search endpoint.

The requirement text lives in openspec/specs/api/spec.md.
"""

from contextlib import closing
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient

from mnv import local_translation, translation
from mnv.api import BAD_K, BAD_QUERY, INDEX_UNAVAILABLE, create_app
from mnv.cli import main
from mnv.config import load_config
from mnv.embeddings import HashEmbedder
from mnv.find import Filters, find, store_ref
from mnv.search import display_speaker, format_time, make_snippet
from mnv.store import STORE_FILE, create_store_schema, ingest

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@pytest.fixture
def client(tmp_path):
    ingest(DATA_DIR, tmp_path / "index", "hash")
    return TestClient(create_app(tmp_path / "index"))


@pytest.mark.parametrize("route", ["/api/search", "/"])
def test_query_at_limit_reaches_embedder(client, monkeypatch, route):
    query = ("status page " + "Review the incident timeline and the response plan. " * 80)[:4000]
    assert len(query) == 4000
    embedded = []
    original = HashEmbedder.embed_query

    def record(self, text):
        embedded.append(text)
        return original(self, text)

    monkeypatch.setattr(HashEmbedder, "embed_query", record)
    response = client.get(route, params={"q": query})
    assert response.status_code == 200
    assert embedded == [query]
    if route == "/api/search":
        assert response.json()[0]["meeting_id"]
    else:
        assert 'class="result"' in response.text


@pytest.mark.parametrize("route", ["/api/search", "/"])
@pytest.mark.parametrize("query", ["a" * 4001, "🗓" * 4001, "budget".ljust(4001), " " * 4001])
def test_query_over_limit_stops_before_search(client, monkeypatch, route, query):
    assert len(query) == 4001

    def unexpected(*args, **kwargs):
        pytest.fail("Search work started for an oversized query")

    monkeypatch.setattr("mnv.api.search_configured", unexpected)
    monkeypatch.setattr(HashEmbedder, "embed_query", unexpected)
    response = client.get(route, params={"q": query})
    assert response.status_code == 400
    message = "q must be at most 4000 characters"
    if route == "/api/search":
        assert response.json() == {"detail": message}
    else:
        assert f'<p class="message">{message}</p>' in response.text
        assert 'name="q" value=""' in response.text
        assert 'class="result"' not in response.text
        assert query not in response.text


def test_scenario_charged_twice_finds_weekly_sync_first(client):
    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 200
    results = response.json()
    assert isinstance(results, list)
    assert results[0]["meeting_id"] == "2026-11-03-weekly-sync"


def test_fields_of_each_result(client, tmp_path):
    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 200
    hits = find([store_ref(tmp_path / "index")], "charged twice", Filters(), 5, role=None)
    assert hits[0].citation.position == 7
    assert response.json() == [
        {
            "meeting_id": hit.meeting_id,
            "title": hit.title or hit.meeting_id,
            "position": hit.citation.position,
            "speaker": display_speaker(hit.citation.speaker),
            "start_seconds": hit.citation.start_seconds,
            "time": format_time(hit.citation.start_seconds),
            "snippet": make_snippet(hit.citation.text),
        }
        for hit in hits
    ]


def test_english_citation_uses_only_the_selected_utterance(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("language: {mode: english}\nmodels: {embed: {type: hash}}\n")
    Path("team.txt").write_text(
        "[00:00:01] Ann: Greetings\n[00:00:02] Bo: La factura del mes está pagada <b>\n"
    )
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: "Invoice for the month is paid <b>")
    monkeypatch.setattr(translation, "meeting_languages", lambda texts: ["en", "es"])
    assert main(["ingest", "team.txt", "--embedder", "hash"]) == 0
    config = load_config()
    client = TestClient(create_app(config=config))
    params = {"q": "Invoice"}
    hit, = client.get("/api/search", params=params).json()
    assert (hit["position"], hit["speaker"], hit["start_seconds"], hit["time"]) == (
        2, "Bo", 2, "00:00:02"
    )
    assert (hit["snippet"], hit["text"], hit["text_original"], hit["language"]) == (
        "Invoice for the month is paid <b>", "Invoice for the month is paid <b>",
        "La factura del mes está pagada <b>", "es"
    )
    page = client.get("/", params=params).text
    assert 'href="/meetings/team#u-2"' in page
    assert "La factura del mes está pagada &lt;b&gt;" in page and "Invoice for the month is paid &lt;b&gt;" in page
    assert "Greetings" not in page


def find_citations(query, capsys, limit=5):
    assert main(["find", query, "--limit", str(limit)]) == 0
    rows = [line.split("\t") for line in capsys.readouterr().out.splitlines()]
    assert all(row[1] == "window" for row in rows)
    return [(row[2].split("#")[0], row[6]) for row in rows]


@pytest.mark.parametrize("limit", [5, 6])
def test_status_page_matches_find_order_and_times(client, tmp_path, monkeypatch, capsys, limit):
    monkeypatch.chdir(tmp_path)
    legacy = tmp_path / "index" / "index.json"
    legacy.write_bytes(b"invalid legacy data")
    expected = find_citations("status page", capsys, limit)
    response = client.get("/api/search", params={"q": "status page", "k": limit})
    assert response.status_code == 200
    assert [(hit["meeting_id"], hit["time"]) for hit in response.json()] == expected
    assert len(expected) == 3
    assert legacy.read_bytes() == b"invalid legacy data"


def test_punctuation_without_terms_matches_find_on_populated_store(client, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    expected = find_citations("!!!", capsys)
    assert expected
    response = client.get("/api/search", params={"q": "!!!"})
    assert response.status_code == 200
    assert [(hit["meeting_id"], hit["time"]) for hit in response.json()] == expected
    page = client.get("/", params={"q": "!!!"}).text
    assert all(f"/meetings/{meeting}" in page for meeting, _ in expected)
    assert main(["search", "!!!"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2 * len(expected)
    for line, (meeting, time) in zip(lines[::2], expected, strict=True):
        assert meeting in line and line.split(", position ")[0].endswith(time)


def test_explicit_directory_wins_over_configuration(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("index_dir: other\nmodels: {embed: {type: hash}}\n")
    ingest(DATA_DIR, Path("chosen"), "hash")
    config = load_config()
    for app in (create_app(Path("chosen")), create_app(Path("chosen"), config=config)):
        client = TestClient(app)
        assert client.get("/api/search", params={"q": "charged twice"}).status_code == 200
        assert client.get("/api/meetings/2026-11-03-weekly-sync").status_code == 200
    assert not Path("other").exists()


def test_title_uses_meeting_id_for_vtt(client):
    response = client.get("/api/search", params={"q": "database connections outage"})

    results = response.json()
    assert len(results) == 3
    retro = next(hit for hit in results if hit["meeting_id"] == "2026-11-17-incident-retro")
    assert (retro["meeting_id"], retro["title"]) == (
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
    ingest(folder, tmp_path / "index", "hash")
    client = TestClient(create_app(tmp_path / "index"))

    results = client.get("/api/search", params={"q": "zebra"}).json()

    assert len(results) == 1
    assert (results[0]["meeting_id"], results[0]["title"]) == ("x", "x")


def damage_store(index_dir: Path, sql: str) -> None:
    source = index_dir.parent / "x.txt"
    source.write_text("# SECRET title\n[00:00:05] Ann: alpha SECRET\n")
    ingest(source, index_dir, "hash")
    with closing(duckdb.connect(str(index_dir / STORE_FILE))) as conn:
        conn.execute(sql)


def test_unavailable_old_format_index_returns_503(tmp_path):
    damage_store(tmp_path / "index", "UPDATE store_info SET value='1' WHERE key='format_version'")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "charged twice"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
    assert "mnv ingest" in INDEX_UNAVAILABLE


RAW_DAMAGE = {
    "not_database": b"{not a database",
    "invalid_utf8": b"\xff\xfe\x00",
    "truncated_header": b"\0" * 8 + b"DUCK",
    "empty_file": b"",
    "json_list": b"[]",
    "json_null": b"null",
    "json_string": b'"SECRET"',
    "json_object_empty": b"{}",
    "version_only": b'{"version": 2}',
    "transcript_marker": b'{"version": 2, "meetings": [], "chunks": [{"text": "SECRET"}]}',
}
SQL_DAMAGE = {
    "missing_metadata": "DROP TABLE store_info",
    "missing_version": "DELETE FROM store_info WHERE key='format_version'",
    "invalid_embedding": "ALTER TABLE windows ALTER embedding TYPE VARCHAR USING 'bad'",
    "missing_embedder": "DELETE FROM store_info WHERE key='embedder'",
    "invalid_mode": "UPDATE store_info SET value='bad' WHERE key='language.mode'",
    "missing_meetings": "DROP TABLE meetings",
    "missing_title": "ALTER TABLE meetings DROP COLUMN title",
    "missing_windows": "DROP TABLE windows",
    "missing_postings": "DROP TABLE terms",
    "missing_statistics": "DROP TABLE term_docs",
    "missing_speakers": "ALTER TABLE windows DROP COLUMN speakers",
    "missing_meeting_id": "ALTER TABLE windows DROP COLUMN meeting_id",
    "missing_text": "ALTER TABLE windows DROP COLUMN text",
    "missing_embedding": "ALTER TABLE windows DROP COLUMN embedding",
}


def write_damaged_index(index_dir: Path, damage: str) -> None:
    if damage == "index_path_is_a_folder":
        (index_dir / STORE_FILE).mkdir(parents=True)
    elif damage in SQL_DAMAGE:
        damage_store(index_dir, SQL_DAMAGE[damage])
    elif damage != "missing_file":
        index_dir.mkdir(parents=True)
        (index_dir / STORE_FILE).write_bytes(RAW_DAMAGE[damage])


DAMAGES = ["missing_file", "index_path_is_a_folder", *RAW_DAMAGE, *SQL_DAMAGE]


@pytest.mark.parametrize("damage", [pytest.param(d, id=d) for d in DAMAGES])
def test_unavailable_index_returns_503(tmp_path, damage):
    write_damaged_index(tmp_path / "index", damage)
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "alpha"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
    for forbidden in ("Errno", "SECRET", tmp_path.as_posix()):
        assert forbidden not in response.text


def test_missing_postings_are_detected_also_for_queries_without_keyword_matches(tmp_path):
    write_damaged_index(tmp_path / "index", "missing_postings")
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

    ingest(DATA_DIR, tmp_path / "index", "hash")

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


def empty_client(index_dir: Path) -> TestClient:
    index_dir.mkdir()
    with closing(duckdb.connect(str(index_dir / STORE_FILE))) as conn:
        create_store_schema(conn, HashEmbedder(), None)
    return TestClient(create_app(index_dir))


@pytest.mark.parametrize(
    "q",
    [pytest.param("zebra", id="unknown_word"), pytest.param("!!!", id="punctuation_only")],
)
def test_no_match_returns_empty_list(tmp_path, q):
    client = empty_client(tmp_path / "index")
    response = client.get("/api/search", params={"q": q})

    assert response.status_code == 200
    assert response.json() == []


@pytest.fixture
def many_client(tmp_path):
    source = tmp_path / "in"
    source.mkdir()
    for i in range(25):
        (source / f"m{i:02}.txt").write_text(
            f"# Many\n[00:{i // 6:02}:{i % 6 * 10:02}] Ann: alpha\n"
        )
    ingest(source, tmp_path / "index", "hash")
    return TestClient(create_app(tmp_path / "index"))


def test_k_default_is_5(many_client):
    response = many_client.get("/api/search", params={"q": "alpha"})

    assert response.status_code == 200
    assert [item["start_seconds"] for item in response.json()] == [0, 10, 20, 30, 40]


@pytest.mark.parametrize(
    ("k", "expected"),
    [
        pytest.param("1", 1, id="one"),
        pytest.param("5", 5, id="five"),
        pytest.param("6", 6, id="six"),
        pytest.param("7", 7, id="seven"),
        pytest.param("20", 20, id="twenty"),
        pytest.param("05", 5, id="leading_zero"),
    ],
)
def test_k_limits_results(many_client, k, expected):
    response = many_client.get("/api/search", params={"q": "alpha", "k": k})

    assert response.status_code == 200
    assert [item["start_seconds"] for item in response.json()] == [10 * i for i in range(expected)]


def test_k_boundary_with_more_than_twenty_windows(many_client, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    expected = find_citations("alpha", capsys, limit=21)
    assert len(expected) == 21
    response = many_client.get("/api/search", params={"q": "alpha", "k": 20})
    assert response.status_code == 200
    assert [(hit["meeting_id"], hit["time"]) for hit in response.json()] == expected[:20]
    rejected = many_client.get("/api/search", params={"q": "alpha", "k": 21})
    assert rejected.status_code == 400
    assert rejected.json() == {"detail": BAD_K}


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


def save_null_windows(index_dir: Path) -> None:
    source = index_dir.parent / "in"
    source.mkdir()
    (source / "a.txt").write_text("alpha")
    (source / "b.txt").write_text("[00:00:03] Bo: alpha beta")
    ingest(source, index_dir, "hash")
    with closing(duckdb.connect(str(index_dir / STORE_FILE))) as conn:
        conn.execute("UPDATE windows SET speakers=['Bo', NULL] WHERE meeting_id='b'")


def test_index_with_null_speakers_and_starts_is_served(tmp_path):
    """ING-002: null speakers and null starts in the saved windows are valid, not a 503."""
    save_null_windows(tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "alpha"})

    assert response.status_code == 200
    cited = {
        r["meeting_id"]: (r["speaker"], r["start_seconds"], r["time"]) for r in response.json()
    }
    assert cited == {"a": ("Unknown", None, "--:--:--"), "b": ("Bo", 3, "00:00:03")}


@pytest.mark.parametrize(
    "sql",
    [
        "ALTER TABLE windows ALTER speakers TYPE INTEGER[] USING [5]",
        "UPDATE windows SET speakers=[]",
        "ALTER TABLE windows ALTER start_seconds TYPE VARCHAR USING '5'",
        "UPDATE windows SET start_seconds=-1",
        "ALTER TABLE windows ALTER start_seconds TYPE BOOLEAN USING true",
    ],
    ids=["number-speaker", "empty-speakers", "string-start", "negative-start", "bool-start"],
)
def test_window_with_wrong_speaker_or_start_type_returns_503(tmp_path, sql):
    damage_store(tmp_path / "index", sql)
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/api/search", params={"q": "alpha"})

    assert response.status_code == 503
    assert response.json() == {"detail": INDEX_UNAVAILABLE}
