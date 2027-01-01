"""Offline checks for TRN-001, TRN-003, TRN-005 and TRN-007."""

import asyncio
import builtins
import json
import os
import subprocess
import sys
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace

import duckdb
import mcp
import numpy as np
import pytest

from mnv import local_translation, read_budget, translation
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
    monkeypatch.setenv("MNV_INDEX_DIR", "index")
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


def test_nested_translation_replay(monkeypatch):
    monkeypatch.setattr(local_translation, "check_runtime", forbidden)
    record_fixture()
    for folder in ("a", "b"):
        target = Path("batch", folder, "team.srt")
        target.parent.mkdir(parents=True)
        target.write_bytes(Path("team.srt").read_bytes())
    assert main(["ingest", "batch", "--embedder", "hash", "--replay", "replay"]) == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        rows = conn.execute("SELECT meeting_id, text FROM utterances ORDER BY meeting_id").fetchall()
        assert len(rows) == 2
        assert rows[0][0] == "team"
        assert rows[1][0].startswith("team-")
        assert [text for _, text in rows] == [ENGLISH, ENGLISH]


def test_ingest_replay(capsys, monkeypatch):
    monkeypatch.setattr(local_translation, "check_runtime", forbidden)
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
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: "a" * size)
    assert ingest() == 0
    failed = size != 5 * len(SOURCE) + 200
    assert f"translations failed: {int(failed)}" in capsys.readouterr().out
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (
            SOURCE if failed else "a" * size,
        )


def test_short_and_english():
    texts = (ENGLISH, "ok", "Ada Smith")
    Path("team.txt").write_text("\n".join(f"Ada: {text}" for text in texts))
    assert main(["ingest", "team.txt", "--embedder", "hash"]) == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances ORDER BY position").fetchall() == [
            (text,) for text in texts
        ]
        assert conn.execute(
            "SELECT tf FROM terms WHERE item_type='utterance' AND term='meeting'"
        ).fetchone() == (1,)


@pytest.mark.parametrize("probability, expected", [(0.899, "en"), (0.9, "es")])
def test_language_threshold(monkeypatch, probability, expected):
    def rank(text):
        if text == SOURCE:
            return [("es", probability), ("en", 1 - probability)]
        return [("en", 1.0)]

    monkeypatch.setattr(translation, "_detector", lambda: SimpleNamespace(rank=rank))
    assert translation.meeting_languages([SOURCE] + [ENGLISH] * 10)[0] == expected


@pytest.mark.parametrize("weight, expected", [(0.499, "en"), (0.5, "es")])
def test_short_meeting_votes(monkeypatch, weight, expected):
    scores = {
        "sí": [("es", weight), ("en", 0.3)],
        "yes": [("en", 0.5)],
    }
    monkeypatch.setattr(translation, "_detector", lambda: SimpleNamespace(rank=scores.__getitem__))
    assert translation.meeting_languages(["sí"] + ["yes"] * 9)[0] == expected
    assert translation.meeting_languages(["sí"] + ["yes"] * 10)[0] == "en"


@pytest.mark.parametrize("letter", list("漢あカกກកက"))
def test_script_length(letter):
    assert translation.eligible(letter * 6)
    assert not translation.eligible(letter * 5 + "?!")
    assert not translation.eligible("漢字abcd")
    assert translation.eligible("a\tb c")


def test_short_summary(monkeypatch, capsys):
    texts = ["ok", "はい", "明日の会議は午前十時から始まります", "sí", SOURCE]
    codes = ["en", "ja", "ja", "es", "es"]
    monkeypatch.setattr(translation, "meeting_languages", lambda _: codes)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: "")
    Path("team.txt").write_text("\n".join(f"Ada: {text}" for text in texts))
    assert main(["ingest", "team.txt", "--embedder", "hash"]) == 0
    assert "translations failed: 1, unsupported: 1 (ja: 1), too short: 2" in capsys.readouterr().out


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
    monkeypatch.setattr(translation, "meeting_languages", lambda texts: ["ja" for _ in texts])
    assert ingest() == 0
    assert "unsupported: 1 (ja: 1)" in capsys.readouterr().out
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text, language FROM utterances").fetchone() == (SOURCE, "ja")


