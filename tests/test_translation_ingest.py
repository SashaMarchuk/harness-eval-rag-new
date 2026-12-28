"""Offline checks for TRN-001, TRN-003, TRN-005 and TRN-007."""

import asyncio
import builtins
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import duckdb
import mcp
import pytest

from mnv import local_translation, translation
from mnv.cli import main
from mnv.command_provider import CommandProvider
from mnv.config import load_config
from mnv.embeddings import HashEmbedder
from mnv.find import Filters, bm25_scores
from mnv.mcp_server import create_server
from mnv.providers import OpenAIProvider
from mnv.role_chat import replay_key
from mnv.terms import keyword_tokens

SOURCE = "La próxima reunión será el lunes por la mañana"
ENGLISH = "The next meeting will be on Monday morning"
DB = Path("index/layers.duckdb")
PROVIDER = "{type: openai, model: fake, base_url: https://example.invalid/v1}"


def configure(mode="english", role="{type: local}"):
    Path("mnv.yaml").write_text(
        f"language: {{mode: {mode}}}\nmodels: {{translate: {role}}}\n", encoding="utf-8"
    )


def meeting(text):
    Path("team.srt").write_text(f"1\n00:00:01,000 --> 00:00:04,250\nAda: {text}", encoding="utf-8")


def ingest(*opts):
    return main(["ingest", "team.srt", "--embedder", "hash", *opts])


def forbidden(*args, **kwargs):
    pytest.fail("Unexpected model or provider call")


@pytest.fixture(autouse=True)
def offline(tmp_path, monkeypatch, request):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(OpenAIProvider, "__init__", forbidden)
    monkeypatch.setattr(CommandProvider, "__init__", forbidden)
    if "fake_model" not in request.fixturenames:
        monkeypatch.setattr(local_translation, "load_model", forbidden)
    if request.node.name != "test_local_runtime":
        monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    configure()
    meeting(SOURCE)


def record_fixture():
    configure(role=PROVIDER)
    key = replay_key("translate", "fake", translation.messages(SOURCE, "es"))
    Path("replay").mkdir()
    Path("replay/replies.jsonl").write_text(
        json.dumps({"key": key, "reply": ENGLISH}) + "\n", encoding="utf-8"
    )


def test_translation_cache_cannot_escape_store(capsys):
    outside = Path("outside")
    outside.mkdir()
    DB.parent.mkdir()
    (DB.parent / ".translations").symlink_to(outside.resolve(), target_is_directory=True)
    assert ingest() != 0
    assert "invalid translation cache path" in capsys.readouterr().err
    assert not DB.exists()
    assert not list(outside.iterdir())


def test_ingest_replay(capsys):
    record_fixture()
    assert ingest("--replay", "replay") == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)
    capsys.readouterr()
    assert ingest("--replay", "missing") == 1
    assert "replay miss" in capsys.readouterr().err
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)


def test_ingest_replay_uses_cached_embeddings_only(monkeypatch):
    record_fixture()

    def cached_embedder(alias, *, local_files_only=False):
        assert alias == "model2vec"
        assert local_files_only
        return HashEmbedder()

    monkeypatch.setattr("mnv.store.get_embedder", cached_embedder)
    assert main(["ingest", "team.srt", "--embedder", "model2vec", "--replay", "replay"]) == 0


def test_original_kept_and_searchable(monkeypatch, capsys):
    record_fixture()
    inputs = []
    embed = HashEmbedder.embed

    def spy(self, texts):
        inputs.extend(texts)
        return embed(self, texts)

    monkeypatch.setattr(HashEmbedder, "embed", spy)
    assert ingest("--replay", "replay") == 0
    assert ENGLISH in inputs
    assert all(SOURCE not in item for item in inputs)
    with duckdb.connect(str(DB), read_only=True) as conn:
        row = conn.execute(
            "SELECT utterance_id, text_original, text, language, speaker, "
            "start_seconds, end_seconds FROM utterances"
        ).fetchone()
        assert row[1:] == (SOURCE, ENGLISH, "es", "Ada", 1, 4.25)
        assert ENGLISH in conn.execute("SELECT text FROM windows").fetchone()[0]
        for phrase in (SOURCE, ENGLISH):
            scores = bm25_scores(conn, keyword_tokens(phrase), Filters(types=("utterance",)))
            assert scores[row[0]] > 0
    capsys.readouterr()
    assert main(["show", "team", "--store", "index"]) == 0
    assert capsys.readouterr().out.splitlines()[1:] == [f"1 00:00:01 Ada: {SOURCE}", f"  {ENGLISH}"]


