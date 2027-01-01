"""`mnv show <meeting_id>` prints a meeting with its utterance positions (SEM-005).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/semantic-search/spec.md.

Stores are read only inside `closing(...)` and closed before each `main` call: DuckDB refuses a
second connection to the same file with a different configuration (40-RESEARCH Pitfall 1).
"""

from contextlib import closing
from pathlib import Path

import duckdb
import pytest

from mnv.cli import main
from mnv.ingest import read_transcript
from mnv.search import display_speaker, format_time
from mnv.store import STORE_FILE

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SAMPLE_ID = "2026-11-10-product-review"


def _stored_meeting(
    store_dir: Path, meeting_id: str
) -> tuple[str, str | None, list[tuple[int, int | None, str | None, str]]]:
    with closing(duckdb.connect(str(store_dir / STORE_FILE), read_only=True)) as conn:
        title, date = conn.execute(
            "SELECT title, date FROM meetings WHERE meeting_id = ?", [meeting_id]
        ).fetchone()
        rows = conn.execute(
            "SELECT position, start_seconds, speaker, text FROM utterances "
            "WHERE meeting_id = ? ORDER BY position",
            [meeting_id],
        ).fetchall()
    return title, date, rows


def _ingest_one(path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    assert main(["ingest", str(path), "--embedder", "hash", "--store", "index"]) == 0
    with closing(duckdb.connect(str(tmp_path / "index" / STORE_FILE), read_only=True)) as conn:
        [(meeting_id,)] = conn.execute("SELECT meeting_id FROM meetings").fetchall()
    return meeting_id


@pytest.mark.parametrize("milliseconds", [250, 251])
def test_src_011_teams(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
    milliseconds: int,
) -> None:
    path = ROOT / "tests/fixtures/exports/teams.vtt"
    if milliseconds == 251:
        text = path.read_text().replace("00:00:00.250", "00:00:00.251")
        path = tmp_path / "teams.vtt"
        path.write_text(text)
    assert read_transcript(path).utterances[0].start_seconds == 0
    meeting_id = _ingest_one(path, tmp_path, monkeypatch)
    capsys.readouterr()
    assert main(["show", meeting_id, "--store", "index"]) == 0
    assert capsys.readouterr().out.splitlines()[1].startswith("1 00:00:00 ")


@pytest.mark.parametrize("at_boundary", [False, True])
@pytest.mark.parametrize(
    ("reader", "filename", "content"),
    [
        ("webvtt", "sample.vtt",
         ("WEBVTT\n\n00:00:00.999 --> 00:00:01.500\n<v Ada>Hello</v>\n\n"
         "00:00:01.999 --> 00:00:03.000\n<v Ben>Hi</v>\n")),
        ("srt", "sample.srt",
         ("1\n00:00:00,999 --> 00:00:01,500\nAda: Hello\n\n"
         "2\n00:00:01,999 --> 00:00:03,000\nBen: Hi\n")),
        ("whisper", "sample.json",
         ('{"segments":[{"start":0.999,"end":1.5,"speaker":"Ada","text":"Hello"},'
         '{"start":1.999,"end":3,"speaker":"Ben","text":"Hi"}]}')),
    ],
)
def test_src_011_boundaries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reader: str, filename: str, content: str,
    at_boundary: bool,
) -> None:
    path = tmp_path / filename
    expected = [0, 1]
    if at_boundary:
        content = content.replace("1.999", "2.000").replace("0.999", "1.000")
        content = content.replace("01,999", "02,000").replace("00,999", "01,000")
        expected = [1, 2]
    path.write_text(content)
    transcript = read_transcript(path)
    assert transcript.report.reader == reader
    assert [utterance.start_seconds for utterance in transcript.utterances] == expected
    meeting_id = _ingest_one(path, tmp_path, monkeypatch)
    _, _, rows = _stored_meeting(tmp_path / "index", meeting_id)
    assert [row[1] for row in rows] == expected


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [
        ("0.9995", "1.9995", [0, 1]),
        ("2.9998", "4.99999999999999999", [2, 5]),
        ("1e999999999999999999999", "7.9995", [None, 7]),
    ],
)
def test_src_011_whisper_sub_millisecond_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    first: str, second: str, expected: list[int | None],
) -> None:
    path = tmp_path / "sample.json"
    path.write_text(
        '{"segments":[{"start":' + first + ',"end":3.5,"text":"Hello"},'
        '{"start":' + second + ',"end":8.5,"text":"Hi"}]}'
    )
    transcript = read_transcript(path)
    assert transcript.report.reader == "whisper"
    assert [cue.text for cue in transcript.utterances] == ["Hello", "Hi"]
    assert [cue.start_seconds for cue in transcript.utterances] == expected
    meeting_id = _ingest_one(path, tmp_path, monkeypatch)
    _, _, rows = _stored_meeting(tmp_path / "index", meeting_id)
    assert [row[1] for row in rows] == expected


