"""One fixture per reader, reader order, explicit choice, summary line and threads.

Requirements SRC-005 to SRC-009 and ING-001, ING-002. The requirement text lives in
openspec/changes/add-providers-and-readers/specs/sources/spec.md and
openspec/changes/add-providers-and-readers/specs/ingest/spec.md.

The fixtures and their hand-written oracles (<name>.expected.json) are in
tests/fixtures/formats/. Every expected value comes from an oracle or is written by hand from
the fixture text; no expected value is built by calling a reader.
"""

import datetime
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from mnv import ingest
from mnv.ingest import READERS, Utterance, format_parse_report, read_transcript

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "formats"
ORACLES = sorted(FIXTURES.glob("*.expected.json"))
ORACLE_SUFFIX = ".expected.json"


def _fixture_for(oracle_path: Path) -> Path:
    """The one fixture file with the oracle's stem that is not the oracle itself."""
    stem = oracle_path.name.removesuffix(ORACLE_SUFFIX)
    matches = [
        path
        for path in FIXTURES.iterdir()
        if path.name.startswith(stem + ".") and not path.name.endswith(ORACLE_SUFFIX)
    ]
    assert len(matches) == 1, f"{oracle_path.name}: expected one fixture, found {matches}"
    return matches[0]


def _load(oracle_path: Path) -> dict:
    return json.loads(oracle_path.read_text(encoding="utf-8"))


def _words(transcript: ingest.Transcript) -> list[str]:
    return [word for utterance in transcript.utterances for word in utterance.text.split()]


CASES = [(_fixture_for(path), _load(path)) for path in ORACLES]
CASE_IDS = [fixture.name for fixture, _ in CASES]


@pytest.mark.parametrize(("fixture", "oracle"), CASES, ids=CASE_IDS)
def test_fixture_matches_its_oracle_without_a_format(fixture, oracle):
    """SRC-005 'One fixture per reader', SRC-007 'Every word is kept', SRC-008, ING-001."""
    transcript = read_transcript(fixture)

    assert transcript.report.reader == oracle["reader"]
    assert len(transcript.utterances) == oracle["utterance_count"]
    assert transcript.report.utterance_count == oracle["utterance_count"]
    assert transcript.utterances[0].speaker == oracle["first_speaker"]
    assert transcript.utterances[0].start_seconds == oracle["first_start_seconds"]
    assert _words(transcript) == oracle["words"]
    if "first_end_seconds" in oracle:
        assert transcript.utterances[0].end_seconds == oracle["first_end_seconds"]
    if "speakers" in oracle:
        assert [u.speaker for u in transcript.utterances] == oracle["speakers"]
    if "starts" in oracle:
        assert [u.start_seconds for u in transcript.utterances] == oracle["starts"]
    if "ends" in oracle:
        assert [u.end_seconds for u in transcript.utterances] == oracle["ends"]
    if "title" in oracle:
        assert transcript.title == oracle["title"]
    if "date" in oracle:
        expected_date = oracle["date"] and datetime.date.fromisoformat(oracle["date"])
        assert transcript.date == expected_date
    if "header" in oracle:
        assert list(transcript.header) == oracle["header"]
    if "appended_lines" in oracle:
        assert list(transcript.report.appended_lines) == oracle["appended_lines"]


def test_every_reader_keeps_exactly_one_fixture():
    """SRC-005 'One fixture per reader': six oracles, one for each reader id."""
    readers = [oracle["reader"] for _, oracle in CASES]

    assert len(ORACLES) == 6
    assert sorted(readers) == sorted(READERS)
    assert set(readers) == set(READERS)


@pytest.mark.parametrize(("fixture", "oracle"), CASES, ids=CASE_IDS)
def test_summary_line_through_the_reader_interface(fixture, oracle):
    """SRC-009: format_parse_report of a read file gives the line built from its oracle."""
    count = oracle["utterance_count"]
    appended = ",".join(str(number) for number in oracle["appended_lines"]) or "none"
    expected = (
        f"reader={oracle['reader']} utterances={count} appended={appended}"
        f" no_speaker={oracle['missing_speaker']} no_time={oracle['missing_time']}"
        f" timed={count - oracle['missing_time']}/{count}"
    )

    assert format_parse_report(read_transcript(fixture).report) == expected


# -- SRC-005 order conflicts ------------------------------------------------------------------


def _bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def test_webvtt_text_in_a_txt_file_is_webvtt():
    """SRC-005: the WEBVTT first line decides, not the .txt name."""
    transcript = ingest.parse_transcript_bytes(_bytes("teams.vtt"), filename="notes.txt")

    assert transcript.report.reader == "webvtt"
    assert transcript.utterances[0].speaker == "Lena Ortiz"


def test_segments_json_named_vtt_is_whisper():
    """SRC-005: JSON with segments comes before WebVTT, whatever the name."""
    transcript = ingest.parse_transcript_bytes(_bytes("whisper.json"), filename="talk.vtt")

    assert transcript.report.reader == "whisper"
    assert transcript.utterances[0].speaker == "SPEAKER_00"


def test_srt_block_in_a_txt_file_is_srt():
    """SRC-005: a first block <n> then hh:mm:ss,mmm --> gives SRT, whatever the name."""
    transcript = ingest.parse_transcript_bytes(_bytes("numbered.srt"), filename="a.txt")

    assert transcript.report.reader == "srt"
    assert transcript.utterances[0].start_seconds == 2


