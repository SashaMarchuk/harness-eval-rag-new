"""Offline tests for `mnv rebuild` (STO-005) and the errors that name it (STO-002)."""

import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
from contextlib import closing
from datetime import date
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
import httpx
import mcp
import numpy as np
import pytest
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from mnv import build, enrich, local_translation, summary_eval, translation
from mnv.api import INDEX_MISMATCH, INDEX_UNAVAILABLE, create_app
from mnv.cli import main
from mnv.config import load_config
from mnv.embeddings import HashEmbedder, Model2VecEmbedder, MultilingualEmbedder
from mnv.enrich_items import Item
from mnv.enrich_store import publish_notes, read_meetings
from mnv.find import open_find_store, store_ref
from mnv.ingest import Transcript, Utterance
from mnv.mcp_server import create_server
from mnv.removal_ids import remember
from mnv.store import StoreMismatch, create_store_schema, insert_meeting

SPANISH = "La próxima reunión será el lunes por la mañana"
ENGLISH = "The next meeting will be on Monday morning"
STORE = Path("index/layers.duckdb")
COLLECTION = Path("index/team/layers.duckdb")


def rows(path=STORE):
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        tables = [name for name, in conn.execute("SHOW TABLES").fetchall()]
        result = {}
        for table in tables:
            cursor = conn.execute(f'SELECT * FROM "{table}"')
            names = [column[0] for column in cursor.description]
            result[table] = sorted((dict(zip(names, row)) for row in cursor.fetchall()), key=repr)
        return result


def info(path=STORE):
    return {row["key"]: row["value"] for row in rows(path)["store_info"]}


def without(table, *columns):
    return sorted(({k: v for k, v in row.items() if k not in columns} for row in table), key=repr)


def kept(tables, *, texts=True):
    """What the plan keeps, written down here again and not taken from the code."""
    english = {row["key"]: row["value"] for row in tables["store_info"]}["language.mode"] == "english"
    result = {
        "meetings": without(tables["meetings"], "segment_ids", "embedding", *([] if texts else ["summary"])),
        "utterances": sorted(
            (
                {name: row[name] for name in ("utterance_id", "meeting_id", "position", "speaker", "start_seconds",
                                              "end_seconds", "source_line")}
                | {"original": row["text_original"] if english else row["text"]}
                for row in tables["utterances"]
            ), key=repr),
        "dates": [row for row in tables["store_info"] if row["key"].startswith("doc_date:")],
        "items": without(tables.get("items", []), "embedding"),
    }
    for name in ("segment_notes", "meeting_notes", "enrichment_state", "active_sources", "removed_meetings"):
        result[name] = tables.get(name)
    return result


def run(*args, status=0):
    assert main([str(arg) for arg in args]) == status, args


def configure(embedder="hash", mode="multilingual", extra=""):
    Path("mnv.yaml").write_text(
        f"language: {{mode: {mode}}}\nmodels: {{embed: {{type: {embedder}}}, translate: {{type: local}}, "
        f"summarize: {{type: command, argv: [unused]}}}}\n{extra}"
    )


def fake_vectors(self, texts):
    """Vectors that share nothing with the hash embedder, so segment boundaries differ."""
    result = np.zeros((len(texts), self.dimension), dtype=np.float32)
    for row, text in zip(result, texts):
        if text.strip():
            row[:] = np.random.default_rng(int(sha256(text.encode()).hexdigest()[:8], 16)).normal(size=self.dimension)
            row /= np.linalg.norm(row)
    return result


@pytest.fixture
def models(monkeypatch, offline_network):
    """Replace the pinned model and the translator. The list holds every translated text."""
    monkeypatch.delenv("MNV_EMBEDDER", raising=False)
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda self, **options: None)
    monkeypatch.setattr(Model2VecEmbedder, "embed", fake_vectors)
    calls = []
    monkeypatch.setattr(local_translation, "check_runtime", lambda: None)
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: calls.append(text) or ENGLISH)
    return calls


@pytest.fixture
def project(tmp_path, monkeypatch, models):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_INDEX_DIR", "index")
    configure()
    Path("notes").mkdir()
    Path("notes/plan.txt").write_text(f"[00:00:05] Ada: {SPANISH}\n[00:01:10] Bob: The budget is approved today\n")
    Path("notes/retro.txt").write_text("Ada: The database ran out of connections\nA line with no speaker label\n")
    return models


SOURCES = """data_dir: .mnv
sources: {north: {type: folder, path: originals/north}, south: {type: folder, path: originals/south}}
collections: {team: {}}
routing: {rules: [{source: north, collection: team}, {source: south, collection: team}]}
"""


def summarize(config, budget, prompt, schema, check):
    if schema == enrich.MEETING_SCHEMA:
        return {"summary": "The team made a plan."}
    first = int(re.search(r"\[(\d+)\]", prompt["content"]).group(1))
    return {"title": f"Part from {first}", "summary": "The team talked.", "items": [
        {"type": "decision", "first_utterance": first, "last_utterance": first, "text": f"Choose option {first}"}
    ]}