def test_local_languages():
    assert {"no", "sdh"} <= local_translation.SUPPORTED
    assert local_translation.SUPPORTED <= set(translation._detector().nb_classes) - {"en"}
    italian = "La prossima riunione sarà lunedì mattina"
    meeting(italian)
    Path("replay").mkdir()
    key = replay_key("translate", translation._model(load_config()), translation.messages(italian, "it"))
    Path("replay/replies.jsonl").write_text(json.dumps({"key": key, "reply": ENGLISH}) + "\n")
    assert ingest("--replay", "replay") == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text, language FROM utterances").fetchone() == (ENGLISH, "it")


@pytest.fixture
def fake_model(monkeypatch):
    local_translation._load_model.cache_clear()
    calls = []

    def tokenizer(texts, **kw):
        assert kw["padding"]
        assert all(text.startswith(">>eng<< ") for text in texts)
        calls.extend(text.removeprefix(">>eng<< ") for text in texts)
        lengths = [len(text.split()) for text in texts]
        mask = np.arange(max(lengths)) < np.array(lengths)[:, None]
        return {"input_ids": mask, "attention_mask": mask.view(Mask)}

    def generate(**kwargs):
        assert kwargs["forced_eos_token_id"] is None
        return [[0, 1]] * len(kwargs["input_ids"])

    model = SimpleNamespace(
        config=SimpleNamespace(max_position_embeddings=len(SOURCE.split()) + 1),
        generation_config=SimpleNamespace(eos_token_id=1),
        generate=generate,
    )
    model.cpu = model.eval = lambda: model
    class Mask(np.ndarray):
        def sum(self, dim):
            return np.asarray(self).sum(axis=dim)

    monkeypatch.setitem(sys.modules, "torch", SimpleNamespace(inference_mode=lambda: lambda fn: fn))
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(
        MarianTokenizer=SimpleNamespace(from_pretrained=lambda *a, **kw: tokenizer),
        MarianMTModel=SimpleNamespace(from_pretrained=lambda *a, **kw: model),
    ))
    tokenizer.decode = lambda *a, **kw: ENGLISH
    yield model, calls
    local_translation._load_model.cache_clear()


def test_parallel_local_calls(fake_model, monkeypatch):
    model, calls = fake_model
    loader = sys.modules["transformers"].MarianMTModel
    loads = []
    generate = model.generate

    def load(*args, **options):
        assert local_translation._model_lock.locked()
        loads.append(options)
        return model

    def batch(**kwargs):
        assert local_translation._model_lock.locked()
        return generate(**kwargs)

    monkeypatch.setattr(loader, "from_pretrained", load)
    monkeypatch.setattr(model, "generate", batch)
    start = Barrier(3, timeout=2)

    def run():
        with read_budget.read_budget(5):
            start.wait()
            return local_translation.load_model()(SOURCE)

    with ThreadPoolExecutor(3) as pool:
        futures = [pool.submit(run) for _ in range(3)]
        assert [future.result(timeout=6) for future in futures] == [ENGLISH] * 3
    assert len(loads) == 1
    assert calls == [SOURCE] * 3


def test_lock_wait_expires(fake_model):
    with local_translation._model_lock, read_budget.read_budget(0.01), pytest.raises(TimeoutError):
        local_translation.load_model()
    assert local_translation._load_model.cache_info().misses == 0


def test_expired_before_load(fake_model):
    with read_budget.read_budget(0), pytest.raises(TimeoutError):
        local_translation.load_model()
    assert local_translation._load_model.cache_info().misses == 0


def test_no_piece_after_timeout(fake_model, monkeypatch):
    model, calls = fake_model
    assert ingest() == 0
    calls.clear()
    generate = model.generate
    now = [0]
    monkeypatch.setattr(read_budget, "monotonic", lambda: now[0])

    def expire(**kwargs):
        now[0] = 1
        return generate(**kwargs)

    monkeypatch.setattr(model, "generate", expire)
    with (
        duckdb.connect(str(DB), read_only=True) as conn,
        read_budget.read_budget(1),
        pytest.raises(TimeoutError),
    ):
        translation.prepare_question(load_config(), f"{SOURCE}. {SOURCE}", [conn])
    assert calls == [SOURCE + "."]


