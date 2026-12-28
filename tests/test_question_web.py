"""Offline web and HTTP checks for the English store."""

from html import escape
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv import cli, local_translation, translation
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
    assert 'href="/meetings/team#t-1"' in page.text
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