@pytest.mark.parametrize("size", [0, 5 * len(SOURCE) + 200, 5 * len(SOURCE) + 201])
def test_bad_reply(monkeypatch, capsys, size):
    monkeypatch.setattr(translation, "translate", lambda *_: "a" * size)
    assert ingest() == 0
    failed = size != 5 * len(SOURCE) + 200
    assert f"translations failed: {int(failed)}" in capsys.readouterr().out
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (
            SOURCE if failed else "a" * size,
        )


def test_short_and_english(monkeypatch):
    texts = (ENGLISH, "ok", "Ada Smith")
    Path("team.txt").write_text("\n".join(f"Ada: {text}" for text in texts))
    monkeypatch.setattr(translation, "translate", forbidden)
    assert main(["ingest", "team.txt", "--embedder", "hash"]) == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances ORDER BY position").fetchall() == [
            (text,) for text in texts
        ]
        assert conn.execute(
            "SELECT tf FROM terms WHERE item_type='utterance' AND term='meeting'"
        ).fetchone() == (1,)


@pytest.mark.parametrize("probability", [0.899, 0.9])
def test_language_threshold(monkeypatch, probability):
    calls = []
    monkeypatch.setattr(translation, "detect", lambda _: ("es", probability))
    monkeypatch.setattr(translation, "translate", lambda *args: calls.append(args) or ENGLISH)
    assert ingest() == 0
    assert len(calls) == int(probability >= 0.9)


def test_local_runtime(monkeypatch, capsys):
    original_import = builtins.__import__

    def unavailable(name, *args, **kwargs):
        if name == "sentencepiece":
            raise ModuleNotFoundError(name)
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", unavailable)
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-placeholder")
    Path("mnv.yaml").write_text("language: {mode: english}\n")
    assert load_config().models["translate"].provider == "local"
    meeting(ENGLISH)
    assert ingest() == 0
    capsys.readouterr()
    before = DB.read_bytes()
    meeting(SOURCE)
    Path("other.txt").write_text(f"Ada: {ENGLISH}\n")
    assert main(["ingest", ".", "--embedder", "hash", "--store", "fresh"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("mnv: error:") and len(err.splitlines()) == 1
    assert "uv sync --extra translate" in err and "language.mode: multilingual" in err
    assert not Path("fresh/layers.duckdb").exists()
    assert main(["ingest", ".", "--embedder", "hash"]) == 1
    assert DB.read_bytes() == before


def test_unsupported_language(monkeypatch, capsys):
    monkeypatch.setattr(translation, "detect", lambda _: ("ja", 1.0))
    assert ingest() == 0
    assert "unsupported: 1 (ja: 1)" in capsys.readouterr().out
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text, language FROM utterances").fetchone() == (SOURCE, "ja")


def test_local_languages(monkeypatch):
    assert {"no", "sdh"} <= local_translation.SUPPORTED
    assert local_translation.SUPPORTED <= set(translation._detector().nb_classes) - {"en"}
    italian = "La prossima riunione sarà lunedì mattina"
    meeting(italian)
    monkeypatch.setattr(translation, "detect", lambda _: ("it", 1.0))
    Path("replay").mkdir()
    key = replay_key("translate", translation._model(load_config()), translation.messages(italian, "it"))
    Path("replay/replies.jsonl").write_text(json.dumps({"key": key, "reply": ENGLISH}) + "\n")
    assert ingest("--replay", "replay") == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text, language FROM utterances").fetchone() == (ENGLISH, "it")


@pytest.fixture
def fake_model(monkeypatch):
    calls = []

    def tokenizer(text, **kw):
        assert text.startswith(">>eng<< ")
        calls.append(text.removeprefix(">>eng<< "))
        return {"input_ids": SimpleNamespace(shape=(1, len(text.split())))}

    def generate(**kwargs):
        assert kwargs["forced_eos_token_id"] is None
        return [[0, 1]]

    model = SimpleNamespace(
        config=SimpleNamespace(max_position_embeddings=len(SOURCE.split()) + 1),
        generation_config=SimpleNamespace(eos_token_id=1),
        generate=generate,
    )
    model.cpu = model.eval = lambda: model
    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(inference_mode=lambda: lambda fn: fn))
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(
        MarianTokenizer=SimpleNamespace(from_pretrained=lambda *a, **kw: tokenizer),
        MarianMTModel=SimpleNamespace(from_pretrained=lambda *a, **kw: model),
    ))
    tokenizer.decode = lambda *a, **kw: ENGLISH
    yield model, calls
    local_translation.load_model.cache_clear()


