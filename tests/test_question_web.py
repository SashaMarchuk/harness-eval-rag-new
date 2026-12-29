"""Offline web and HTTP checks for the English store."""

import json
import re
from html import escape
from pathlib import Path
from urllib.parse import unquote

import pytest
from fastapi.testclient import TestClient

from mnv import cli, local_translation, translation
from mnv.api import create_app
from mnv.config import load_config
from mnv.embeddings import HashEmbedder
from mnv.providers import ProviderError

SOURCE = "La próxima reunión será el lunes por la mañana <script>"
ENGLISH = "The next meeting will be on Monday morning <b>"
QUESTION = '¿Cuándo será la próxima reunión? "><script>'
TRANSLATED = "When is the next meeting? <img>"


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "index_dir: notes\nlanguage: {mode: english}\nmodels: {embed: {type: hash}}\n"
    )
    Path("team.srt").write_text(f"1\n00:00:01,000 --> 00:00:04,250\nAda: {SOURCE}")
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: {SOURCE: ENGLISH}.__getitem__)
    assert cli.main(["ingest", "team.srt", "--store", "notes", "--embedder", "hash"]) == 0
    apps = []
    monkeypatch.setattr(cli, "_run_listener", lambda args, app, secrets: apps.append(app) or 0)
    assert cli.main(["serve"]) == 0
    return TestClient(apps[0])


@pytest.mark.parametrize("outcome", ["translated", "failed", "unavailable"])
def test_web_question(client, monkeypatch, outcome):
    calls = []
    inputs = []
    embed = HashEmbedder.embed_query

    def spy(self, text):
        inputs.append(text)
        return embed(self, text)

    def recorded(config, text, language):
        calls.append((text, language))
        if outcome == "failed":
            raise ProviderError("private diagnostic")
        return TRANSLATED

    def missing():
        raise ProviderError("private diagnostic")

    monkeypatch.setattr(HashEmbedder, "embed_query", spy)
    monkeypatch.setattr(translation, "translate", recorded)
    if outcome == "unavailable":
        monkeypatch.setattr(local_translation, "check_runtime", missing)
        monkeypatch.setattr(translation, "translate", lambda *args: missing())
    expected = TRANSLATED if outcome == "translated" else QUESTION
    status = "translated" if outcome == "translated" else "not translated"
    page = client.get("/", params={"q": QUESTION})
    api = client.get("/api/search", params={"q": QUESTION})
    assert page.status_code == api.status_code == 200
    assert inputs == [expected, expected]
    if outcome != "unavailable":
        assert calls == [(QUESTION, "es")] * 2
    assert "private diagnostic" not in page.text + api.text
    assert status in page.text
    assert "es" in page.text
    for value in (SOURCE, ENGLISH, QUESTION, expected):
        assert escape(value) in page.text
    for tag in ("<script>", "<b>", "<img>"):
        assert tag not in page.text
    assert 'href="/meetings/team#u-1"' in page.text
    meeting = client.get("/meetings/team")
    assert 'id="t-1"' in meeting.text
    assert escape(SOURCE) in meeting.text and escape(ENGLISH) in meeting.text
    assert client.get("/meetings/missing").status_code == 404
    hit, = api.json()
    assert hit["text"] == ENGLISH
    assert hit["text_original"] == SOURCE
    assert hit["language"] == "es"
    assert hit["question"] == expected
    assert hit["question_original"] == QUESTION
    assert hit["translation_status"] == status
    assert hit["speaker"] == "Ada" and hit["time"] == "00:00:01"
    row, = client.get("/api/meetings/team").json()["utterances"]
    assert (row["text_original"], row["text"], row["language"]) == (SOURCE, ENGLISH, "es")


def test_blank_question(client, monkeypatch):
    monkeypatch.setattr(translation, "translate", lambda *args: pytest.fail("unexpected translation"))
    assert client.get("/", params={"q": " "}).status_code == 200
    assert client.get("/api/search", params={"q": " "}).status_code == 400


def test_empty_results_keep_question(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "language: {mode: english}\nmodels: {embed: {type: hash}}\ncollections: {empty: {}}\n"
    )
    assert cli.main(["build"]) == 0
    client = TestClient(create_app(config=load_config()))
    monkeypatch.setattr(translation, "translate", lambda *_: TRANSLATED)
    page = client.get("/", params={"q": QUESTION})
    assert "No matches found." in page.text
    assert escape(TRANSLATED) in page.text
    api = client.get("/api/search", params={"q": QUESTION})
    assert api.json() == []
    metadata = json.loads(unquote(api.headers["X-MNV-Question"]))
    assert metadata["question_original"] == QUESTION
    assert metadata["question"] == TRANSLATED