@pytest.fixture
def enriched(project, monkeypatch):
    """Two sources in one collection: notes, items, a duplicate, translations and a removal record."""
    monkeypatch.setattr(enrich, "_summarize", summarize)
    configure(mode="english", extra=SOURCES)
    for source in ("north", "south"):
        Path("originals", source).mkdir(parents=True)
    topics = Path(__file__).parent / "fixtures/topics.txt"
    Path("originals/north/2026-11-03-topics.txt").write_bytes(topics.read_bytes())
    Path("originals/north/plan.txt").write_text(f"Ada: {SPANISH}\nBob: ok\nBob: The budget is approved today\n")
    Path("originals/south/copy.txt").write_text(f"Ada: {SPANISH}\nBob: ok\nBob: The budget is approved today\n")
    Path("originals/south/gone.txt").write_text("Ada: This meeting goes away\n")
    for command in (["sync"], ["build"], ["enrich"], ["remove", "gone", "--yes"]):
        run(*command)
    tables = rows(COLLECTION)
    assert len(tables["segment_notes"]) > 2 and tables["items"] and tables["removed_meetings"]
    assert [row["duplicate_of"] for row in tables["meetings"]].count(None) == 2
    shutil.rmtree("originals")
    return project


def test_new_embedder(enriched, capsys):
    """STO-005 A new embedder."""
    before = rows(COLLECTION)
    enriched.clear()
    configure("model2vec", "english", SOURCES)
    capsys.readouterr()
    run("rebuild", "--collection", "team")
    output = capsys.readouterr()
    assert output.out.splitlines()[-1] == "saved: index/team/layers.duckdb"
    after = rows(COLLECTION)
    assert kept(after) == kept(before)
    assert enriched == []
    assert info(COLLECTION)["embedder"] == Model2VecEmbedder.name
    texts = ("utterance_id", "text", "text_original", "language")
    assert [[row[name] for name in texts] for row in after["utterances"]] == [
        [row[name] for name in texts] for row in before["utterances"]]
    assert after["windows"][0]["embedding"] != before["windows"][0]["embedding"]
    # The generated titles stay in the headers of the same windows.
    assert without(after["windows"], "embedding") == without(before["windows"], "embedding")
    run("find", "budget")
    assert "copy#w0001" in capsys.readouterr().out


def test_same_settings_give_the_same_store(enriched):
    """A rebuild with unchanged settings is the store that build and enrich wrote."""
    before = rows(COLLECTION)
    run("rebuild", "--store", "index/team")
    assert rows(COLLECTION) == before


def test_another_mode(project, capsys):
    """STO-005 Another language mode."""
    run("ingest", "notes")
    before = rows()
    shutil.rmtree("notes")
    configure(mode="english")
    capsys.readouterr()
    run("rebuild")
    assert "translations failed: 0, unsupported: 0, too short: 0" in capsys.readouterr().out
    assert info()["language.mode"] == "english"
    spanish = next(row for row in rows()["utterances"] if row["language"] == "es")
    assert (spanish["text_original"], spanish["text"]) == (SPANISH, ENGLISH)
    assert project == [SPANISH]
    run("show", "plan")
    assert f"1 00:00:05 Ada: {SPANISH}\n  {ENGLISH}\n" in capsys.readouterr().out
    configure()
    run("rebuild")
    assert rows() == before
    # The cache of the store still has the translation.
    configure(mode="english")
    run("rebuild")
    assert project == [SPANISH]


def test_mode_keeps_notes(enriched):
    before = rows(COLLECTION)
    configure(extra=SOURCES)
    run("rebuild", "--collection", "team")
    after = rows(COLLECTION)
    assert kept(after, texts=False) == kept(before, texts=False)
    segments = {row["segment_id"] for row in after["segments"]}
    assert {row["segment_id"] for row in after["segment_notes"]} <= segments
    summary = next(row["summary"] for row in after["meetings"] if row["meeting_id"] == "plan")
    assert SPANISH in summary and ENGLISH not in summary


class Interrupted(BaseException):
    pass


class Connection:
    """Count the statements of the staged store and stop at one of them."""

    def __init__(self, conn, stop):
        self.conn, self.stop, self.count = conn, stop, 0

    def __getattr__(self, name):
        return getattr(self.conn, name)

    def _step(self, name, *args):
        if self.count == self.stop:
            raise Interrupted
        self.count += 1
        return getattr(self.conn, name)(*args)

    def execute(self, *args):
        return self._step("execute", *args)

    def executemany(self, *args):
        return self._step("executemany", *args)

    def commit(self):
        return self._step("commit")