def test_local_input_limit(fake_model, monkeypatch, capsys):
    Path("team.txt").write_text(f"Ada: {SOURCE} extra\nAda: {SOURCE}")
    monkeypatch.setattr(translation, "detect", lambda _: ("es", 1.0))
    assert main(["ingest", "team.txt", "--embedder", "hash"]) == 0
    assert "translations failed: 1" in capsys.readouterr().out
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchall() == [(SOURCE + " extra",), (ENGLISH,)]


def test_end_token_at_limit(fake_model):
    model, _ = fake_model
    model.generate = lambda **kwargs: [[0] * 256 + [1]]
    assert local_translation.load_model()(SOURCE) == ENGLISH


def test_ordered_sentences(fake_model, monkeypatch):
    _, calls = fake_model
    sentences = [f"Frase {n}." for n in range(30)]
    monkeypatch.setattr(translation, "detect", lambda _: ("es", 1.0))
    meeting(" ".join(sentences))
    assert ingest() == 0
    assert calls == sentences
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (" ".join([ENGLISH] * 30),)


@pytest.mark.parametrize("mark", ["", ",", ";", ":"])
def test_long_spans(mark):
    words = [str(n) for n in range(100)]
    for n in (10, 21, 30, 60):
        words[n - 1] += mark
    pieces = list(local_translation.pieces(" ".join(words)))
    assert [len(piece.split()) for piece in pieces] == ([30, 30, 40] if mark else [40, 40, 20])
    assert " ".join(pieces).split() == words


def test_sentence_marks():
    text = "Dr. A 3.14... B？！ C… D．E。F！G？H\r\nI"
    pieces = list(local_translation.pieces(text))
    assert pieces == ["Dr.", "A 3.", "14...", "B？！", "C…", "D．", "E。", "F！", "G？", "H", "I"]
    assert "".join(pieces).replace(" ", "") == "".join(text.split())


@pytest.mark.parametrize("overflow", [True, False])
def test_piece_failure_retry(fake_model, monkeypatch, capsys, overflow):
    model, calls = fake_model
    monkeypatch.setattr(translation, "detect", lambda _: ("es", 1.0))
    source = f"Hola. {SOURCE}"
    meeting(source)
    generate = model.generate
    if overflow:
        model.config.max_position_embeddings = 3
    else:
        def exhausted(**kwargs):
            if len(calls) == 2:
                return [[0] * model.generation_config.max_length]
            return generate(**kwargs)

        model.generate = exhausted
    assert ingest("--record", "recorded") == 0
    assert "translations failed: 1" in capsys.readouterr().out
    assert not list((DB.parent / ".translations").glob("*"))
    assert not Path("recorded/replies.jsonl").exists()
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text, text_original FROM utterances").fetchone() == (source, source)
    model.config.max_position_embeddings = 512
    model.generate = generate
    assert ingest() == 0
    assert ingest() == 0
    assert calls == ["Hola.", SOURCE] * 2
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (f"{ENGLISH} {ENGLISH}",)