def test_sample_meeting_positions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    assert main(["ingest", str(DATA), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()
    title, date, rows = _stored_meeting(tmp_path / "index", SAMPLE_ID)
    assert date == "2026-11-10"
    assert [row[0] for row in rows] == list(range(1, 10))

    assert main(["show", SAMPLE_ID, "--store", "index"]) == 0
    out, err = capsys.readouterr()
    assert err == ""
    lines = out.splitlines()
    assert lines[0] == f"{title}\t2026-11-10"
    assert len(lines) == 1 + 9
    for i, (_position, start, speaker, text) in enumerate(rows, start=1):
        assert lines[i] == f"{i} {format_time(start)} {display_speaker(speaker)}: {text}"

    # The same command prints the same output again.
    assert main(["show", SAMPLE_ID, "--store", "index"]) == 0
    assert capsys.readouterr() == (out, "")


@pytest.fixture
def sample_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Path:
    """A store of data/ at `index` in a `chdir`'d tmp_path."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    assert main(["ingest", str(DATA), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()
    return tmp_path


@pytest.mark.parametrize("meeting_id", ["2026-01-01-nothing", ""])
def test_unknown_meeting_id(
    sample_project: Path, capsys: pytest.CaptureFixture[str], meeting_id: str
) -> None:
    assert main(["show", meeting_id, "--store", "index"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1
    assert err.startswith("mnv: error:")
    assert f"unknown meeting id {meeting_id}".rstrip() in err


def _expected_lines(store_dir: Path, meeting_id: str) -> list[str]:
    title, date, rows = _stored_meeting(store_dir, meeting_id)
    return [f"{title}\t{date or 'no date'}"] + [
        f"{position} {format_time(start)} {display_speaker(speaker)}: {text}"
        for position, start, speaker, text in rows
    ]


def test_show_reads_every_configured_collection(
    two_collections: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """D-13: with neither option, every configured collection in the index_dir is read."""
    finance = _expected_lines(two_collections / "index" / "finance", "2026-01-07-budget-review")
    eng = _expected_lines(two_collections / "index" / "eng", "2026-01-05-eng-standup")
    assert finance[1:] == [
        "1 --:--:-- Dana: The quarterly budget is under plan.",
        "2 --:--:-- Eli: Travel costs went up again.",
    ]

    # The finance meeting lives in the second store in name order.
    assert main(["show", "2026-01-07-budget-review"]) == 0
    assert capsys.readouterr() == ("\n".join(finance) + "\n", "")
    assert main(["show", "2026-01-05-eng-standup"]) == 0
    assert capsys.readouterr() == ("\n".join(eng) + "\n", "")

    # --collection reads only that collection.
    assert main(["show", "2026-01-07-budget-review", "--collection", "finance"]) == 0
    assert capsys.readouterr() == ("\n".join(finance) + "\n", "")
    assert main(["show", "2026-01-07-budget-review", "--collection", "eng"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1
    assert err.startswith("mnv: error:") and "unknown meeting id" in err

    # An unconfigured name is one error line before any path is built.
    assert main(["show", "2026-01-07-budget-review", "--collection", "nope"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1
    assert err.startswith("mnv: error:") and "nope" in err

    # --index-dir replaces the configured index_dir.
    (two_collections / "index").rename(two_collections / "other")
    assert main(["show", "2026-01-07-budget-review"]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1
    assert err.startswith("mnv: error:") and "mnv build" in err
    assert main(["show", "2026-01-07-budget-review", "--index-dir", "other"]) == 0
    assert capsys.readouterr() == ("\n".join(finance) + "\n", "")


def test_show_reads_empty_collection(
    two_collections: Path, empty_collection: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """Option A: the empty store mnv build wrote is read like any other."""
    for meeting_id, collection in [
        ("2026-01-05-eng-standup", "eng"),
        ("2026-01-07-budget-review", "finance"),
    ]:
        expected = _expected_lines(two_collections / "index" / collection, meeting_id)
        assert main(["show", meeting_id]) == 0
        assert capsys.readouterr() == ("\n".join(expected) + "\n", "")

    # Only the empty store: the id is not there.
    assert main(["show", "2026-01-05-eng-standup", "--collection", empty_collection]) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1
    assert err.startswith("mnv: error:") and "unknown meeting id" in err


@pytest.mark.parametrize("named", [False, True])
def test_show_missing_collection_store_is_an_error(
    two_collections: Path, capsys: pytest.CaptureFixture[str], named: bool
) -> None:
    """Option A: a configured collection with no store is one error line naming it, exit 1."""
    (two_collections / "index" / "finance" / STORE_FILE).unlink()
    args = ["show", "2026-01-05-eng-standup"] + (["--collection", "finance"] if named else [])
    assert main(args) == 1
    out, err = capsys.readouterr()
    assert out == ""
    assert len(err.splitlines()) == 1
    assert err.startswith("mnv: error:")
    assert "collection finance" in err and "run mnv build" in err


def test_show_store_and_collection_are_exclusive(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """D-05: --store and --collection together are a usage error."""
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit) as error:
        main(["show", "x", "--store", "index", "--collection", "eng"])
    assert error.value.code == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert "Check mnv show --help." in err
    # An unknown option also exits 2; this message proves the exclusive group.
    assert "argument --collection: not allowed with argument --store" in err
    assert not list(tmp_path.iterdir())


def test_show_untimed_and_cleaned_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Untimed, speakerless paragraphs print as --:--:-- and Unknown, in position order, and
    control characters, U+2028 and U+2029 print as spaces so each utterance stays one line."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("MNV_LANGUAGE__MODE", "multilingual")
    folder = tmp_path / "meetings"
    folder.mkdir()
    (folder / "notes.txt").write_text(
        "Quarterly zebra budget planning.\n\nHiring roadmap for zebra teams.\n", encoding="utf-8"
    )
    assert main(["ingest", str(folder), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()
    title, date, _rows = _stored_meeting(tmp_path / "index", "notes")
    header = f"{title}\t{date or 'no date'}"

    assert main(["show", "notes", "--store", "index"]) == 0
    out, err = capsys.readouterr()
    assert err == ""
    assert out.splitlines() == [
        header,
        "1 --:--:-- Unknown: Quarterly zebra budget planning.",
        "2 --:--:-- Unknown: Hiring roadmap for zebra teams.",
    ]

    with closing(duckdb.connect(str(tmp_path / "index" / STORE_FILE))) as conn:
        conn.execute("UPDATE meetings SET title = ? WHERE meeting_id = 'notes'", ["Notes\u2029v2"])
        conn.execute(
            "UPDATE utterances SET text = ? WHERE meeting_id = 'notes' AND position = 1",
            ["Quarterly\x1bzebra\u2028budget\nplanning."],
        )
        # Position 2 gets an earlier time than untimed position 1: lines still follow position.
        conn.execute(
            "UPDATE utterances SET speaker = ?, start_seconds = 5 "
            "WHERE meeting_id = 'notes' AND position = 2",
            ["Ana\u2028Lee"],
        )
    assert main(["show", "notes", "--store", "index"]) == 0
    out, err = capsys.readouterr()
    assert err == ""
    assert out.splitlines() == [
        f"Notes v2\t{date or 'no date'}",
        "1 --:--:-- Unknown: Quarterly zebra budget planning.",
        "2 00:00:05 Ana Lee: Hiring roadmap for zebra teams.",
    ]


def _snapshot(root: Path) -> dict[Path, bytes]:
    return {
        path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()
    }


def test_find_and_show_write_nothing(
    two_collections: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """SEM-004 and SEM-005 only read stores: every file under the project is unchanged."""
    before = _snapshot(two_collections)
    assert any(path.name == STORE_FILE for path in before)

    assert main(["find", "budget"]) == 0
    assert main(["find", "budget", "--collection", "eng", "--type", "utterance"]) == 0
    assert main(["show", "2026-01-07-budget-review"]) == 0
    capsys.readouterr()

    assert _snapshot(two_collections) == before


def test_show_output_redacts_credentials(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    secret = "synthetic-show-credential"
    monkeypatch.setenv("TEST_SHOW_KEY", secret)
    (tmp_path / "mnv.yaml").write_text(
        "models:\n  summarize:\n    type: openai\n"
        "    base_url: https://chat.example.test/v1\n    model: m\n"
        "    api_key_env: TEST_SHOW_KEY\n",
        encoding="utf-8",
    )
    folder = tmp_path / "meetings"
    folder.mkdir()
    (folder / "secret.txt").write_text(
        f"[00:00:01] Ada: the token is {secret}\n", encoding="utf-8"
    )
    assert main(["ingest", str(folder), "--embedder", "hash", "--store", "index"]) == 0
    capsys.readouterr()

    assert main(["show", "secret", "--store", "index"]) == 0
    out, err = capsys.readouterr()
    assert out.splitlines()
    assert secret not in out and secret not in err