def test_interrupted_at_each_write(project, monkeypatch, capsys):
    """STO-005 Interrupted rebuild: the old store stays in place whatever the last write was."""
    monkeypatch.setattr(enrich, "_summarize", summarize)
    configure(extra="collections: {team: {}}\n")
    run("ingest", "notes", "--store", "index/team")
    run("enrich")
    before, content = COLLECTION.read_bytes(), rows(COLLECTION)
    capsys.readouterr()
    run("find", "budget", "--store", "index/team")
    answer = capsys.readouterr().out
    configure("model2vec", "english", "collections: {team: {}}\n")
    connect = duckdb.connect
    staged = []

    def staged_connection(stop):
        def wrapped(path, *args, **options):
            conn = connect(path, *args, **options)
            if not str(path).endswith(".tmp"):
                return conn
            staged.append(Connection(conn, stop))
            return staged[-1]
        return wrapped

    replace = os.replace

    def interrupted_swap(source, target):
        if str(target).endswith("layers.duckdb"):
            raise Interrupted
        replace(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(build.duckdb, "connect", staged_connection(None))
        patch.setattr(build.os, "replace", interrupted_swap)
        with pytest.raises(Interrupted):
            main(["rebuild", "--collection", "team"])
    total = staged[-1].count
    assert total > 40 and COLLECTION.read_bytes() == before
    for stop in range(total):
        with monkeypatch.context() as patch:
            patch.setattr(build.duckdb, "connect", staged_connection(stop))
            with pytest.raises(Interrupted):
                main(["rebuild", "--collection", "team"])
        assert COLLECTION.read_bytes() == before, stop
    configure(extra="collections: {team: {}}\n")
    capsys.readouterr()
    run("find", "budget", "--store", "index/team")
    assert capsys.readouterr().out == answer
    configure("model2vec", "english", "collections: {team: {}}\n")
    run("rebuild", "--collection", "team")
    assert kept(rows(COLLECTION), texts=False) == kept(content, texts=False)
    assert sorted(path.name for path in COLLECTION.parent.iterdir()) == ["layers.duckdb"]


def test_killed_rebuild(project, capsys):
    """A process that dies before the swap leaves the old store, and the next run clears its files."""
    run("ingest", "notes")
    before = STORE.read_bytes()
    script = (
        "import os, sys\nfrom mnv.cli import main\nreal = os.replace\n"
        "os.replace = lambda source, target: os._exit(9) if str(target).endswith('layers.duckdb') "
        "else real(source, target)\nmain(sys.argv[1:])\n"
    )
    result = subprocess.run([sys.executable, "-c", script, "rebuild"], check=False, capture_output=True, timeout=60)
    assert result.returncode == 9, result
    assert STORE.read_bytes() == before and len(list(STORE.parent.iterdir())) > 1
    run("find", "budget")
    assert "plan" in capsys.readouterr().out
    run("rebuild")
    assert list(STORE.parent.iterdir()) == [STORE]


WORDS = ("budget", "database", "release", "garden", "pricing", "customer", "outage", "hiring")
LINES = st.one_of(
    st.lists(st.sampled_from(WORDS), min_size=1, max_size=12).map(" ".join),
    st.sampled_from([SPANISH, "ok", "sí", " ".join(WORDS * 30)]),
)
TURNS = st.lists(st.tuples(st.sampled_from([None, "Ada", "Bob"]), LINES), min_size=1, max_size=24)
MEETINGS = st.lists(st.tuples(TURNS, st.booleans(), st.booleans()), min_size=1, max_size=3)
SETTINGS = st.tuples(st.sampled_from(["hash", "model2vec"]), st.sampled_from(["english", "multilingual"]))


def generate(meetings, mode):
    """Write a store as ingest, enrich and remove do, with any mix of their rows."""
    config = load_config()
    embedder = HashEmbedder() if config.models["embed"].provider == "hash" else Model2VecEmbedder()
    transcripts = {}
    for number, (turns, timed, _) in enumerate(meetings):
        transcripts[f"m{number}"] = Transcript(
            f"Meeting {number}",
            [Utterance(speaker, (index * 7) % 50 if timed else None, text, source_line=index + 1,
                       end_seconds=index + 0.5 if timed else None)
             for index, (speaker, text) in enumerate(turns)],
            header=("Language: mixed",), date=date(2026, 11, number + 1),
        )
    STORE.parent.mkdir(exist_ok=True)
    prepared = translation.Translations(config, Path("index/.translations")).prepare(transcripts)
    with closing(duckdb.connect(str(STORE))) as conn:
        create_store_schema(conn, embedder, None, mode)
        for number, (name, transcript) in enumerate(prepared.items()):
            insert_meeting(
                conn, name, transcript, source_file=f"{name}.txt", digest=f"{number}" * 64, embedder=embedder,
                settings=config.layers, duplicate_of="m0" if number == 2 else None,
            )
            remember(conn, name, sha256(f"source {number % 2} {name}".encode()).digest())
        conn.execute("CREATE TABLE removed_meetings (source_digest BLOB NOT NULL, id_digest BLOB NOT NULL)")
        conn.execute("INSERT INTO removed_meetings VALUES ('a', 'b')")
        conn.execute("INSERT INTO store_info VALUES ('doc_date:m0', '')")
    for meeting, (_, _, notes) in zip(read_meetings(STORE, include_duplicates=True), meetings):
        if notes:
            publish_notes(
                STORE, meeting,
                [{"title": f"Title {s.segment_id}", "summary": f"Summary {s.segment_id}"} for s in meeting.segments],
                f"Summary of {meeting.meeting_id}", embedder,
                [Item(f"{s.segment_id}-item", s.segment_id, "decision", 1, 1, None, {"text": "Agreed"}, "Agreed")
                 for s in meeting.segments], "digest",
            )


@settings(derandomize=True, database=None, max_examples=40, deadline=None,
          suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(meetings=MEETINGS, old=SETTINGS, new=SETTINGS, windows=st.tuples(*[st.sampled_from([50, 60, 80])] * 2))
def test_generated_stores(models, tmp_path_factory, meetings, old, new, windows):
    """A rebuild keeps the table of the plan, and a second one changes nothing."""
    first, second = (f"layers: {{window_max_tokens: {size}, overlap_max_tokens: 10}}\n" for size in windows)
    with TemporaryDirectory(dir=tmp_path_factory.getbasetemp()) as folder, pytest.MonkeyPatch.context() as patch:
        patch.chdir(folder)
        configure(*old, first)
        generate(meetings, old[1])
        before = rows()
        run("rebuild")
        assert rows() == before
        configure(*new, second)
        run("rebuild")
        after = rows()
        same_mode = old[1] == new[1]
        assert kept(after, texts=same_mode) == kept(before, texts=same_mode)
        run("rebuild")
        assert rows() == after
        # Every link points at a row, also for the segments that notes hold in place.
        segments = {row["segment_id"] for row in after["segments"]}
        for table in ("utterances", "windows", "segment_notes", "items"):
            assert {row["segment_id"] for row in after.get(table, [])} <= segments
        titles = {row["segment_id"]: row["title"] for row in after.get("segment_notes", [])}
        for row in after["windows"]:
            assert row["segment_id"] not in titles or f" | {titles[row['segment_id']]} | " in row["header"]


def test_failed_translation_is_tried_again(project, monkeypatch):
    """A rebuild of an English store asks only for the translations that failed."""
    other = "El equipo aprobó el presupuesto de este año"
    Path("notes/plan.txt").write_text(f"Ada: {SPANISH}\nBob: {other}\n")
    configure(mode="english")
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: ENGLISH if text == SPANISH else "")
    run("ingest", "notes")
    assert info()["translation_failed:plan"] == "1"
    shutil.rmtree("index/.translations")
    run("rebuild")
    assert info()["translation_failed:plan"] == "1"
    calls = []
    monkeypatch.setattr(local_translation, "load_model", lambda: lambda text: calls.append(text) or "Approved")
    run("rebuild")
    assert calls == [other]
    assert "translation_failed:plan" not in info()
    assert {row["text"] for row in rows()["utterances"] if row["meeting_id"] == "plan"} == {ENGLISH, "Approved"}


def test_translator_error_leaves_the_store(project, monkeypatch, capsys):
    run("ingest", "notes")
    before = STORE.read_bytes()
    configure(mode="english")

    def missing():
        raise local_translation.MissingExtra("translation needs the translate extra")

    monkeypatch.setattr(local_translation, "check_runtime", missing)
    run("rebuild", status=1)
    assert "translate extra" in capsys.readouterr().err
    assert STORE.read_bytes() == before
    Path("mnv.yaml").write_text("language: {mode: multilingual}\nmodels: {embed: {type: off}}\n")
    run("rebuild", status=1)
    assert "rebuild requires the embed role, which is off" in capsys.readouterr().err


def test_missing_extra_says_to_rebuild_again(project, monkeypatch, capsys):
    """An English store without an explicit mode keeps the original text and warns."""
    def missing():
        raise local_translation.MissingExtra("translation needs the translate extra")

    monkeypatch.setattr(local_translation, "check_runtime", missing)
    Path("mnv.yaml").write_text("models: {embed: {type: hash}}\n")
    run("ingest", "notes")
    assert "and repeat the import." in capsys.readouterr().err
    run("rebuild")
    assert "Run uv sync --extra translate and run mnv rebuild again." in capsys.readouterr().err


def test_old_language_rule_marker_stays(project):
    """The next ingest still applies the current language rule to a meeting of an older release."""
    configure(mode="english")
    run("ingest", "notes")
    with closing(duckdb.connect(str(STORE))) as conn:
        conn.execute("DELETE FROM store_info WHERE key = 'translation_policy:plan'")
    run("rebuild")
    assert "translation_policy:plan" not in info() and "translation_policy:retro" in info()


def test_nothing_configured_keeps_embedder_and_mode(project):
    """RNK-003 and TRN-005: a command without settings follows the store."""
    run("ingest", "notes")
    before = rows()
    Path("mnv.yaml").unlink()
    run("rebuild")
    assert rows() == before


def test_openai_store_needs_its_role(project, capsys):
    run("ingest", "notes")
    with closing(duckdb.connect(str(STORE))) as conn:
        conn.execute("UPDATE store_info SET value = 'openai:m1:256' WHERE key = 'embedder'")
    Path("mnv.yaml").unlink()
    run("rebuild", status=1)
    assert "store uses openai:m1:256. Set models.embed to rebuild it" in capsys.readouterr().err


def test_provider_embedder(project, monkeypatch, openai_transport):
    """Another width and the document prefix come from the provider configuration."""
    run("ingest", "notes")
    before = rows()

    def reply(request):
        texts = json.loads(request.content)["input"]
        return httpx.Response(200, json={"data": [
            {"index": index, "embedding": [1.0, 0.0, 0.0]} for index in range(len(texts))
        ]})

    fake = openai_transport(*[reply] * 20)
    client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **options: client(**{**options, "transport": fake.transport}))
    Path("mnv.yaml").write_text(
        "language: {mode: multilingual}\nmodels: {embed: {type: openai, model: m1, "
        "base_url: https://embed.example.test/v1, document_prefix: 'passage: '}}\n"
    )
    run("rebuild")
    after = rows()
    assert kept(after) == kept(before)
    assert info()["embedder"] == "openai:m1:3" and info()["document_prefix"] == "passage: "
    assert all(len(row["embedding"]) == 3 for row in after["windows"])
    sent = [text for request in fake.requests[1:] for text in request["body"]["input"]]
    assert sent and all(text.startswith("passage: ") for text in sent)


