"""`mnv find` filters, options and result lines (SEM-004).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

Stores are read only inside `closing(...)` and closed before each `main` call: DuckDB refuses a
second connection to the same file with a different configuration (40-RESEARCH Pitfall 1).

Filter tests assert on every printed line, not only the first: with the hash embedder the vector
list ranks every candidate, so "the expected item is first" proves nothing about exclusion
(40-RESEARCH Pitfall 3).
"""

import json
import re
import shutil
from contextlib import closing, contextmanager
from pathlib import Path

import duckdb
import httpx
import pytest

from mnv import store
from mnv.cli import main
from mnv.config import load_config
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.enrich_items import Item
from mnv.enrich_store import publish_items
from mnv.find import (
    DEFAULT_FIND_LIMIT,
    Filters,
    find,
    resolve_stores,
    search_configured,
    store_ref,
)
from mnv.semantic import open_store_embedder
from mnv.store import STORE_FILE, StoreError

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
UKRAINIAN_MEETING = ROOT / "tests" / "fixtures" / "ukrainian-meeting.txt"

# Result line fields: collection, type, id, score, title, date, time, speakers, text.
COLLECTION, TYPE, ID, SCORE, TITLE, DATE, TIME, SPEAKERS, TEXT = range(9)


@pytest.fixture(scope="module")
def dated_store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Meetings on 2026-11-03, 2026-11-10 and 2026-11-17, and one without a date."""
    root = tmp_path_factory.mktemp("dated")
    folder = root / "meetings"
    folder.mkdir()
    for path in [*sorted(DATA.iterdir()), UKRAINIAN_MEETING]:
        shutil.copy(path, folder / path.name)
    store_dir = root / "dated"
    store.ingest(folder, store_dir, "hash")
    return store_dir


@pytest.fixture(scope="module")
def ukrainian_store(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A hash store of the synthetic Ukrainian meeting; tests open their own connections."""
    store_dir = tmp_path_factory.mktemp("ukrainian-store")
    store.ingest(UKRAINIAN_MEETING, store_dir, "hash")
    return store_dir