@pytest.mark.parametrize("missing", ["MarianTokenizer", "MarianMTModel"])
def test_server_cache_miss(fake_model, monkeypatch, missing):
    assert ingest() == 0
    local_translation._load_model.cache_clear()
    transformers = sys.modules["transformers"]
    for name in ("MarianTokenizer", "MarianMTModel"):
        loader = getattr(transformers, name)
        original = loader.from_pretrained

        def load(*args, original=original, name=name, **options):
            assert options["local_files_only"] is True
            if name == missing:
                raise OSError("missing weights")
            return original(*args, **options)

        monkeypatch.setattr(loader, "from_pretrained", load)
    with duckdb.connect(str(DB), read_only=True) as conn, read_budget.read_budget(5):
        result = translation.prepare_question(load_config(), SOURCE, [conn])
    assert result.text == SOURCE
    assert result.status == "not translated"


def test_long_import(monkeypatch):
    text = ("La reunión " * 100).strip()
    meeting(text)
    monkeypatch.setattr(translation, "meeting_languages", lambda _: ["es"])
    calls = []
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda piece: calls.append(piece) or ENGLISH)
    assert ingest() == 0
    assert " ".join(calls) == text
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (" ".join([ENGLISH] * 5),)


def test_local_input_limit(fake_model, monkeypatch, capsys):
    monkeypatch.setattr(translation, "meeting_languages", lambda _: ["es", "es"])
    Path("team.txt").write_text(f"Ada: {SOURCE} extra\nAda: {SOURCE}")
    assert main(["ingest", "team.txt", "--embedder", "hash"]) == 0
    assert "translations failed: 1" in capsys.readouterr().out
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchall() == [(SOURCE + " extra",), (ENGLISH,)]


def test_end_token_at_limit(fake_model):
    model, _ = fake_model
    model.generate = lambda **kwargs: [[0] * 256 + [1]]
    assert local_translation.load_model()(SOURCE) == ENGLISH


def test_padded_completion_alongside_exhausted_row(fake_model):
    model, _ = fake_model
    model.generate = lambda **kwargs: [[0, 2, 1] + [0] * 254, [0] + [3] * 256]
    assert local_translation.load_model().batch([SOURCE, SOURCE]) == [ENGLISH, None]


def test_ordered_sentences(fake_model, monkeypatch):
    _, calls = fake_model
    sentences = [f"Frase {n}." for n in range(30)]
    monkeypatch.setattr(translation, "meeting_languages", lambda _: ["es"])
    meeting(" ".join(sentences))
    assert ingest() == 0
    assert calls == sorted(sentences, key=len)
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
    assert pieces == ["Dr.", "A 3.14...", "B？！", "C…", "D．", "E。", "F！", "G？", "H", "I"]
    assert "".join(pieces).replace(" ", "") == "".join(text.split())


@pytest.mark.parametrize("overflow", [True, False])
def test_piece_failure_retry(fake_model, monkeypatch, capsys, overflow):
    model, calls = fake_model
    monkeypatch.setattr(translation, "meeting_languages", lambda _: ["es"])
    source = f"Hola. {SOURCE}"
    meeting(source)
    generate = model.generate
    if overflow:
        model.config.max_position_embeddings = 3
    else:
        def exhausted(**kwargs):
            if len(calls) == 2:
                return [[0, 1], [0] * model.generation_config.max_length]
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
    identity = json.dumps(["local", None, translation._model(load_config()), 2])
    key = replay_key("translate", identity, translation.messages(SOURCE, "es"))
    folder = DB.parent / ".translations"
    folder.mkdir(parents=True)
    (folder / key).write_text("Incomplete")
    calls = []
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: calls.append(text) or ENGLISH)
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
    monkeypatch.setattr(local_translation, "check_runtime", forbidden)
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