def test_json_without_segments_is_read_as_text():
    """SRC-005, SRC-007: JSON without segments falls through to the text readers."""
    raw = b'{"title": "weekly", "text": "Anna said hello"}'

    transcript = ingest.parse_transcript_bytes(raw, filename="a.json")

    # The one line is not a speaker line ('{"title"' is not a name), so 0 of 1 lines qualify.
    assert transcript.report.reader == "paragraphs"
    assert transcript.utterances == [
        Utterance(None, None, '{"title": "weekly", "text": "Anna said hello"}')
    ]


def test_json_without_segments_with_speaker_lines_is_speaker_lines():
    """SRC-005: the same fall-through gives speaker-lines when half the lines qualify."""
    raw = b'{"note": 1}\nAnna: hello there'

    transcript = ingest.parse_transcript_bytes(raw, filename="a.json")

    assert transcript.report.reader == "speaker-lines"
    assert transcript.header == ('{"note": 1}',)
    assert transcript.utterances == [Utterance("Anna", None, "hello there")]


def test_docx_name_wins_over_the_content():
    """SRC-005: .docx comes first, so WebVTT bytes named .docx are read as DOCX and refused."""
    with pytest.raises(ValueError, match="^cannot read the file as DOCX$"):
        ingest.parse_transcript_bytes(_bytes("teams.vtt"), filename="teams.docx")


def test_upper_case_docx_suffix_counts_as_docx():
    """SRC-005, 35-D13: the suffix is compared without case."""
    transcript = ingest.parse_transcript_bytes(_bytes("document.docx"), filename="NOTES.DOCX")

    assert transcript.report.reader == "docx"


# -- Explicit choice (SRC-005, ticket comment 4 point 1) ---------------------------------------

FIXTURE_FOR_READER = {
    "docx": "document.docx",
    "whisper": "whisper.json",
    "webvtt": "teams.vtt",
    "srt": "numbered.srt",
    "speaker-lines": "turns.txt",
    "paragraphs": "ukrainian.txt",
}


@pytest.mark.parametrize("reader", READERS)
def test_each_reader_is_accepted_by_name(reader):
    """SRC-005: an explicit format names the reader, and the report says so."""
    transcript = read_transcript(FIXTURES / FIXTURE_FOR_READER[reader], format=reader)

    assert transcript.report.reader == reader


def test_explicit_paragraphs_wins_over_the_webvtt_signature():
    """SRC-005: an explicit format wins over the content."""
    transcript = read_transcript(FIXTURES / "teams.vtt", format="paragraphs")

    assert transcript.report.reader == "paragraphs"
    assert all(u.speaker is None and u.start_seconds is None for u in transcript.utterances)


def test_explicit_format_wins_over_the_docx_name():
    """SRC-005: with a format named, a .docx name does not choose the DOCX reader."""
    raw = b"Anna: hello\nOmar: see you"

    transcript = ingest.parse_transcript_bytes(raw, filename="notes.docx", format="speaker-lines")

    assert transcript.report.reader == "speaker-lines"
    assert transcript.utterances == [
        Utterance("Anna", None, "hello"),
        Utterance("Omar", None, "see you"),
    ]


def test_unknown_format_lists_every_reader_id():
    """SRC-005: an unknown reader name raises ValueError that names all six readers."""
    with pytest.raises(ValueError) as error:
        read_transcript(FIXTURES / "turns.txt", format="nope")

    for reader in READERS:
        assert reader in str(error.value)


def test_webvtt_format_on_a_text_file_keeps_the_stray_text():
    """SRC-005, SRC-007: forced WebVTT on turns.txt has no cue; all text stays as stray text."""
    raw = _bytes("turns.txt")

    transcript = read_transcript(FIXTURES / "turns.txt", format="webvtt")

    assert transcript.report.reader == "webvtt"
    # The nine lines form one block before any cue, so they become one speakerless utterance.
    assert transcript.utterances == [Utterance(None, None, " ".join(raw.decode("utf-8").split()))]


def test_speaker_lines_format_on_text_without_speaker_lines_keeps_every_word():
    """SRC-005, SRC-007: forced speaker-lines on ukrainian.txt still reads every word.

    The file has no speaker line, so no line is before a first speaker line (SRC-008) and
    every line becomes text, read with the paragraphs rule; the reader id stays speaker-lines.
    """
    oracle = _load(FIXTURES / "ukrainian.expected.json")

    transcript = read_transcript(FIXTURES / "ukrainian.txt", format="speaker-lines")

    assert transcript.report.reader == "speaker-lines"
    assert transcript.header == ()
    assert _words(transcript) == oracle["words"]
    assert len(transcript.utterances) == oracle["utterance_count"]
    assert all(u.speaker is None and u.start_seconds is None for u in transcript.utterances)


# -- Concurrency (SRC-006, SRC-008, SRC-009, ING-001, ING-002) ---------------------------------


def test_readers_give_the_same_results_from_eight_threads():
    """The readers keep no shared mutable state: 8 threads x 5 rounds equal one sequential read."""
    paths = [fixture for fixture, _ in CASES]
    sequential = [read_transcript(path) for path in paths]

    with ThreadPoolExecutor(max_workers=8) as pool:
        rounds = list(pool.map(lambda _: [read_transcript(path) for path in paths], range(5)))
        jobs = list(pool.map(read_transcript, paths * 5))

    assert all(result == sequential for result in rounds)
    assert jobs == sequential * 5
