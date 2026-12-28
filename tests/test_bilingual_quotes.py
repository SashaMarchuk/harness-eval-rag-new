"""Validate quotes and cache reuse using synthetic English-mode evidence."""

from contextlib import closing
from pathlib import Path

import duckdb

from mnv import local_translation
from mnv.cli import main
from mnv.enrich import meeting_source
from mnv.enrich_store import read_meetings


def test_bilingual_quotes(tmp_path, monkeypatch, capsys, offline_network):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text(
        "language: {mode: english}\n"
        "models: {embed: {type: hash}, summarize: {type: command, argv: [unused]}}\n"
        "sources: {team: {type: folder, path: meetings}}\n"
        "collections: {team: {}}\nrouting: {rules: [{folder: team/, collection: team}]}\n"
    )
    folder = Path("meetings/team")
    folder.mkdir(parents=True)
    originals = ["La reunión será el lunes", "El presupuesto está aprobado", "La fecha es definitiva"]
    translations = dict(zip(originals, [
        "The meeting is on Monday", "The budget is approved", "The date is final"
    ], strict=True))
    (folder / "plan.srt").write_text("\n\n".join(
        f"{i}\n00:00:0{i},000 --> 00:00:0{i},900\n{'Ada' if i != 2 else 'Jules'}: {text}"
        for i, text in enumerate(originals, 1)
    ))
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: translations.__getitem__)
    monkeypatch.setattr("mnv.translation.meeting_languages", lambda texts: ["es" for _ in texts])
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    capsys.readouterr()

    def quote(text, speaker="Ada"):
        return {"type": "quote", "speaker": speaker, "text": text,
                "first_utterance": 1, "last_utterance": 2}

    spanish = "LUNES   el presupuesto"
    english = "Monday the budget"
    items = [
        quote(spanish), quote(english), quote("lunes the budget"), quote("Monday el presupuesto"),
        quote("La fecha es definitiva"), quote("The date is final"), quote(english, "Bob"),
    ]
    calls = []

    def reply(config, role, messages, schema, **kwargs):
        assert role == "summarize"
        calls.append(messages[0]["content"])
        if "items" in schema["properties"]:
            return {"title": "Meeting plan", "summary": "The budget is approved.", "items": items}
        return {"summary": "The meeting is on Monday."}

    monkeypatch.setattr("mnv.enrich.chat_role_json", reply)
    store = Path("index/team/layers.duckdb")
    assert main(["enrich"]) == 0
    assert "5 items dropped" in capsys.readouterr().out
    assert len(calls) == 2
    with closing(duckdb.connect(str(store), read_only=True)) as db:
        assert {row[0] for row in db.execute("SELECT text FROM items").fetchall()} == {spanish, english}
    assert main(["enrich"]) == 0
    assert len(calls) == 2
    before = meeting_source(read_meetings(store)[0])
    with closing(duckdb.connect(str(store))) as db:
        db.execute("UPDATE utterances SET text_original = 'La reunión será el martes' WHERE position = 1")
    assert meeting_source(read_meetings(store)[0]) != before
    assert main(["enrich"]) == 0
    with closing(duckdb.connect(str(store), read_only=True)) as db:
        assert db.execute("SELECT text FROM items").fetchall() == [(english,)]