@pytest.mark.parametrize("record", [False, True])
def test_repeated_provider_utterances(monkeypatch, record):
    configure(role=PROVIDER)
    Path("team.txt").write_text(f"Ada: {SOURCE}\nBob: {SOURCE}\n")
    calls = []

    def reply(*args):
        calls.append(args)
        return ENGLISH if len(calls) == 1 else "Different reply"

    monkeypatch.setattr(translation, "translate", reply)
    progress = []
    original = translation.Translations._progress

    def track(self, *args):
        original(self, *args)
        progress.append(self.done)

    monkeypatch.setattr(translation.Translations, "_progress", track)
    opts = ["--record", "recorded"] if record else []
    assert main(["ingest", "team.txt", "--embedder", "hash", *opts]) == 0
    assert len(calls) == 1
    assert progress[-1] == 2
    if record:
        assert len(Path("recorded/replies.jsonl").read_text().splitlines()) == 1
        opts = ["--replay", "recorded"]
    assert main(["ingest", "team.txt", "--embedder", "hash", *opts]) == 0
    assert len(calls) == 1
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchall() == [(ENGLISH,)] * 2


def test_config_override():
    Path("mnv.yaml").write_text("{}")
    assert load_config().language_mode == "english"
    assert load_config().requested_mode is None
    config = load_config(
        environ={
            "MNV_LANGUAGE__MODE": "english",
            "MNV_MODELS__TRANSLATE__TYPE": "ollama",
            "MNV_MODELS__TRANSLATE__MODEL": "fake",
        }
    )
    assert config.requested_mode == "english"
    assert config.models["translate"].provider == "openai"