def test_previous_local_cache(monkeypatch):
    monkeypatch.setattr(translation, "detect", lambda _: ("es", 1.0))
    identity = json.dumps(["local", None, [local_translation.LOCAL_MODEL_ID, local_translation.LOCAL_REVISION]])
    key = replay_key("translate", identity, translation.messages(SOURCE, "es"))
    folder = DB.parent / ".translations"
    folder.mkdir(parents=True)
    (folder / key).write_text("Incomplete")
    calls = []
    monkeypatch.setattr(translation, "translate", lambda *args: calls.append(args) or ENGLISH)
    assert ingest() == 0
    meeting(SOURCE + " ")
    assert ingest() == 0
    assert len(calls) == 1
    assert len(list(folder.iterdir())) == 2


def test_local_adapter(monkeypatch):
    calls = []

    def fake(text):
        calls.append(text)
        return ENGLISH

    monkeypatch.setattr(local_translation, "load_model", lambda: fake)
    assert ingest() == 0
    assert calls == [SOURCE]
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)


@pytest.mark.parametrize(
    "role", [PROVIDER, "{type: ollama, model: fake}", "{type: command, argv: [fake]}"]
)
def test_explicit_provider(monkeypatch, role):
    configure(role=role)
    meeting(SOURCE + ". " + SOURCE)
    calls = []

    def reply(self, messages, *args, **kwargs):
        calls.append(messages)
        return json.dumps(ENGLISH).encode() if isinstance(self, CommandProvider) else ENGLISH

    for adapter, method in [(OpenAIProvider, "chat"), (CommandProvider, "request")]:
        monkeypatch.setattr(adapter, "__init__", lambda *a, **kw: None)
        monkeypatch.setattr(adapter, method, reply)
    monkeypatch.setattr(OpenAIProvider, "close", lambda self: None)
    assert ingest("--record", "recorded") == 0
    assert calls == [translation.messages(SOURCE + ". " + SOURCE, "es")]
    assert ingest("--store", "second", "--replay", "recorded") == 0
    assert len(calls) == 1
    with duckdb.connect("second/layers.duckdb", read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)


def test_config_override():
    Path("mnv.yaml").write_text("{}")
    assert load_config().language_mode == "multilingual"
    config = load_config(
        environ={
            "MNV_LANGUAGE__MODE": "english",
            "MNV_MODELS__TRANSLATE__TYPE": "ollama",
            "MNV_MODELS__TRANSLATE__MODEL": "fake",
        }
    )
    assert config.language_mode == "english"
    assert config.models["translate"].provider == "openai"


def test_interrupted_ingest():
    texts = [f"{SOURCE} {i}" for i in range(120)]
    Path("team.txt").write_text("\n".join(f"Ada: {text}" for text in texts))
    child = """
import os
from mnv import translation
from mnv.cli import main

def fake(config, text, language):
    if os.environ["INTERRUPT"] == "yes" and text.endswith(" 50"):
        os._exit(42)
    with open("calls", "a") as output:
        print(text, file=output)
    return "Example " + text.split()[-1]

translation.translate = fake
translation.local_translation.check_runtime = lambda: None
translation.detect = lambda text: ("es", 1.0)
raise SystemExit(main(["ingest", "team.txt", "--embedder", "hash"]))
"""

    def run(flag):
        return subprocess.run(
            [sys.executable, "-c", child],
            env={**os.environ, "INTERRUPT": flag},
            capture_output=True,
            text=True,
            check=False,
        )

    assert run("yes").returncode == 42
    assert Path("calls").read_text().splitlines() == texts[:50]
    assert not DB.exists()
    result = run("no")
    assert result.returncode == 0, result.stderr
    assert Path("calls").read_text().splitlines() == texts
    assert "Translated 100 utterances, 20 left" in result.stderr
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT count(*) FROM utterances").fetchone() == (120,)


def test_retry_failed(monkeypatch):
    replies = iter(["", ENGLISH])
    monkeypatch.setattr(translation, "translate", lambda *_: next(replies))
    assert ingest() == 0
    assert ingest() == 0
    assert ingest() == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)


