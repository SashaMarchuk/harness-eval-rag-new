"""Offline checks for TRN-004 and TRN-008."""

import json
from pathlib import Path

import duckdb
import pytest

from mnv import local_translation, translation
from mnv.cli import main
from mnv.embeddings import HashEmbedder
from mnv.enrich_items import Item
from mnv.enrich_store import publish_items
from mnv.find import Filters, find, store_ref

SOURCE = "La reunión será el lunes por la mañana"
ENGLISH = "The meeting will be on Monday morning"
QUESTION = "¿Cuándo será la reunión?"
QUERY = "When is the meeting?"
SECOND = "Billing"


@pytest.fixture
def bilingual(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("language: {mode: english}\n")
    Path("team.srt").write_text(
        f"1\n00:00:01,000 --> 00:00:04,250\nAda: {SOURCE}\n\n"
        f"2\n00:00:05,000 --> 00:00:07,250\nBen: {SECOND}\n"
    )
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: {SOURCE: ENGLISH}.__getitem__)
    monkeypatch.setattr(translation, "meeting_languages", lambda texts: ["es", "en"])
    assert main(["ingest", "team.srt", "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()
    monkeypatch.setattr(translation, "translate", lambda config, text, lang: {QUESTION: QUERY}[text])
    return Path("index")


def test_show(bilingual, capsys):
    assert main(["show", "team", "--store", "index"]) == 0
    assert capsys.readouterr().out.splitlines()[1:] == [
        f"1 00:00:01 Ada: {SOURCE}", f"  {ENGLISH}", f"2 00:00:05 Ben: {SECOND}"
    ]


@pytest.mark.parametrize("kind", ["window", "segment", "meeting", "utterance"])
def test_evidence(bilingual, kind):
    hits = find([store_ref(bilingual)], QUERY, Filters((kind,)), 10, role=None)
    if kind == "utterance":
        assert {(h.text_original, h.text, h.language) for h in hits} == {
            (SOURCE, ENGLISH, "es"), (SECOND, SECOND, "en")
        }
    else:
        hit, = hits
        assert hit.text_original == f"{SOURCE}\n{SECOND}"
        assert hit.language == "mixed"
        assert ENGLISH in (hit.source_text or hit.text)
        if kind == "meeting":
            assert hit.source_text == f"{ENGLISH}\n{SECOND}"


@pytest.mark.parametrize("failure", [True, False])
def test_semantic(bilingual, capsys, monkeypatch, failure):
    inputs = []
    embed = HashEmbedder.embed_query
    monkeypatch.setattr(HashEmbedder, "embed_query", lambda self, text: inputs.append(text) or embed(self, text))
    if failure:
        monkeypatch.setattr(translation, "translate", lambda *args: "")
    assert main(["semantic", QUESTION, "--layer", "utterance"]) == 0
    output = capsys.readouterr().out
    assert QUESTION in output
    assert inputs == [QUESTION if failure else QUERY]
    assert ("not translated" if failure else QUERY) in output


def test_find_output(bilingual, capsys):
    assert main(["find", QUESTION, "--store", "index"]) == 0
    output = capsys.readouterr().out
    assert SOURCE in output and ENGLISH in output
    assert main(["find", QUESTION, "--store", "index", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert SOURCE in payload["results"][0]["text_original"]
    citation = payload["results"][0]["citation"]
    assert (citation["snippet"], citation["text_original"]) == (ENGLISH, SOURCE)
    assert citation["language"] == "es"
    assert main(["search", QUESTION]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "1. team, Ada, 00:00:01, position 1", f"   {ENGLISH}", f"   {SOURCE}"
    ]


def test_long_original_output(bilingual, capsys):
    original = "á" * 200 + "tail"
    english = "a" * 200 + "tail"
    with duckdb.connect(str(bilingual / "layers.duckdb")) as conn:
        conn.execute("UPDATE utterances SET text_original = ?, text = ?", [original, english])
    for command, option in [("find", "--type"), ("semantic", "--layer")]:
        args = [command, QUERY, option, "utterance", "--limit", "1", "--store", "index"]
        assert main(args) == 0
        line, = capsys.readouterr().out.splitlines()
        assert line.split("\t")[-3:-1] == [english[:200], original[:200]]
    assert main(["find", QUERY, "--type", "utterance", "--store", "index", "--json"]) == 0
    hit = json.loads(capsys.readouterr().out)["results"][0]
    assert (hit["text"], hit["text_original"]) == (english, original)


def test_cited_range(bilingual, capsys):
    with duckdb.connect(str(bilingual / "layers.duckdb")) as conn:
        segment, = conn.execute("SELECT segment_id FROM segments").fetchone()
        item = Item("first", segment, "decision", 1, 1, "Ada", {}, "Meeting schedule")
        publish_items(conn, "team", [item], HashEmbedder())
    hit, = find([store_ref(bilingual)], QUERY, Filters(("decision",)), 10, role=None)
    assert hit.text == "Meeting schedule"
    assert hit.source_text == ENGLISH
    assert hit.text_original == SOURCE
    assert hit.language == "es"
    assert main(["find", QUERY, "--type", "decision", "--store", "index"]) == 0
    out, err = capsys.readouterr()
    assert "Meeting schedule" in out and SOURCE in out
    assert err == ""


def test_multilingual(bilingual, monkeypatch):
    Path("mnv.yaml").write_text("language: {mode: multilingual}\n")
    assert main(["ingest", "team.srt", "--store", "other", "--embedder", "hash"]) == 0
    monkeypatch.setattr(translation, "translate", lambda *args: pytest.fail("Unexpected translation"))
    hit, = find([store_ref(Path("other"))], QUESTION, Filters(), 10, role=None)
    assert SOURCE in hit.text
    assert hit.text_original is hit.language is hit.source_text is None