def test_interrupted_ingest():
    texts = [f"{SOURCE} {i:03}" for i in range(120)]
    Path("team.txt").write_text("\n".join(f"Ada: {text}" for text in texts))
    child = """
import os
from mnv import translation
from mnv.cli import main

def fake(text):
    if os.environ["INTERRUPT"] == "yes" and text.endswith(" 050"):
        os._exit(42)
    with open("calls", "a") as output:
        print(text, file=output)
    return "Example " + text.split()[-1]

translation.local_translation.check_runtime = lambda: None
translation.local_translation.load_model = lambda: fake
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
    assert "Translated 100 utterances, 20 left, 0 files left" in result.stderr
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT count(*) FROM utterances").fetchone() == (120,)


def test_retry_failed(monkeypatch):
    replies = iter(["", ENGLISH])
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: next(replies))
    assert ingest() == 0
    assert ingest() == 0
    assert ingest() == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)


def test_cache_identity(monkeypatch):
    calls = []
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: calls.append(text) or ENGLISH)
    assert ingest() == 0

    def reingest():
        path = Path("team.srt")
        path.write_text(path.read_text() + "\n")
        assert ingest() == 0

    reingest()
    assert len(calls) == 1
    monkeypatch.setattr(local_translation, "LOCAL_REVISION", "other-revision")
    reingest()
    monkeypatch.setattr(translation, "meeting_languages", lambda texts: ["fr" for _ in texts])
    reingest()
    monkeypatch.setattr(translation, "translate", lambda *args: calls.append(args) or ENGLISH)
    configure(role=PROVIDER)
    reingest()
    configure(role=PROVIDER.replace("fake", "new-model"))
    reingest()
    assert len(calls) == 5


@pytest.mark.parametrize("mode, other", [("english", "multilingual"), ("multilingual", "english")])
def test_mode_mismatch(monkeypatch, capsys, mode, other):
    configure(mode)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: ENGLISH)
    assert ingest() == 0
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute(
            "SELECT value FROM store_info WHERE key='language.mode'"
        ).fetchone() == (mode,)
    before = DB.read_bytes()
    capsys.readouterr()
    configure(other)
    monkeypatch.setattr(HashEmbedder, "embed", forbidden)
    for args in (
        ["find", SOURCE, "--store", "index"],
        ["show", "team", "--store", "index"],
        ["ingest", "team.srt", "--embedder", "hash"],
    ):
        assert main(args) == 1
        err = capsys.readouterr().err
        assert err.startswith("mnv: error:") and len(err.splitlines()) == 1
        assert mode in err and other in err and "mnv rebuild --store index" in err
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
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: ENGLISH)
    assert ingest("--store", "index/first") == 0
    configure("multilingual")
    Path("other.txt").write_text(f"Ada: {SOURCE}\n")
    assert main(["ingest", "other.txt", "--store", "index/second", "--embedder", "hash"]) == 0
    with Path("mnv.yaml").open("a") as stream:
        stream.write("collections: {first: {}, second: {}}\n")
    capsys.readouterr()
    assert main(["find", SOURCE, "--type", "utterance"]) == 1
    error = capsys.readouterr().err
    assert len(error.splitlines()) == 1
    assert "english" in error and "multilingual" in error and "mnv rebuild --collection first" in error
    config = Path("mnv.yaml")
    explicit = config.read_text()
    config.write_text(explicit.replace("language: {mode: multilingual}\n", ""))
    assert main(["find", SOURCE, "--type", "utterance"]) == 0
    out = capsys.readouterr().out
    assert "first" in out and "second" in out
    assert ENGLISH in out and SOURCE in out
    config.write_text(explicit)

    async def search_one():
        async with mcp.Client(create_server(config=load_config())) as client:
            return await client.call_tool("search", {"query": SOURCE, "collections": ["first"]})

    result = asyncio.run(search_one())
    assert result.is_error
    message = result.content[0].text
    assert "english" in message and "multilingual" in message and "mnv rebuild --collection first" in message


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
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: calls.append(text) or ENGLISH)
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


@pytest.mark.parametrize("languages", ["sss", "se", "seeee", "sfe", "eee", "jj"])
def test_meeting_languages(monkeypatch, capsys, languages):
    texts = {
        "s": "Vamos a hacerlo",
        "e": ENGLISH,
        "f": "Nous avons une réunion demain matin",
        "j": "明日の会議は午前十時から始まります",
    }
    codes = {"s": "es", "e": "en", "f": "fr", "j": "ja"}
    originals = [texts[code] for code in languages]
    Path("team.txt").write_text("\n".join(f"Ada: {text}" for text in originals))
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: "Translated " + text)
    assert main(["ingest", "team.txt", "--embedder", "hash"]) == 0
    assert f"unsupported: {languages.count('j')}" in capsys.readouterr().out
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute(
            "SELECT language, text_original, text FROM utterances ORDER BY position"
        ).fetchall() == [
            (codes[code], texts[code], texts[code] if code in "ej" else "Translated " + texts[code])
            for code in languages
        ]


@pytest.mark.parametrize("text, count", [
    ("Das Budget beträgt 1.000 Euro und die Version v1.2.3 läuft auf example.org seit gestern.", 1),
    ("El coste es 3.14 euros. Mañana enviamos la versión 2.5.1 a los clientes.", 2),
])
def test_sentence_identity(monkeypatch, text, count):
    calls = []
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda t: calls.append(t) or t)
    monkeypatch.setattr(translation, "meeting_languages", lambda _: ["es"])
    meeting(text)
    assert ingest() == 0
    assert len(calls) == count
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (text,)


def test_warning_isolation(fake_model, monkeypatch):
    tokenizer = sys.modules["transformers"].MarianTokenizer
    original = tokenizer.from_pretrained

    def load(*args, **kwargs):
        warnings.warn("Recommended: pip install sacremoses.")
        warnings.warn("Different warning")
        return original(*args, **kwargs)

    monkeypatch.setattr(tokenizer, "from_pretrained", load)
    with pytest.warns(UserWarning) as caught:
        local_translation.load_model()
    assert [str(w.message) for w in caught] == ["Different warning"]


def test_sorted_batches_restore_order(monkeypatch):
    sentences = [f"Frase {i}." for i in reversed(range(40))]
    batches = []

    def batch(texts):
        batches.append(texts)
        return [f"Reply {text.split()[1]}" for text in texts]

    monkeypatch.setattr(local_translation, "load_model", lambda: SimpleNamespace(batch=batch))
    monkeypatch.setattr(translation, "meeting_languages", lambda _: ["es"])
    meeting(" ".join(sentences))
    assert ingest() == 0
    assert [len(group) for group in batches] == [32, 8]
    assert batches[0] + batches[1] == sorted(sentences, key=len)
    with duckdb.connect(str(DB), read_only=True) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (
            " ".join(f"Reply {i}." for i in reversed(range(40))),
        )

@pytest.mark.parametrize("legacy", [True, False])
def test_unset_mode_existing_store(legacy, capsys):
    configure("multilingual")
    assert ingest() == 0
    if legacy:
        with duckdb.connect(str(DB)) as conn:
            conn.execute("DELETE FROM store_info WHERE key='language.mode'")
    Path("mnv.yaml").write_text("models: {embed: {type: hash}}")
    Path("next.txt").write_text(f"Ada: {SOURCE}\n")
    assert main(["ingest", "next.txt"]) == 0
    assert main(["find", SOURCE, "--store", "index"]) == 0
    assert SOURCE in capsys.readouterr().out
    with duckdb.connect(str(DB)) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchall() == [(SOURCE,)] * 2
        assert conn.execute("SELECT value FROM store_info WHERE key='language.mode'").fetchall() == (
            [] if legacy else [("multilingual",)]
        )
    configure()
    assert ingest() == 1
    capsys.readouterr()
    assert main(["find", SOURCE, "--store", "index"]) == 1
    error = capsys.readouterr().err
    assert len(error.splitlines()) == 1
    assert all(word in error for word in ("english", "multilingual", "mnv rebuild --store index"))


def missing_extra():
    raise local_translation.MissingExtra("Run uv sync --extra translate")


def test_implicit_missing_extra_retry(monkeypatch, capsys):
    Path("mnv.yaml").write_text("{}")
    monkeypatch.setattr(local_translation, "check_runtime", missing_extra)
    assert ingest() == 0
    warning = capsys.readouterr().err.splitlines()
    assert len(warning) == 1 and "1 utterance" in warning[0] and "uv sync --extra translate" in warning[0]
    with duckdb.connect(str(DB)) as conn:
        assert conn.execute("SELECT text, text_original, language FROM utterances").fetchone() == (SOURCE, SOURCE, "es")
        assert conn.execute("SELECT value FROM store_info WHERE key='translation_failed:team'").fetchone()
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: ENGLISH)
    assert ingest() == 0
    assert not capsys.readouterr().err
    with duckdb.connect(str(DB)) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)
        assert not conn.execute("SELECT value FROM store_info WHERE key='translation_failed:team'").fetchone()


@pytest.mark.parametrize("explicit", [True, False])
def test_download_failure(monkeypatch, capsys, explicit):
    if not explicit:
        Path("mnv.yaml").write_text("{}")

    def unavailable():
        raise OSError("download failed")

    monkeypatch.setattr(local_translation, "load_model", unavailable)
    assert ingest() == 0
    output = capsys.readouterr()
    assert "translations failed: 1" in output.out
    assert not output.err
    with duckdb.connect(str(DB)) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (SOURCE,)
        assert conn.execute("SELECT value FROM store_info WHERE key='translation_failed:team'").fetchone()
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: ENGLISH)
    assert ingest() == 0
    with duckdb.connect(str(DB)) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)


def test_english_only_without_extra(monkeypatch, capsys):
    monkeypatch.setattr(local_translation, "check_runtime", forbidden)
    Path("mnv.yaml").write_text("models: {embed: {type: hash}}")
    meeting(ENGLISH)
    assert ingest() == 0
    assert not capsys.readouterr().err
    assert main(["find", ENGLISH, "--store", "index"]) == 0
    assert ENGLISH in capsys.readouterr().out

def test_default_store_round_trip(monkeypatch, capsys):
    Path("mnv.yaml").write_text("models: {embed: {type: hash}}")
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda _: ENGLISH)
    assert ingest() == 0
    with duckdb.connect(str(DB)) as conn:
        assert conn.execute("SELECT value FROM store_info WHERE key='language.mode'").fetchone() == ("english",)
        assert conn.execute("SELECT text, text_original FROM utterances").fetchone() == (ENGLISH, SOURCE)
    capsys.readouterr()
    assert main(["find", ENGLISH, "--store", "index"]) == 0
    output = capsys.readouterr()
    assert ENGLISH in output.out and SOURCE in output.out


def test_provider_without_extra(monkeypatch, capsys):
    Path("mnv.yaml").write_text(f"models: {{translate: {PROVIDER}}}")
    monkeypatch.setattr(local_translation, "check_runtime", forbidden)
    monkeypatch.setattr(translation, "translate", lambda *_: ENGLISH)
    assert ingest() == 0
    assert not capsys.readouterr().err
    with duckdb.connect(str(DB)) as conn:
        assert conn.execute("SELECT text FROM utterances").fetchone() == (ENGLISH,)