def test_web_unset_mode(client, monkeypatch):
    Path("mnv.yaml").write_text("index_dir: notes\nmodels: {embed: {type: hash}}\n")
    monkeypatch.setattr(translation, "translate", lambda *_: TRANSLATED)
    web = TestClient(create_app(config=load_config()))
    response = web.get("/api/search", params={"q": QUESTION})
    assert response.status_code == 200
    assert response.json()[0]["text_original"] == SOURCE


def test_web_store_created_after_startup(client, monkeypatch):
    Path("mnv.yaml").write_text("index_dir: notes\nmodels: {embed: {type: hash}}\n")
    Path("notes").rename("pending")
    web = TestClient(create_app(config=load_config()))
    Path("pending").rename("notes")
    monkeypatch.setattr(translation, "translate", lambda *_: TRANSLATED)
    response = web.get("/api/search", params={"q": QUESTION})
    assert response.status_code == 200
    assert response.json()[0]["text_original"] == SOURCE


def test_duplicate_meeting_links(client):
    Path("notes").rename("alpha")
    Path("notes").mkdir()
    Path("alpha").rename("notes/alpha")
    Path("team.srt").write_text(
        "1\n00:00:01,000 --> 00:00:04,250\nBrian: The finance team owns the budget."
    )
    assert cli.main(["ingest", "team.srt", "--store", "notes/beta", "--embedder", "hash"]) == 0
    Path("mnv.yaml").write_text(
        "index_dir: notes\nlanguage: {mode: english}\nmodels: {embed: {type: hash}}\n"
        "collections: {alpha: {}, beta: {}}\n"
    )
    config = load_config()
    web = TestClient(create_app(config.index_dir, config=config))
    page = web.get("/", params={"q": "Who owns the budget?"})
    links = re.findall(r'href="(/meetings/team[^"]*)"', page.text)
    assert len(links) == 2
    assert len(set(links)) == 2
    for collection, speaker, text in [
        ("alpha", "Ada", SOURCE),
        ("beta", "Brian", "The finance team owns the budget."),
    ]:
        link = f"/meetings/team?collection={collection}#u-1"
        assert link in links
        meeting = web.get(link)
        assert 'id="t-1"' in meeting.text
        assert speaker in meeting.text and escape(text) in meeting.text
        row, = web.get("/api" + link).json()["utterances"]
        assert row["speaker"] == speaker
        assert (row["text_original"] or row["text"]) == text
    assert web.get("/meetings/team?collection=unknown").status_code == 404


def test_mixed_collection_links(client, monkeypatch):
    Path("notes").rename("english")
    Path("notes").mkdir()
    Path("english").rename("notes/translated")
    Path("mnv.yaml").write_text("language: {mode: multilingual}\nmodels: {embed: {type: hash}}\n")
    Path("plan.txt").write_text("Sam: Review the budget.")
    assert cli.main(["ingest", "plan.txt", "--store", "notes/raw", "--embedder", "hash"]) == 0
    Path("mnv.yaml").write_text(
        "index_dir: notes\nmodels: {embed: {type: hash}}\n"
        "collections: {translated: {}, raw: {}}\n"
    )
    config = load_config()
    mixed = TestClient(create_app(config.index_dir, config=config))
    monkeypatch.setattr(translation, "translate", lambda *_: TRANSLATED)
    page = mixed.get("/", params={"q": QUESTION})
    assert 'href="/meetings/team?collection=translated#u-1"' in page.text
    assert 'href="/meetings/plan?collection=raw#u-1"' in page.text
    assert "Review the budget." in mixed.get("/meetings/plan?collection=raw#u-1").text
    assert escape(SOURCE) in mixed.get("/meetings/team?collection=translated").text

    monkeypatch.setenv("MNV_LANGUAGE__MODE", "english")
    explicit = TestClient(create_app(config.index_dir, config=load_config()))
    monkeypatch.setattr(translation, "translate", lambda *_: pytest.fail("Unexpected translation"))
    assert explicit.get("/api/search", params={"q": QUESTION}).status_code == 503