@pytest.mark.parametrize(("sql", "message"), [
    ("", "Lower layers.window_max_tokens"),
    ("UPDATE meetings SET date = 'soon'", "invalid date"),
    ("UPDATE meetings SET participants = ['Eve']", "meetings would change"),
    ("UPDATE utterances SET utterance_id = 'other' WHERE utterance_id = 'plan#u0001'", "utterances would change"),
    # A row without a meeting, while every meeting is complete.
    (("INSERT INTO utterances BY NAME (SELECT * REPLACE ('lost' AS meeting_id, 'lost#u0001' AS utterance_id) "
      "FROM utterances LIMIT 1)"), "utterances would change"),
    ("UPDATE items SET meeting_id = 'lost'", "items would change"),
])
def test_refused_store_sends_no_request(enriched, monkeypatch, openai_transport, capsys, sql, message):
    """Every check comes before the first embedding, the probe of the provider included."""
    fake = openai_transport()
    client = httpx.Client
    monkeypatch.setattr(httpx, "Client", lambda **options: client(**{**options, "transport": fake.transport}))
    if sql:
        with closing(duckdb.connect(str(COLLECTION))) as conn:
            conn.execute(sql)
    before = COLLECTION.read_bytes()
    Path("mnv.yaml").write_text(
        "language: {mode: english}\nmodels: {embed: {type: openai, model: m1, "
        "base_url: https://embed.example.test/v1}}\n" + SOURCES
        + ("" if sql else "layers: {window_max_tokens: 100000}\n")
    )
    run("rebuild", "--collection", "team", status=1)
    assert message in capsys.readouterr().err
    assert fake.requests == []
    assert COLLECTION.read_bytes() == before
    assert [path.name for path in COLLECTION.parent.iterdir()] == ["layers.duckdb"]