def test_cache_identity(monkeypatch):
    calls = []
    monkeypatch.setattr(translation, "translate", lambda *args: calls.append(args) or ENGLISH)
    assert ingest() == 0

    def reingest():
        path = Path("team.srt")
        path.write_text(path.read_text() + "\n")
        assert ingest() == 0

    reingest()
    assert len(calls) == 1
    monkeypatch.setattr(local_translation, "LOCAL_REVISION", "other-revision")
    reingest()
    monkeypatch.setattr(translation, "detect", lambda _: ("fr", 1.0))
    reingest()
    configure(role=PROVIDER)
    reingest()
    configure(role=PROVIDER.replace("fake", "new-model"))
    reingest()
    assert len(calls) == 5


@pytest.mark.parametrize("mode, other", [("english", "multilingual"), ("multilingual", "english")])
def test_mode_mismatch(monkeypatch, capsys, mode, other):
    configure(mode)
    monkeypatch.setattr(translation, "translate", lambda *_: ENGLISH)
    assert ingest() == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute(
            "SELECT value FROM store_info WHERE key='language.mode'"
        ).fetchone() == (mode,)
    before = DB.read_bytes()
    capsys.readouterr()
    configure(other)
    monkeypatch.setattr(HashEmbedder, "embed", forbidden)
    monkeypatch.setattr(translation, "translate", forbidden)
    for args in (
        ["find", SOURCE, "--store", "index"],
        ["show", "team", "--store", "index"],
        ["ingest", "team.srt", "--embedder", "hash"],
    ):
        assert main(args) == 1
        err = capsys.readouterr().err
        assert err.startswith("mnv: error:") and len(err.splitlines()) == 1
        assert mode in err and other in err and "mnv ingest" in err
        assert DB.read_bytes() == before


def test_legacy_store():
    configure("multilingual")
    assert ingest() == 0
    with duckdb.connect(str(DB)) as conn:
        conn.execute("DELETE FROM store_info WHERE key='language.mode'")
        conn.execute("ALTER TABLE utterances DROP COLUMN IF EXISTS text_original")
        conn.execute("ALTER TABLE utterances DROP COLUMN IF EXISTS language")
    assert main(["show", "team", "--store", "index"]) == 0
    meeting(ENGLISH)
    assert ingest() == 0
    configure()
    assert main(["find", ENGLISH, "--store", "index"]) == 1


def test_mixed_stores(monkeypatch, capsys):
    monkeypatch.setattr(translation, "translate", lambda *_: ENGLISH)
    assert ingest("--store", "index/first") == 0
    configure("multilingual")
    Path("other.txt").write_text(f"Ada: {SOURCE}\n")
    assert main(["ingest", "other.txt", "--store", "index/second", "--embedder", "hash"]) == 0
    with Path("mnv.yaml").open("a") as stream:
        stream.write("collections: {first: {}, second: {}}\n")
    capsys.readouterr()
    assert main(["find", SOURCE, "--type", "utterance"]) == 0
    out = capsys.readouterr().out
    assert "first" in out and "second" in out
    assert ENGLISH in out and SOURCE in out

    async def search_one():
        async with mcp.Client(create_server(config=load_config())) as client:
            return await client.call_tool("search", {"query": SOURCE, "collections": ["first"]})

    result = asyncio.run(search_one())
    assert result.is_error
    message = result.content[0].text
    assert "english" in message and "multilingual" in message and "mnv build" in message


def test_collection_build(monkeypatch):
    with Path("mnv.yaml").open("a") as stream:
        stream.write("""sources:
  team: {type: folder, path: meetings}
collections: {eng: {}}
routing:
  rules:
    - {folder: "eng/", collection: eng}
""")
    path = Path("meetings/eng/team.txt")
    path.parent.mkdir(parents=True)
    path.write_text(f"Ada: {SOURCE}\n")
    calls = []
    monkeypatch.setattr(translation, "translate", lambda *args: calls.append(args) or ENGLISH)
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    db = Path("index/eng/layers.duckdb")
    before = db.read_bytes()
    assert main(["build"]) == 0
    assert db.read_bytes() == before
    assert len(calls) == 1
    path.write_text(f"Ada: {SOURCE} 2\n")
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert len(calls) == 2
    with duckdb.connect(str(db), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)
        assert bm25_scores(conn, keyword_tokens(SOURCE), Filters(types=("utterance",)))
    db.rename("old.duckdb")
    assert main(["build"]) == 0
    assert db.exists()
