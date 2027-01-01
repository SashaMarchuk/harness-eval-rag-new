"""Offline question checks for TRN-004."""

import json
from pathlib import Path
from types import SimpleNamespace

import duckdb
import pytest

from mnv import find, local_translation, role_chat, translation
from mnv.cli import main
from mnv.config import load_config
from mnv.embeddings import HashEmbedder

GOLD = Path(__file__).parent / "eval" / "bench"
QUESTION = "Де посадять м’яту?"
REPLY = "Where will they plant mint?"


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("language: {mode: english}\n")
    return load_config()


@pytest.fixture
def stores():
    connections = []

    def create(languages, mode="english"):
        conn = duckdb.connect()
        connections.append(conn)
        conn.execute("CREATE TABLE store_info(key VARCHAR, value VARCHAR)")
        conn.execute("INSERT INTO store_info VALUES ('language.mode', ?)", [mode])
        conn.execute("CREATE TABLE utterances(language VARCHAR)")
        if languages:
            conn.executemany("INSERT INTO utterances VALUES (?)", [(code,) for code in languages])
        return conn

    yield create
    for conn in connections:
        conn.close()


@pytest.mark.parametrize("provider", ["local", "openai", "command"])
def test_question_length(config, stores, monkeypatch, provider):
    monkeypatch.setattr(translation, "_detector", lambda: SimpleNamespace(rank=lambda _: [("uk", 1)]))
    calls = []
    monkeypatch.setattr(translation, "translate", lambda _, text, lang: calls.append(text) or REPLY)
    config.models["translate"] = translation.RoleConfig(provider)
    conn = stores(["uk"])
    query = "я" * 1000
    assert translation.prepare_question(config, query, [conn]).text == REPLY
    long = query + "я"
    result = translation.prepare_question(config, long, [conn])
    assert result.text == long
    assert result.status == "not translated"
    assert calls == [query]