def test_too_few_windows_for_notes(enriched, capsys):
    before = COLLECTION.read_bytes()
    configure(mode="english", extra=SOURCES + "layers: {window_max_tokens: 100000}\n")
    run("rebuild", "--collection", "team", status=1)
    assert "segments with notes do not fit 1 windows. Lower layers.window_max_tokens" in capsys.readouterr().err
    assert COLLECTION.read_bytes() == before


@pytest.mark.parametrize(("change", "message"), [
    ("CREATE TABLE extra (x INTEGER)", "unknown table extra"),
    ("CREATE VIEW extra AS SELECT 1 AS x", "unknown table extra"),
    ("CREATE SCHEMA s; CREATE TABLE s.meetings (x INTEGER)", "unknown table s.meetings"),
    ("ALTER TABLE meetings ADD COLUMN extra VARCHAR", "unknown column meetings.extra"),
    ("ALTER TABLE utterances DROP COLUMN source_line", "missing column utterances.source_line"),
    ("DROP TABLE terms", "missing table terms"),
    ("INSERT INTO store_info VALUES ('extra', '1')", "unknown setting extra"),
    ("UPDATE meetings SET date = 'soon'", "has an invalid date"),
    ("UPDATE meetings SET participants = ['Eve']", "meetings would change"),
    ("UPDATE store_info SET value = '1' WHERE key = 'format_version'", "and rebuild it with mnv ingest"),
])
def test_store_that_cannot_be_kept(project, capsys, change, message):
    run("ingest", "notes")
    with closing(duckdb.connect(str(STORE))) as conn:
        conn.execute(change)
    before = STORE.read_bytes()
    capsys.readouterr()
    run("rebuild", status=1)
    line, = capsys.readouterr().err.splitlines()
    assert message in line
    assert STORE.read_bytes() == before


def test_store_with_unsaved_changes(project, capsys):
    """The advice works: an import saves the change that a stopped writer left in the log."""
    run("ingest", "notes")
    with closing(duckdb.connect(str(STORE))) as conn:
        conn.execute("PRAGMA disable_checkpoint_on_shutdown")
        conn.execute("UPDATE meetings SET title = 'Budget plan' WHERE meeting_id = 'plan'")
    log = Path("index/layers.duckdb.wal")
    assert log.exists()
    before = STORE.read_bytes(), log.read_bytes()
    run("rebuild", status=1)
    line = capsys.readouterr().err
    assert "store index/layers.duckdb has unsaved changes. Run mnv ingest" in line
    assert "the previous settings and --store index, then repeat the rebuild." in line
    assert (STORE.read_bytes(), log.read_bytes()) == before
    Path("other.txt").write_text("Ada: The launch is on Friday.\n")
    run("ingest", "other.txt", "--store", "index")
    run("rebuild")
    with closing(duckdb.connect(str(STORE), read_only=True)) as conn:
        assert conn.execute("SELECT title FROM meetings WHERE meeting_id = 'plan'").fetchone() == ("Budget plan",)
    assert not log.exists()