@pytest.fixture
def data_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Path:
    """`mnv ingest data --embedder hash --store index` run in a fresh working folder; returns `index`."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    assert main(["ingest", str(DATA), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()
    return tmp_path / "index"


def run_find(
    capsys: pytest.CaptureFixture[str], *args: str
) -> tuple[int, list[list[str]], list[str]]:
    """Run `mnv find ARGS`; return the exit code, stdout lines split on tabs, stderr lines."""
    code = main(["find", *args])
    out, err = capsys.readouterr()
    return code, [line.split("\t") for line in out.splitlines()], err.splitlines()


def test_date_filter_from(dated_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_find(capsys, "status", "--store", str(dated_store))
    assert (code, err) == (0, [])
    dates = {fields[DATE] for fields in lines}
    assert "2026-11-03" in dates and "no date" in dates

    args = ("status", "--from", "2026-11-10", "--store", str(dated_store))
    code, lines, err = run_find(capsys, *args)
    assert (code, err) == (0, [])
    assert lines
    assert all(fields[DATE] != "no date" for fields in lines)
    assert all(fields[DATE] >= "2026-11-10" for fields in lines)

    assert main(["find", *args]) == 0
    first = capsys.readouterr().out
    assert main(["find", *args]) == 0
    assert capsys.readouterr().out == first


def test_date_filter_to_includes_end_date(
    dated_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code, lines, err = run_find(capsys, "status", "--to", "2026-11-10", "--store", str(dated_store))
    assert (code, err) == (0, [])
    dates = [fields[DATE] for fields in lines]
    assert "2026-11-10" in dates
    assert all(value != "no date" and value <= "2026-11-10" for value in dates)


def test_date_filter_same_day(dated_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_find(
        capsys, "status", "--from", "2026-11-10", "--to", "2026-11-10", "--store", str(dated_store)
    )
    assert (code, err) == (0, [])
    assert lines
    assert all(fields[DATE] == "2026-11-10" for fields in lines)

    code, lines, err = run_find(
        capsys, "status", "--from", "2026-11-17", "--to", "2026-11-03", "--store", str(dated_store)
    )
    assert (code, lines, err) == (0, [], [])


def test_result_lines(ukrainian_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    window_id = "ukrainian-meeting#w0001"
    with closing(duckdb.connect(str(ukrainian_store / STORE_FILE), read_only=True)) as conn:
        title, meeting_date = conn.execute(
            "SELECT title, date FROM meetings WHERE meeting_id = 'ukrainian-meeting'"
        ).fetchone()
        start, speakers, header, text = conn.execute(
            "SELECT start_seconds, speakers, header, text FROM windows WHERE window_id = ?",
            [window_id],
        ).fetchone()
    assert meeting_date is None and start == 5 and len(text) > 200
    hit = find([store_ref(ukrainian_store)], "п'ятницю", Filters(), DEFAULT_FIND_LIMIT, role=None)[0]
    assert hit.item_id == window_id

    code, lines, err = run_find(capsys, "п'ятницю", "--store", str(ukrainian_store))
    assert (code, err) == (0, [])
    assert lines[0] == [
        ukrainian_store.name,
        "window",
        window_id,
        f"{hit.fused:.4f}",
        title,
        "no date",
        "00:00:05",
        hit.citation.speaker,
        hit.citation.text[:200],
        str(hit.citation.position),
    ]
    assert ", ".join(speakers) == "Олена, Йосип, Марко"
    assert not lines[0][TEXT].startswith(header)
    assert all(len(fields) == 10 for fields in lines)
    assert all(re.fullmatch(r"[0-9]\.[0-9]{4}", fields[SCORE]) for fields in lines)


def test_untimed_window_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    folder = tmp_path / "meetings"
    folder.mkdir()
    (folder / "notes.txt").write_text(
        "Quarterly zebra budget planning.\n\nHiring roadmap for zebra teams.\n", encoding="utf-8"
    )
    assert main(["ingest", str(folder), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()

    code, lines, err = run_find(capsys, "zebra", "--store", "index")
    assert (code, err) == (0, [])
    windows = [fields for fields in lines if fields[TYPE] == "window"]
    assert windows
    assert all(fields[TIME] == "--:--:--" for fields in windows)
    assert all(fields[SPEAKERS] == "Unknown" for fields in windows)


def test_store_label_is_folder_name(data_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, _ = run_find(capsys, "status", "--store", "index")
    assert code == 0 and lines
    assert {fields[COLLECTION] for fields in lines} == {"index"}

    custom = data_store.rename(data_store.with_name("custom"))
    for argument in ["custom", "custom/", "./custom", str(custom)]:
        code, lines, _ = run_find(capsys, "status", "--store", argument)
        assert code == 0 and lines
        assert {fields[COLLECTION] for fields in lines} == {"custom"}, argument

    # From inside the store folder, `.` still names the folder: the label comes from the
    # absolute path, not from the argument text.
    with pytest.MonkeyPatch.context() as inside:
        inside.chdir(custom)
        code, lines, _ = run_find(capsys, "status", "--store", ".")
    assert code == 0 and lines
    assert {fields[COLLECTION] for fields in lines} == {"custom"}


def test_store_label_keeps_symlink_name(
    data_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # OQ-2 (D-12): the label is the base name given, so a link is not followed (40-REVIEW IN-04).
    target = data_store.rename(data_store.with_name("v3"))
    target.with_name("index").symlink_to(target, target_is_directory=True)
    code, lines, _ = run_find(capsys, "status", "--store", "index")
    assert code == 0 and lines
    assert {fields[COLLECTION] for fields in lines} == {"index"}

def test_store_embedder_used_whatever_environment(
    data_store: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("MNV_EMBEDDER", "model2vec")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda *a, **kw: pytest.fail("loaded model"))
    code, lines, err = run_find(capsys, "billing", "--store", "index")
    assert (code, err) == (0, [])
    assert lines


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["x", "--limit", "0"], "argument --limit: must be a whole number from 1 to 50"),
        (["x", "--limit", "51"], "argument --limit: must be a whole number from 1 to 50"),
        (["x", "--limit", "abc"], "argument --limit: must be a whole number from 1 to 50"),
        (["  "], "query must not be blank"),
        (["x", "--from", "2026-13-01"], "argument --from: must be a date YYYY-MM-DD"),
        (["x", "--from", "20261110"], "argument --from: must be a date YYYY-MM-DD"),
        (["x", "--to", "x"], "argument --to: must be a date YYYY-MM-DD"),
        (["x", "--type", "words"], "argument --type: invalid choice: 'words'"),
        (["x", "--speaker", "  "], "--speaker must not be blank"),
    ],
    ids=[
        "limit-0", "limit-51", "limit-abc", "blank-query", "month-13", "no-dashes", "to-x",
        "type-words", "blank-speaker",
    ],
)
def test_find_usage_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    args: list[str],
    message: str,
) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as error:
        main(["find", *args, "--store", "index"])
    assert error.value.code == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert "Check mnv find --help." in err
    assert message in err
    assert not list(tmp_path.iterdir())


def test_find_output_redacts_credentials(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    secret = "synthetic-find-credential"
    monkeypatch.setenv("TEST_FIND_KEY", secret)
    (tmp_path / "mnv.yaml").write_text(
        "models:\n  summarize:\n    type: openai\n"
        "    base_url: https://chat.example.test/v1\n    model: m\n"
        "    api_key_env: TEST_FIND_KEY\n",
        encoding="utf-8",
    )
    folder = tmp_path / "meetings"
    folder.mkdir()
    (folder / "secret.txt").write_text(
        f"[00:00:01] Ada: the token is {secret}\n", encoding="utf-8"
    )
    assert main(["ingest", str(folder), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()

    assert main(["find", "token", "--store", "index"]) == 0
    out, err = capsys.readouterr()
    assert out.splitlines()
    assert secret not in out and secret not in err


def _time(seconds: int | None) -> str:
    if seconds is None:
        return "--:--:--"
    return f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}"


def _speakers(names: list[str | None]) -> str:
    return ", ".join("Unknown" if name is None else name for name in names)


# Per type: id, title, date, start seconds, speaker list and display text, from the stored row.
_STORED_ROWS = {
    "utterance": (
        "SELECT u.utterance_id, m.title, m.date, u.start_seconds, [u.speaker], u.text "
        "FROM utterances u JOIN meetings m USING (meeting_id)"
    ),
    "segment": (
        "SELECT s.segment_id, m.title, m.date, s.start_seconds, s.speakers, s.text "
        "FROM segments s JOIN meetings m USING (meeting_id)"
    ),
    "meeting": (
        "SELECT meeting_id, title, date, NULL, participants, summary FROM meetings"
    ),
}


@pytest.mark.parametrize("item_type", ["utterance", "segment", "meeting"])
def test_type_result_fields(
    data_store: Path, capsys: pytest.CaptureFixture[str], item_type: str
) -> None:
    with closing(duckdb.connect(str(data_store / STORE_FILE), read_only=True)) as conn:
        rows = conn.execute(_STORED_ROWS[item_type]).fetchall()
    expected = {
        item_id: [title, date or "no date", _time(start), _speakers(speakers), text[:200]]
        for item_id, title, date, start, speakers, text in rows
    }

    code, lines, err = run_find(
        capsys, "status", "--type", item_type, "--limit", "50", "--store", "index"
    )
    assert (code, err) == (0, [])
    assert {fields[ID] for fields in lines} == set(expected)
    for fields in lines:
        assert fields[TYPE] == item_type
        if item_type == "segment":
            assert fields[TITLE:TIME] == expected[fields[ID]][:2]
            with closing(duckdb.connect(str(data_store / STORE_FILE), read_only=True)) as conn:
                speaker, start, text = conn.execute(
                    "SELECT speaker, start_seconds, text FROM utterances "
                    "WHERE segment_id = ? AND position = ?", [fields[ID], int(fields[-1])]
                ).fetchone()
            assert fields[TIME:-1] == [_time(start), _speakers([speaker]), text[:200]]
        else:
            assert fields[TITLE:] == expected[fields[ID]], fields[ID]
    if item_type == "meeting":
        assert all(fields[TIME] == "--:--:--" for fields in lines)


def test_types_not_built(data_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, lines, err = run_find(capsys, "x", "--type", "decision", "--store", "index")
    assert (code, lines, err) == (0, [], ["mnv: the store has no items of type decision"])

    code, lines, err = run_find(
        capsys,
        "status", "--type", "decision", "--type", "window", "--type", "quote", "--store", "index",
    )
    assert code == 0
    assert err == [
        "mnv: the store has no items of type decision",
        "mnv: the store has no items of type quote",
    ]
    assert lines
    assert all(fields[TYPE] == "window" for fields in lines)

    code, lines, err = run_find(capsys, "x", "--type", "decision", "--store", "missing")
    assert code == 1 and lines == []
    assert len(err) == 1 and err[0].startswith("mnv: error:")


ITEM_TEXTS = {
    "decision": "Move billing to March",
    "commitment": "Send the billing plan",
    "quote": "Billing comes first",
}


def item_store(folder: Path, *kinds: str) -> Path:
    """A hash store of one meeting with one extracted item of each given type."""
    source = folder / "sync.txt"
    source.write_text("[00:00:04] Ada: billing\n[00:00:12] Bob: release\n")
    directory = folder / "items"
    store.ingest(source, directory, "hash")
    if kinds:
        items = [
            Item(kind, "sync#s01", kind, 2, 2, "Bob", {"text": ITEM_TEXTS[kind]}, ITEM_TEXTS[kind])
            for kind in kinds
        ]
        with duckdb.connect(str(directory / STORE_FILE)) as conn:
            publish_items(conn, "sync", items, HashEmbedder())
    return directory


@pytest.mark.parametrize("kind", ITEM_TEXTS)
def test_extracted_items(tmp_path: Path, capsys: pytest.CaptureFixture[str], kind: str) -> None:
    directory = item_store(tmp_path, *ITEM_TEXTS)
    args = ("billing", "--type", kind, "--store", str(directory))

    code, lines, err = run_find(capsys, *args)
    assert (code, err) == (0, [])
    (fields,) = lines
    assert (fields[TYPE], fields[ID], fields[TIME], fields[SPEAKERS], fields[TEXT]) == (
        kind, kind, "00:00:12", "Bob", ITEM_TEXTS[kind],
    )

    assert main(["find", *args, "--json"]) == 0
    out, err = capsys.readouterr()
    (result,) = json.loads(out)["results"]
    assert (result["item_type"], result["text"], err) == (kind, ITEM_TEXTS[kind], "")

    hits, _ = search_configured(load_config(), "billing", 10, filters=Filters((kind,)), store=directory)
    assert [(hit.item_type, hit.text) for hit in hits] == [(kind, ITEM_TEXTS[kind])]


def test_only_absent_types_are_named(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    directory = str(item_store(tmp_path, "decision"))
    types = ("--type", "quote", "--type", "decision", "--type", "window")
    code, lines, err = run_find(capsys, "billing", *types, "--store", directory)
    assert (code, err) == (0, ["mnv: the store has no items of type quote"])
    assert {fields[TYPE] for fields in lines} == {"decision", "window"}

    # A filter that hides every item does not make the type absent.
    hidden = ("--type", "decision", "--speaker", "Nobody", "--store", directory)
    assert run_find(capsys, "billing", *hidden) == (0, [], [])


def test_empty_items_table_holds_no_type(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    directory = item_store(tmp_path, "decision")
    with duckdb.connect(str(directory / STORE_FILE)) as conn:
        conn.execute("DELETE FROM items")
    code, lines, err = run_find(capsys, "billing", "--type", "decision", "--store", str(directory))
    assert (code, lines, err) == (0, [], ["mnv: the store has no items of type decision"])


def test_items_in_one_of_two_collections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    Path("mnv.yaml").write_text("collections: {eng: {}, finance: {}}\n")
    index = tmp_path / "index"
    index.mkdir()
    for name, kinds in (("eng", ()), ("finance", ("decision",))):
        folder = tmp_path / name
        folder.mkdir()
        item_store(folder, *kinds).rename(index / name)
    code, lines, err = run_find(
        capsys, "billing", "--type", "decision", "--type", "quote", "--index-dir", "index"
    )
    assert (code, err) == (0, ["mnv: the store has no items of type quote"])
    assert [(fields[COLLECTION], fields[TYPE]) for fields in lines] == [("finance", "decision")]


def test_speaker_filter(
    ukrainian_store: Path, data_store: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ukrainian = ("--type", "utterance", "--store", str(ukrainian_store))
    code, lines, err = run_find(capsys, "тести", *ukrainian)
    assert (code, err) == (0, [])
    assert any(fields[SPEAKERS] != "Йосип" for fields in lines)

    assert main(["find", "тести", *ukrainian, "--speaker", "йосип"]) == 0
    lower = capsys.readouterr().out
    lines = [line.split("\t") for line in lower.splitlines()]
    assert lines
    assert all(fields[SPEAKERS] == "Йосип" for fields in lines)
    assert main(["find", "тести", *ukrainian, "--speaker", "ЙОСИП"]) == 0
    assert capsys.readouterr().out == lower

    code, lines, err = run_find(capsys, "тести", *ukrainian, "--speaker", "йос")
    assert (code, lines, err) == (0, [], [])

    code, lines, _ = run_find(capsys, "status", "--store", "index")
    assert len({fields[ID] for fields in lines}) > 1
    code, lines, err = run_find(capsys, "status", "--speaker", "lena", "--store", "index")
    assert (code, err) == (0, [])
    assert [fields[ID] for fields in lines] == ["2026-11-10-product-review#w0001"]


def test_speaker_filter_before_top_50(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """D-06: a speaker whose items rank below place 50 in both lists still gets them."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    folder = tmp_path / "meetings"
    folder.mkdir()
    lines = [f"[00:{n // 60:02d}:{n % 60:02d}] Ada: budget budget plan {n}" for n in range(60)]
    lines += [f"[00:01:{n:02d}] Zed: lunch menu {n}" for n in range(3)]
    (folder / "crowded.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert main(["ingest", str(folder), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()

    args = ("budget", "--type", "utterance", "--limit", "50", "--store", "index")
    code, lines_out, _ = run_find(capsys, *args)
    assert code == 0 and len(lines_out) == 50
    assert all(fields[SPEAKERS] == "Ada" for fields in lines_out)

    code, lines_out, err = run_find(capsys, *args, "--speaker", "zed")
    assert (code, err) == (0, [])
    assert len(lines_out) == 3
    assert all(fields[SPEAKERS] == "Zed" for fields in lines_out)


def test_limit_bounds(data_store: Path, capsys: pytest.CaptureFixture[str]) -> None:
    with closing(duckdb.connect(str(data_store / STORE_FILE), read_only=True)) as conn:
        (count,) = conn.execute("SELECT count(*) FROM utterances").fetchone()
    assert count > 10

    args = ("status", "--type", "utterance", "--store", "index")
    for limit, expected in [(None, 10), ("1", 1), ("50", min(50, count))]:
        extra = () if limit is None else ("--limit", limit)
        code, lines, err = run_find(capsys, *args, *extra)
        assert (code, err) == (0, [])
        assert len(lines) == expected, limit


def test_one_collection(two_collections: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Positive control: with no store option, both collection stores are read.
    code, lines, err = run_find(capsys, "budget")
    assert (code, err) == (0, [])
    assert {"eng", "finance"} <= {fields[COLLECTION] for fields in lines}

    code, lines, err = run_find(capsys, "budget", "--collection", "finance")
    assert (code, err) == (0, [])
    assert lines
    assert {fields[COLLECTION] for fields in lines} == {"finance"}


def test_default_reads_every_collection_in_order(
    two_collections: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    stores = resolve_stores(load_config(None))
    assert [ref.collection for ref in stores] == ["eng", "finance"]
    assert [ref.store_dir for ref in stores] == [Path("index/eng"), Path("index/finance")]

    code, lines, err = run_find(capsys, "budget")
    assert (code, err) == (0, [])
    assert {fields[COLLECTION] for fields in lines} == {"eng", "finance"}
    # The finance window is the only keyword match.
    assert (lines[0][COLLECTION], lines[0][ID]) == ("finance", "2026-01-07-budget-review#w0001")

    hits = find(stores, "budget", Filters(), DEFAULT_FIND_LIMIT, role=None)
    assert hits[0].fused == pytest.approx(1.0)
    assert hits == sorted(hits, key=lambda hit: (-hit.fused, hit.collection, hit.item_id))
    assert [(fields[COLLECTION], fields[ID]) for fields in lines] == [
        (hit.collection, hit.item_id) for hit in hits
    ]


def test_index_dir_option(two_collections: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (two_collections / "index").rename(two_collections / "other")

    code, lines, err = run_find(capsys, "budget")
    assert (code, lines) == (1, [])
    (line,) = err
    assert line.startswith("mnv: error:") and "mnv build" in line

    code, lines, err = run_find(capsys, "budget", "--index-dir", "other")
    assert (code, err) == (0, [])
    assert {fields[COLLECTION] for fields in lines} == {"eng", "finance"}


def test_store_and_collection_are_exclusive(
    two_collections: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as error:
        main(["find", "x", "--store", "index/eng", "--collection", "eng"])
    assert error.value.code == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert "Check mnv find --help." in err
    assert "argument --collection: not allowed with argument --store" in err


def _unknown_collection(project: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    return ["budget", "--collection", "nope"]


def _remove_finance_store(project: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    # Ticket 100, option A: by default a configured collection with no store is an error.
    (project / "index" / "finance" / STORE_FILE).unlink()
    return ["budget"]


def _remove_named_finance_store(project: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    return [*_remove_finance_store(project, monkeypatch), "--collection", "finance"]


def _no_configuration(project: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    empty = project / "empty"
    empty.mkdir()
    monkeypatch.chdir(empty)
    return ["budget"]


def _old_finance_store(project: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    with closing(duckdb.connect(str(project / "index" / "finance" / STORE_FILE))) as conn:
        conn.execute("UPDATE store_info SET value = '1' WHERE key = 'format_version'")
    return ["budget"]


@pytest.mark.parametrize(
    ("prepare", "expected"),
    [
        (_unknown_collection, ["unknown collection nope"]),
        (_remove_finance_store, ["collection finance", "run mnv build"]),
        (_remove_named_finance_store, ["collection finance", "run mnv build"]),
        (_no_configuration, ["layer store missing at {home}/layers.duckdb", "mnv ingest"]),
        (_old_finance_store, ["unsupported layer store format 1", "mnv build"]),
    ],
    ids=[
        "unknown-collection",
        "store-not-built",
        "named-store-not-built",
        "no-configuration",
        "old-format",
    ],
)
def test_collection_errors(
    two_collections: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    prepare,
    expected: list[str],
) -> None:
    args = prepare(two_collections, monkeypatch)
    code, lines, err = run_find(capsys, *args)
    assert (code, lines) == (1, [])
    (line,) = err
    assert line.startswith("mnv: error:")
    for text in expected:
        assert text.format(home=two_collections / "mnv-home") in line


def test_empty_collection_store(
    two_collections: Path, empty_collection: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Option A: the empty store mnv build wrote is read like any other and adds no result."""
    code, lines, err = run_find(capsys, "budget")
    assert (code, err) == (0, [])
    assert {fields[COLLECTION] for fields in lines} == {"eng", "finance"}
    assert (lines[0][COLLECTION], lines[0][ID]) == ("finance", "2026-01-07-budget-review#w0001")

    # Only the empty store: no result, no error (BM25 over zero items).
    for item_type in ("window", "utterance", "segment", "meeting"):
        code, lines, err = run_find(
            capsys, "budget", "--collection", empty_collection, "--type", item_type
        )
        assert (code, lines, err) == (0, [], [])


@pytest.mark.parametrize(
    ("prepare", "args"),
    [
        (_old_finance_store, ["budget"]),
        (_remove_finance_store, ["budget", "--collection", "eng", "--collection", "finance"]),
    ],
    ids=["old-format", "missing"],
)
def test_every_store_is_checked_before_any_embedder(
    two_collections: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    prepare,
    args: list[str],
) -> None:
    """WR-01: a bad later store fails before the earlier `eng` store embeds the query."""
    prepare(two_collections, monkeypatch)
    loaded = []

    def spy(*args, **kwargs):
        loaded.append(args)
        raise AssertionError("embedder loaded")

    monkeypatch.setattr("mnv.find.open_store_embedder", spy)
    code, lines, err = run_find(capsys, *args)
    assert (code, lines, loaded) == (1, [], [])
    (line,) = err
    assert line.startswith("mnv: error:") and "index/finance/layers.duckdb" in line


def test_every_embedder_is_checked_before_the_query_is_embedded(
    two_collections: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """WR-01 / re-review IN-01: a later store's embedder check fails before any store embeds
    the query, so an earlier openai store would not have sent it to a provider."""
    real = open_store_embedder
    embedded = []

    @contextmanager
    def checked(conn, **kwargs):
        if checked.calls:
            raise StoreError("store embedder openai:other does not match the configuration")
        checked.calls += 1
        with real(conn, **kwargs) as backend:
            original = backend.embed_query
            backend.embed_query = lambda text: embedded.append(text) or original(text)
            yield backend

    checked.calls = 0
    monkeypatch.setattr("mnv.find.open_store_embedder", checked)
    code, lines, err = run_find(capsys, "budget")
    assert (code, lines, embedded) == (1, [], [])
    (line,) = err
    assert line.startswith("mnv: error:") and "does not match" in line

# Duplicate helpers copied from tests/test_duplicates.py (no cross-module test imports here).
DUPLICATE_NAME = "2026-11-03-design-review.txt"
DUPLICATE_CONFIG = """sources:
  recorder: {type: folder, path: recorder}
  notes: {type: folder, path: notes}
collections:
  eng: {}
  finance: {}
routing:
  rules:
    - {source: recorder, collection: eng}
    - {source: notes, collection: eng}
"""


def synthetic_words(seed: int, count: int = 600) -> list[str]:
    return [f"t{seed}w{index}" for index in range(count)]


def write_meeting(path: Path, words: list[str]) -> None:
    """12 speaker lines of 50 words, alternating Ada and Bo, 30 seconds apart."""
    lines = []
    for number in range(len(words) // 50):
        speaker = "Ada" if number % 2 == 0 else "Bo"
        minutes, seconds = divmod(30 * number, 60)
        text = " ".join(words[number * 50 : (number + 1) * 50])
        lines.append(f"[00:{minutes:02}:{seconds:02}] {speaker}: {text}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _find_ids(capsys: pytest.CaptureFixture[str], *args: str) -> list[str]:
    code, lines, err = run_find(capsys, "t1w5", "--collection", "eng", *args)
    assert (code, err) == (0, [])
    assert lines
    return [fields[ID] for fields in lines]


def test_duplicates_hidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(DUPLICATE_CONFIG, encoding="utf-8")
    words = synthetic_words(1)
    write_meeting(tmp_path / "recorder" / DUPLICATE_NAME, words)
    write_meeting(tmp_path / "notes" / DUPLICATE_NAME, words)
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    capsys.readouterr()

    with closing(duckdb.connect(str(tmp_path / "index" / "eng" / STORE_FILE))) as conn:
        links = dict(conn.execute("SELECT meeting_id, duplicate_of FROM meetings").fetchall())
    (duplicate,) = [meeting for meeting, primary in links.items() if primary is not None]
    primary = links[duplicate]
    assert links == {primary: None, duplicate: primary}

    utterances = ["--type", "utterance", "--limit", "50"]
    ids = _find_ids(capsys, *utterances)
    assert all(item_id.startswith(f"{primary}#") for item_id in ids)

    ids = _find_ids(capsys, *utterances, "--include-duplicates")
    assert {item_id.split("#")[0] for item_id in ids} == {primary, duplicate}

    assert _find_ids(capsys, "--type", "meeting") == [primary]
    ids = _find_ids(capsys, "--type", "meeting", "--include-duplicates")
    assert sorted(ids) == sorted([primary, duplicate])


def test_openai_model_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    openai_transport,
) -> None:
    cwd = tmp_path / "working"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    secret = "synthetic-find-openai-credential"
    monkeypatch.setenv("TEST_FIND_OPENAI_KEY", secret)
    config = tmp_path / "selected.yaml"
    config.write_text(
        "models:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: remote:small\n"
        "    api_key_env: TEST_FIND_OPENAI_KEY\n"
        "    query_prefix: 'question: '\n    document_prefix: 'passage: '\n",
        encoding="utf-8",
    )
    (cwd / "synthetic.txt").write_text("[00:00:04] Ada: raised a billing issue\n", encoding="utf-8")

    def response() -> httpx.Response:
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [2, 0, 0]}]})

    # Four replies for the ingest only: a query request would find no scripted reply.
    fake = openai_transport(*(response() for _ in range(4)))
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    assert main(["--config", str(config), "ingest", "synthetic.txt", "--embedder", "openai", "--store", "index"]) == 0
    capsys.readouterr()
    assert len(fake.requests) == 4
    absent = ("--config", str(config), "find", "x", "--type", "decision", "--store", "index")
    assert main(list(absent)) == 0
    assert capsys.readouterr().err == "mnv: the store has no items of type decision\n"
    assert len(fake.requests) == 4
    config.write_text(
        config.read_text(encoding="utf-8").replace("remote:small", "remote:large"),
        encoding="utf-8",
    )

    code = main(["--config", str(config), "find", "x", "--store", "index"])
    out, err = capsys.readouterr()
    assert code == 1
    assert out == ""
    (line,) = err.splitlines()
    assert line.startswith("mnv: error:")
    assert "openai:remote:small:3" in line and "openai:remote:large" in line
    assert secret not in out and secret not in err
    assert fake.requests[4:] == []


@pytest.mark.parametrize(
    ("key", "stored", "configured"),
    [
        (None, None, None),
        ("query_prefix", "question: ", "q: "),
        ("document_prefix", "passage: ", "doc: "),
    ],
    ids=["matching", "query_prefix", "document_prefix"],
)
def test_openai_prefixes_must_match_store(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    openai_transport,
    key: str | None,
    stored: str | None,
    configured: str | None,
) -> None:
    """STO-002: a query prefix differing from the stored one is refused before any request."""
    cwd = tmp_path / "working"
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    # Not a substring of the meeting id: the CLI redacts the secret from its output.
    secret = "synthetic-find-prefix-credential"
    monkeypatch.setenv("TEST_FIND_OPENAI_KEY", secret)
    config = tmp_path / "selected.yaml"
    config.write_text(
        "models:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: remote:small\n"
        "    api_key_env: TEST_FIND_OPENAI_KEY\n"
        "    query_prefix: 'question: '\n    document_prefix: 'passage: '\n",
        encoding="utf-8",
    )
    (cwd / "synthetic.txt").write_text("[00:00:04] Ada: raised a billing issue\n", encoding="utf-8")

    def response() -> httpx.Response:
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [2, 0, 0]}]})

    # Four replies for the ingest; the probe and the query get replies only when matching.
    replies = 4 if key is not None else 6
    fake = openai_transport(*(response() for _ in range(replies)))
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    ingest = ["ingest", "synthetic.txt", "--store", "remote-store", "--embedder", "openai"]
    assert main(["--config", str(config), *ingest]) == 0
    capsys.readouterr()
    assert len(fake.requests) == 4
    if key is not None:
        before = config.read_text(encoding="utf-8")
        after = before.replace(f"{key}: '{stored}'", f"{key}: '{configured}'")
        assert after != before
        config.write_text(after, encoding="utf-8")

    code = main(["--config", str(config), "find", "x", "--store", "remote-store"])
    out, err = capsys.readouterr()
    if key is None:
        assert code == 0
        assert err == ""
        (line,) = out.splitlines()
        fields = line.split("\t")
        assert fields[0] == "remote-store"
        assert fields[2] == "synthetic#w0001"
        inputs = [request["body"]["input"] for request in fake.requests[4:]]
        assert inputs == [["dimension probe"], ["question: x"]]
        return
    assert code == 1
    assert out == ""
    (line,) = err.splitlines()
    assert line.startswith("mnv: error:")
    expected = (
        f"store remote-store uses {key} {stored!r}, but configuration sets {key} {configured!r}"
    )
    assert expected in line
    assert "run mnv rebuild --store " in line
    assert secret not in out and secret not in err
    assert fake.requests[4:] == []


def test_openai_prefix_mismatch_in_a_later_store_sends_no_request(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    openai_transport,
) -> None:
    """STO-002: every selected store's prefixes are checked before any store probes the
    provider, so a matching `a` store sends nothing when the later `b` store mismatches."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("TEST_FIND_OPENAI_KEY", "synthetic-find-prefix-credential")
    config = tmp_path / "mnv.yaml"
    matching = (
        "models:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: remote:small\n"
        "    api_key_env: TEST_FIND_OPENAI_KEY\n"
        "    query_prefix: 'question: '\n    document_prefix: 'passage: '\n"
        "collections:\n  a: {}\n  b: {}\n"
    )
    (tmp_path / "synthetic.txt").write_text(
        "[00:00:04] Ada: raised a billing issue\n", encoding="utf-8"
    )

    def response() -> httpx.Response:
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [2, 0, 0]}]})

    # Four replies for each ingest only: a probe or query request would find no reply.
    fake = openai_transport(*(response() for _ in range(8)))
    client = httpx.Client

    def create_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", create_client)
    ingest = ["ingest", "synthetic.txt", "--embedder", "openai", "--store"]
    config.write_text(matching, encoding="utf-8")
    assert main(["--config", str(config), *ingest, "index/a"]) == 0
    config.write_text(matching.replace("'question: '", "'q: '"), encoding="utf-8")
    assert main(["--config", str(config), *ingest, "index/b"]) == 0
    capsys.readouterr()
    assert len(fake.requests) == 8
    config.write_text(matching, encoding="utf-8")

    code = main(["--config", str(config), "find", "x"])
    out, err = capsys.readouterr()
    assert (code, out) == (1, "")
    (line,) = err.splitlines()
    assert line.startswith("mnv: error:")
    assert "store index/b uses query_prefix 'q: ', but configuration sets query_prefix 'question: '" in line
    assert line.endswith("run mnv rebuild --collection b")
    assert fake.requests[8:] == []


@pytest.mark.parametrize("confidence", [0.399, 0.4, 0.401])
def test_cli_convex(ukrainian_store, capsys, monkeypatch, confidence):
    monkeypatch.setenv("MNV_SEARCH__FUSION", "convex")
    monkeypatch.setenv("MNV_SEARCH__KEYWORD_WEIGHT", "0.3")
    calls = []
    monkeypatch.setattr("mnv.translation.detect", lambda text: (calls.append(text) or "uk", confidence))
    code, rows, _ = run_find(capsys, "план", "--store", str(ukrainian_store))
    assert code == 0 and rows and calls[0] == "план"
    assert (len(calls) > 1) == (confidence >= 0.4)


def test_citation_and_item_metadata(tmp_path, monkeypatch, capsys):
    import json

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    Path("sync.txt").write_text("[00:00:01] Sam: greeting\n[00:02:10] Ada: billing\n")
    assert main(["ingest", "sync.txt", "--embedder", "hash"]) == 0
    capsys.readouterr()
    for kind in ("window", "segment"):
        args = ["find", "billing", "--type", kind]
        assert main([*args, "--json"]) == 0
        hit = json.loads(capsys.readouterr().out)["results"][0]
        assert hit["start_seconds"] == 1
        assert hit["speakers"] == ["Sam", "Ada"]
        citation = hit["citation"]
        assert citation["position"] == 2
        assert citation["start_time"] == "00:02:10"
        assert citation["speaker"] == "Ada"
        assert citation["snippet"] == "billing"
        assert main(args) == 0
        assert capsys.readouterr().out.strip().split("\t")[6:] == ["00:02:10", "Ada", "billing", "2"]
    assert main(["search", "billing"]) == 0
    assert capsys.readouterr().out == "1. sync, Ada, 00:02:10, position 2\n   billing\n"