def test_ukrainian_find_json(config, monkeypatch, capsys):
    Path("garden.srt").write_text(
        "1\n00:00:01,000 --> 00:00:04,250\nAda: The mint grows near the shed.\n"
    )
    assert main(["ingest", "garden.srt", "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()
    inputs = []
    embed = HashEmbedder.embed_query
    tokens = find.keyword_tokens
    monkeypatch.setattr(HashEmbedder, "embed_query", lambda self, text: inputs.append(text) or embed(self, text))
    monkeypatch.setattr(find, "keyword_tokens", lambda text: inputs.append(text) or tokens(text))
    monkeypatch.setattr(local_translation, "load_model", lambda: {QUESTION: REPLY}.__getitem__)
    args = ["find", QUESTION, "--store", "index", "--type", "utterance"]
    assert main([*args, "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert inputs == [REPLY, REPLY]
    assert data["question_original"] == QUESTION
    assert data["question"] == REPLY
    assert data["question_language"] == "uk"
    assert data["translation_status"] == "translated"
    hit, = data["results"]
    assert hit["speakers"] == ["Ada"]
    assert hit["start_seconds"] == 1
    assert hit["keyword_matched"]
    assert main([*args, "--json", "--speaker", "Ben"]) == 0
    empty = json.loads(capsys.readouterr().out)
    assert empty == {**data, "results": []}
    assert main(args) == 0
    output = capsys.readouterr().out
    assert QUESTION in output and REPLY in output and "Ada" in output
    monkeypatch.setattr(translation, "translate", lambda *args: None)
    assert main(args) == 0
    assert "not translated" in capsys.readouterr().out
    assert inputs[-2:] == [QUESTION, QUESTION]


@pytest.mark.parametrize(("leader", "probability", "expected"), [
    ("uk", 0.4, "uk"), ("uk", 0.399, "es"), ("zh", 0.9, "zh"), ("en", 0.4, "en"),
])
def test_threshold(config, stores, monkeypatch, leader, probability, expected):
    ranking = [(leader, probability), ("es", 0.3), ("en", 0.2)]
    monkeypatch.setattr(translation, "_detector", lambda ranking=ranking: SimpleNamespace(rank=lambda _: ranking))
    calls = []
    monkeypatch.setattr(translation, "translate", lambda c, t, lang: calls.append(lang) or REPLY)
    question = translation.prepare_question(config, "X", [stores(["es"] + ["en"] * 9)])
    assert question.language == expected
    assert calls == ([] if expected in {"en", "zh"} else [expected])


def test_collection_shares(config, stores, monkeypatch):
    first = stores(["fr"] + ["en"] * 9)
    second = stores(["es"] + ["en"] * 9)
    below = stores(["de"] + ["en"] * 10)
    empty = stores([])
    monkeypatch.setattr(translation, "translate", lambda *args: REPLY)
    for code in ("fr", "es"):
        ranking = [("zh", 0.35), ("de", 0.2), (code, 0.15), ("en", 0.1)]
        monkeypatch.setattr(translation, "_detector", lambda ranking=ranking: SimpleNamespace(rank=lambda _: ranking))
        question = translation.prepare_question(config, "X", [first, second, below, empty])
        assert question.language == code
        assert translation.prepare_question(config, "X", [below, empty]).language == "en"
    legacy = stores([], "multilingual")
    assert translation.prepare_question(config, "X", [legacy]).status == "multilingual"


@pytest.mark.parametrize("reply", [None, "", " " * 6, "x" * 1000, RuntimeError("private")])
def test_failure(config, stores, monkeypatch, reply):
    def fake(*args):
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(translation, "translate", fake)
    question = translation.prepare_question(config, QUESTION, [stores([])])
    assert question.text == QUESTION
    assert question.status == "not translated"


@pytest.mark.parametrize("bilingual", [False, True])
def test_offline_accuracy(config, stores, monkeypatch, bilingual):
    calls = []
    monkeypatch.setattr(translation, "translate", lambda c, t, lang: calls.append(t) or REPLY)
    english = stores(["en"])
    other = {}
    errors = 0
    rows = (GOLD / "retrieval-gold-other-language.jsonl").read_text().splitlines()
    assert len(rows) == 60
    for line in rows:
        row = json.loads(line)
        code = row["language"]
        if code not in other:
            other[code] = stores(["en", code])
        conn = other[code] if bilingual else english
        question = translation.prepare_question(config, row["query"], [conn])
        errors += question.language != code
    calls.clear()
    rows = (GOLD / "retrieval-gold.jsonl").read_text().splitlines()
    assert len(rows) == 240
    conn = stores(["en", "uk"]) if bilingual else english
    for line in rows:
        translation.prepare_question(config, json.loads(line)["query"], [conn])
    print(f"bilingual={bilingual}: {errors}/60 wrong, {len(calls)}/240 English calls")
    assert errors <= 3
    assert len(calls) <= 2
    calls.clear()
    for text in ("Atlas budget", "pricing decision", "who owns billing"):
        assert translation.prepare_question(config, text, [english]).text == text
    assert not calls


def test_unsupported_japanese(config, stores, monkeypatch):
    text = "週末の予定は？"
    monkeypatch.setattr(translation, "translate", lambda *args: pytest.fail("unexpected translation"))
    question = translation.prepare_question(config, text, [stores(["en"])])
    assert question == translation.Question(text, text, "ja", "not translated")
    assert question.lines() == [f"Question (ja): {text}", f"Search (not translated): {text}"]


def test_unsupported_and_unavailable(config, stores, monkeypatch):
    def unavailable():
        raise ImportError("missing runtime")

    monkeypatch.setattr(local_translation, "load_model", unavailable)
    question = translation.prepare_question(config, QUESTION, [stores([])])
    assert question.status == "not translated"
    ranking = [("zh", 0.8), ("en", 0.2)]
    monkeypatch.setattr(translation, "_detector", lambda ranking=ranking: SimpleNamespace(rank=lambda _: ranking))
    monkeypatch.setattr(translation, "translate", lambda *args: pytest.fail("unsupported language"))
    question = translation.prepare_question(config, "X", [stores(["zh"])])
    assert question.language == "zh"
    assert question.status == "not translated"


def test_configured_provider(config, stores, monkeypatch):
    Path("mnv.yaml").write_text("models: {translate: {type: openai, model: fake}}\n")
    configured = load_config()
    monkeypatch.setattr(translation, "_detector", lambda: SimpleNamespace(rank=lambda _: [("zh", 0.8)]))
    calls = []
    monkeypatch.setattr(translation, "translate", lambda c, t, lang: calls.append(c.models["translate"].provider) or REPLY)
    question = translation.prepare_question(configured, "X", [stores([])])
    assert question.text == REPLY
    assert calls == ["openai"]


def test_plain_text_recording_credentials(config, stores, monkeypatch):
    Path("mnv.yaml").write_text(
        "models: {translate: {type: openai, model: fake, base_url: http://localhost, api_key_env: KEY}}"
    )
    monkeypatch.setenv("KEY", "synthetic-private-value")
    configured = load_config()
    store = stores([])
    replies = iter(["synthetic-private-value", 'Where is the "mint?'])
    monkeypatch.setattr(translation.OpenAIProvider, "chat", lambda *args: next(replies))
    with role_chat.replay(Path("cache"), record=True):
        assert translation.prepare_question(configured, QUESTION, [store]).status == "not translated"
        assert not Path("cache/replies.jsonl").exists()
        result = translation.prepare_question(configured, QUESTION, [store])
        assert result.text == 'Where is the "mint?'
    with role_chat.replay(Path("cache")):
        assert translation.prepare_question(configured, QUESTION, [store]) == result


def test_mixed_store_inputs(config, monkeypatch):
    Path("garden.srt").write_text(
        "1\n00:00:01,000 --> 00:00:04,250\nAda: The mint grows near the shed.\n"
    )
    for folder, mode in [("english", "english"), ("other", "multilingual")]:
        Path("mnv.yaml").write_text(f"language: {{mode: {mode}}}\n")
        assert main(["ingest", "garden.srt", "--embedder", "hash", "--store", folder]) == 0
    calls = []
    monkeypatch.setattr(translation, "translate", lambda c, t, lang: calls.append(t) or REPLY)
    inputs = []
    embed = HashEmbedder.embed_query
    monkeypatch.setattr(HashEmbedder, "embed_query", lambda self, text: inputs.append(text) or embed(self, text))
    refs = [find.store_ref(Path(folder)) for folder in ("english", "other")]
    hits, question = find.search(refs, QUESTION, find.Filters(), 10, role=None, config=config)
    assert inputs == [REPLY, QUESTION]
    assert calls == [QUESTION]
    assert question.text == REPLY
    assert {hit.collection: hit.language for hit in hits} == {"english": "en", "other": None}
    with pytest.raises(find.StoreError):
        find.search([*refs, find.store_ref(Path("missing"))], QUESTION, find.Filters(), 10,
                    role=None, config=config)
    assert calls == [QUESTION]