def test_store_with_an_incomplete_log(project, capsys):
    """An import cannot save a log that ends inside its first record. The second advice works."""
    run("ingest", "notes")
    before = STORE.read_bytes()
    log = Path("index/layers.duckdb.wal")
    log.write_bytes(b"\x00")
    run("rebuild", status=1)
    assert "If they stay, the last change was not written completely. Move index/layers.duckdb.wal away" in (
        capsys.readouterr().err)
    run("ingest", "notes", "--store", "index", status=1)
    assert "Move index/layers.duckdb.wal away" in capsys.readouterr().err
    assert STORE.read_bytes() == before
    log.rename("moved.wal")
    run("rebuild")


def test_linked_database_file(project, capsys):
    run("ingest", "notes")
    STORE.rename("index/real.duckdb")
    STORE.symlink_to("real.duckdb")
    run("rebuild", status=1)
    assert "store index/layers.duckdb is a link" in capsys.readouterr().err


def test_selection(project, capsys):
    for folder in ("index", "index/first", "index/second", "other"):
        run("ingest", "notes", "--store", folder)
    stores = {name: Path(name, "layers.duckdb") for name in ("index", "index/first", "index/second", "other")}
    extra = "collections: {first: {}, second: {}}\n"
    configure("model2vec", extra=extra)
    for args, changed in (([], "index"), (["--collection", "first"], "index/first"), (["--store", "other"], "other")):
        before = {name: path.read_bytes() for name, path in stores.items()}
        run("rebuild", *args)
        assert {name for name, path in stores.items() if path.read_bytes() != before[name]} == {changed}
    stores["index"].unlink()
    capsys.readouterr()
    for args, message in (
        ([], "choose one store with --collection NAME or --store DIR"),
        (["--collection", "third"], "unknown collection third"),
        (["--store", "absent"], "layer store missing at absent/layers.duckdb"),
    ):
        run("rebuild", *args, status=1)
        assert message in capsys.readouterr().err
    assert not Path("absent").exists()
    with pytest.raises(SystemExit):
        main(["rebuild", "--store", "other", "--collection", "first"])


def test_linked_store_folder(project):
    run("ingest", "notes", "--store", "real")
    Path("linked").symlink_to("real")
    configure("model2vec")
    run("rebuild", "--store", "linked")
    assert Path("linked").is_symlink()
    assert info(Path("real/layers.duckdb"))["embedder"] == Model2VecEmbedder.name


@pytest.mark.parametrize("locked", ["index", "index/team"])
def test_writers_exclude_each_other(enriched, capsys, locked):
    before = COLLECTION.read_bytes()
    with build.build_lock(Path(locked), standalone=True):
        run("rebuild", "--collection", "team", status=1)
        assert "a build is running. Wait for it to finish and retry." in capsys.readouterr().err
    assert COLLECTION.read_bytes() == before


def test_build_waits_for_a_rebuild(enriched, monkeypatch, capsys):
    real = os.replace
    seen = []

    def replace(source, target):
        if str(target).endswith("layers.duckdb"):
            seen.append(main(["build"]))
        return real(source, target)

    monkeypatch.setattr(build.os, "replace", replace)
    run("rebuild", "--collection", "team")
    assert seen == [1] and "a build is running" in capsys.readouterr().err


def test_empty_store_loads_no_model(project, monkeypatch):
    configure(extra="data_dir: .mnv\nsources: {}\ncollections: {team: {}}\n")
    run("build")
    configure("model2vec", extra="collections: {team: {}}\n")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda *args, **options: pytest.fail("model loaded"))
    run("rebuild", "--collection", "team")
    assert info(COLLECTION)["embedder"] == Model2VecEmbedder.name


@pytest.mark.parametrize(("selector", "option"), [
    (["--store", "index/team"], "--store index/team"), (["--collection", "team"], "--collection team"),
])
@pytest.mark.parametrize("command", ["find", "show", "ask"])
def test_mode_errors_name_rebuild(enriched, capsys, command, selector, option):
    configure(extra=SOURCES)
    run(command, "plan", *selector, status=1)
    line, = capsys.readouterr().err.splitlines()
    assert "english" in line and "multilingual" in line
    assert line.endswith(f"run mnv rebuild {option}")


@pytest.mark.parametrize("command", ["build", "enrich"])
@pytest.mark.parametrize("settings", [("model2vec", "english"), ("hash", "multilingual")], ids=["embedder", "mode"])
def test_writer_errors_name_rebuild(enriched, capsys, command, settings):
    before = COLLECTION.read_bytes()
    configure(*settings, SOURCES)
    run(command, status=1)
    line, = capsys.readouterr().err.splitlines()
    assert line.endswith("run mnv rebuild --collection team")
    assert COLLECTION.read_bytes() == before
    run("rebuild", "--collection", "team")
    run("find", "budget")


def test_error_quotes_the_folder(project, capsys):
    run("ingest", "notes", "--store", "my store")
    configure("model2vec")
    run("ingest", "notes", "--store", "my store", status=1)
    assert capsys.readouterr().err.endswith("run mnv rebuild --store 'my store'\n")


def test_multilingual_model_of_the_store_stays(project, monkeypatch):
    """The internal name of the multilingual default is not an option, but a store can record it."""
    monkeypatch.setattr(MultilingualEmbedder, "__init__", lambda self, **options: None)
    Path("mnv.yaml").write_text("language: {mode: multilingual}\n")
    run("ingest", "notes")
    assert info()["embedder"] == MultilingualEmbedder.name
    before = rows()
    run("rebuild")
    assert rows() == before


def tool_error(server, name, arguments):
    async def call():
        async with mcp.Client(server) as client:
            return await client.call_tool(name, arguments)

    result = asyncio.run(call())
    assert result.is_error
    return result.content[0].text


TOOLS = (("get", {"id": "plan"}), ("search", {"query": "plan"}), ("run_query", {"sql": "SELECT 1"}))


@pytest.mark.parametrize("folder", ["it's here", "mnv", "-dash", "store"])
def test_tool_errors_hide_the_folder(project, tmp_path, folder):
    """The folder never shows, also when the shell quotes it or it is a word of the message."""
    path = tmp_path / folder
    run("ingest", "notes", "--store", path)
    server = create_server(path, config=load_config())
    # The server is running when another command changes the mode of the store.
    configure(mode="english")
    run("rebuild", "--store", path)
    for name, arguments in TOOLS:
        message = tool_error(server, name, arguments)
        assert message.endswith("run mnv rebuild --store <store>"), message
        assert str(tmp_path) not in message and "here" not in message
    (path / "layers.duckdb").write_bytes(b"not a database" * 1000)
    for name, arguments in TOOLS:
        message = tool_error(server, name, arguments)
        assert str(tmp_path) not in message and "here" not in message


def test_tool_errors_of_another_index_folder(enriched, tmp_path):
    configure(extra=SOURCES)
    Path("other").mkdir()
    server = create_server(config=load_config(), index_dir=tmp_path / "other" / ".." / "index")
    for name, arguments in TOOLS[:2]:
        message = tool_error(server, name, arguments)
        assert message.endswith("run mnv rebuild --store <store>") and str(tmp_path) not in message


@pytest.mark.parametrize(("extra", "command"), [
    ("", "mnv rebuild"), ("collections: {team: {}}\n", "mnv rebuild --collection team"),
])
@pytest.mark.parametrize("change", ["mode", "embedder"])
def test_page_names_the_command(project, tmp_path, extra, command, change):
    folder = "index/team" if extra else "index"
    run("ingest", "notes", "--store", folder)
    configure(mode="english", extra=extra) if change == "mode" else configure(extra=extra)
    if change == "embedder":
        with closing(duckdb.connect(str(Path(folder, "layers.duckdb")))) as conn:
            conn.execute("UPDATE store_info SET value = 'openai:m1:256' WHERE key = 'embedder'")
    client = TestClient(create_app(config=load_config()))
    text = INDEX_MISMATCH.format(command)
    responses = [client.get("/api/search", params={"q": "budget"}), client.get("/", params={"q": "budget"})]
    if change == "mode":
        responses += [client.get("/api/meetings/plan"), client.get("/meetings/plan")]
    for response in responses:
        assert response.status_code == 503
        assert text in response.text
        assert str(tmp_path) not in response.text and "--store" not in response.text
    Path(folder, "layers.duckdb").unlink()
    assert client.get("/api/search", params={"q": "budget"}).json() == {"detail": INDEX_UNAVAILABLE}


def remote_store(folder):
    """Ingest with hash and record an openai embedder, so a hash configuration does not match."""
    run("ingest", "notes", f"--store={folder}")
    with closing(duckdb.connect(str(Path(folder, "layers.duckdb")))) as conn:
        conn.execute("UPDATE store_info SET value = 'openai:m1:256' WHERE key = 'embedder'")


@pytest.mark.parametrize(("folder", "option"), [("other", "--store other"), ("-dash", "--store=-dash")])
def test_every_command_names_its_store(project, capsys, folder, option):
    remote_store(folder)
    Path("q.json").write_text(json.dumps([{"question": "budget", "meeting_id": "plan", "utterance_id": "plan#u0002"}]))
    Path("gold.jsonl").write_text(json.dumps(
        {"qid": "1", "query": "budget", "relevant": [{"meeting_id": "plan", "first": 1, "last": 2}]}) + "\n")
    store = f"--store={folder}"
    for args in (
        ["eval", "--file", "q.json", store], ["eval", "retrieval", "--gold", "gold.jsonl", store],
        ["find", "budget", store], ["semantic", "budget", store], ["ask", "budget", store],
        ["ingest", "notes", store],
    ):
        capsys.readouterr()
        run(*args, status=1)
        line, = capsys.readouterr().err.splitlines()
        assert line.endswith(f"run mnv rebuild {option}"), args


def test_summary_evaluation_names_its_store(project):
    remote_store("other")
    config = load_config()
    with (
        closing(open_find_store(store_ref(Path("other")))) as conn,
        pytest.raises(StoreMismatch, match="run mnv rebuild --store other$"),
    ):
        summary_eval._faithfulness(conn, config, "plan", ["The budget is approved."])


def test_folder_ingest_after_a_rebuild(project, capsys):
    """The stored source paths stay, so the same files keep their meetings."""
    for folder, text in (("a", "The first team"), ("b", "The second team")):
        Path("notes", folder).mkdir()
        Path("notes", folder, "standup.txt").write_text(f"Ada: {text} ships today\n")
    run("ingest", "notes")
    before = rows()
    paths = {key: value for key, value in info().items() if key.startswith("ingest_source:")}
    assert len(paths) == 4
    configure("model2vec", "english")
    run("rebuild")
    assert kept(rows(), texts=False) == kept(before, texts=False)
    assert paths.items() <= info().items()
    capsys.readouterr()
    run("ingest", "notes")
    lines = capsys.readouterr().out.splitlines()
    assert sum(line.endswith(": unchanged") for line in lines) == 4


def test_default_store(project, monkeypatch, tmp_path, capsys):
    """STO-003: option, project store, then the data folder of the user."""
    home = tmp_path / "home"
    monkeypatch.delenv("MNV_INDEX_DIR")
    monkeypatch.setenv("MNV_HOME", str(home))
    run("ingest", "notes")
    store = home / "layers.duckdb"
    Path("elsewhere").mkdir()
    monkeypatch.chdir("elsewhere")
    configure("model2vec", "english")
    run("find", "budget", status=1)
    assert capsys.readouterr().err.endswith(f"run mnv rebuild --store {home}\n")
    run("rebuild")
    assert info(store)["embedder"] == Model2VecEmbedder.name
    assert not Path("index").exists()
    assert project == [SPANISH]
    shutil.copytree(home, "index")
    before = store.read_bytes()
    configure()
    run("rebuild")
    assert info()["embedder"] == HashEmbedder.name and store.read_bytes() == before


@pytest.mark.skipif(os.name == "nt", reason="reads the descriptors of a Unix process")
def test_swap_without_open_files(project, monkeypatch):
    """Windows cannot replace an open file, so neither store is open at the swap."""
    run("ingest", "notes")
    real = os.replace
    swaps = []

    def replace(source, target):
        if str(target).endswith("layers.duckdb"):
            files = {os.stat(path).st_ino for path in (source, target)}
            for number in range(256):
                try:
                    assert os.fstat(number).st_ino not in files
                except OSError:
                    continue
            swaps.append(target)
        real(source, target)

    monkeypatch.setattr(build.os, "replace", replace)
    run("rebuild")
    assert len(swaps) == 1


@pytest.fixture
def notices(monkeypatch):
    """Load the multilingual default without weights. The list holds each request for a new store."""
    calls = []
    monkeypatch.setattr(MultilingualEmbedder, "__init__", lambda self, **options: None)
    monkeypatch.setattr(MultilingualEmbedder, "for_new_store", classmethod(lambda cls: calls.append(cls) or cls()))
    return calls


def test_default_embedder_follows_the_mode(project, notices):
    """STO-005 No embedder configured."""
    Path("mnv.yaml").write_text("language: {mode: english}\n")
    run("ingest", "notes")
    assert info()["embedder"] == Model2VecEmbedder.name
    Path("mnv.yaml").write_text("language: {mode: multilingual}\n")
    run("rebuild")
    assert (info()["embedder"], info()["language.mode"]) == (MultilingualEmbedder.name, "multilingual")
    # `for_new_store` prints the size before a large download.
    assert len(notices) == 1
    Path("mnv.yaml").write_text("language: {mode: english}\n")
    run("rebuild")
    assert (info()["embedder"], info()["language.mode"]) == (Model2VecEmbedder.name, "english")


@pytest.mark.parametrize(("first", "second"), [("english", "multilingual"), ("multilingual", "english")])
def test_other_embedder_stays_when_the_mode_changes(project, notices, first, second):
    """Only the default of the old mode is replaced: `hash` and the English default in multilingual stay."""
    for embedder in ("hash", *(["model2vec"] if first == "multilingual" else [])):
        configure(embedder, first)
        run("ingest", "notes", "--store", embedder)
        Path("mnv.yaml").write_text(f"language: {{mode: {second}}}\n")
        before = info(Path(embedder, "layers.duckdb"))["embedder"]
        run("rebuild", "--store", embedder)
        assert info(Path(embedder, "layers.duckdb"))["embedder"] == before
    assert notices == []


@pytest.mark.parametrize("embedder", ["hash", "model2vec"])
def test_configured_embedder_wins_when_the_mode_changes(project, notices, embedder):
    Path("mnv.yaml").write_text("language: {mode: english}\n")
    run("ingest", "notes")
    configure(embedder, "multilingual")
    run("rebuild")
    expected = HashEmbedder if embedder == "hash" else Model2VecEmbedder
    assert info()["embedder"] == expected.name
    assert notices == []
