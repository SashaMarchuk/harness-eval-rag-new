"""Property tests for the transcript readers (SEC-002).

Each reader gets mutated copies of its fixtures and must return utterances or raise its
documented error within two seconds. The seed is fixed, so a failure repeats. For a longer
manual run set MNV_FUZZ_EXAMPLES, for example MNV_FUZZ_EXAMPLES=5000.

An input that failed once goes to REGRESSIONS or SLOW_REGRESSIONS. The last tests read a large
valid file per format, so that a stricter reader cannot pass by refusing ordinary meetings.
"""

import io
import json
import os
import re
import signal
import time
import zipfile
from contextlib import contextmanager
from datetime import date
from hashlib import sha256

import docx
import pytest
from hypothesis import HealthCheck, Phase, given, seed, settings
from hypothesis import strategies as st
from hypothesis.internal.conjecture import providers
from test_ingest_formats import FIXTURE_FOR_READER, FIXTURES

from mnv.diagnostics import Diagnostic
from mnv.ingest import (
    READERS,
    Utterance,
    parse_transcript_bytes,
    read_transcript,
    transcript_text,
)

EXAMPLES = max(200, int(os.getenv("MNV_FUZZ_EXAMPLES", "200")))
MAX_SECONDS = 2
# Growth by repetition stops here, so that a slow machine stays far from the time limit.
MAX_GROWN_BYTES = 100_000

# Markdown is chosen by file name only, so it is not in READERS.
SUFFIXES = {
    "docx": ".docx",
    "whisper": ".json",
    "webvtt": ".vtt",
    "srt": ".srt",
    "speaker-lines": ".txt",
    "paragraphs": ".txt",
    "markdown": ".md",
}

MARKDOWN_SEEDS = [
    b"---\ntitle: Weekly sync\ndate: 2026-11-03\n---\n# Notes\nAna: hello\nBen: hi\n",
    b"---\n\nAna: the plan: ship it\n---\nBen: yes\n\nDecisions\n===\n\n> Ana: quoted\n",
    b"# Notes\n\n- Approved launch\n- Set budget\n\n```\nAna: literal\n---\n```\n\n    # code\n",
    b"First paragraph.\n\n1. One\n   > nested\n\n<div>\nhtml\n</div>\n\nTitle\n---\n[Ana]: hello\n",
]


# ---------------------------------------------------------------------------------------------
# The property


class _TooSlow(BaseException):
    """Not an Exception: a reader that catches OSError or ValueError must not swallow it."""


@contextmanager
def time_limit():
    """Readers only compute, so CPU time is their cost; a busy machine does not change it."""

    def stop(*_):
        raise _TooSlow

    # Without setitimer (Windows) a slow reader is still reported, but only when it returns.
    interrupt = hasattr(signal, "setitimer")
    if interrupt:
        previous = signal.signal(signal.SIGVTALRM, stop)
        # It repeats because Python drops an exception raised inside a garbage collector callback.
        signal.setitimer(signal.ITIMER_VIRTUAL, MAX_SECONDS, 1)
    start = time.process_time()
    try:
        yield
        slow = time.process_time() - start > MAX_SECONDS
    except _TooSlow:
        slow = True
    finally:
        if interrupt:
            signal.setitimer(signal.ITIMER_VIRTUAL, 0)
            signal.signal(signal.SIGVTALRM, previous)
    assert not slow, f"the reader needs more than {MAX_SECONDS} seconds"


def read_or_refuse(read, raw, **options):
    """Return what the reader returns, or its documented error; anything else propagates."""
    result = None
    with time_limit():
        try:
            result = read(raw, **options)
        except ValueError as error:
            # Every documented error carries a Diagnostic; only the codec error is raised as is.
            # A bare ValueError is an accident inside a reader, not a documented refusal.
            if not isinstance(error, UnicodeDecodeError):
                assert isinstance(error.args[0], Diagnostic), repr(error)
            result = error
    return result


def check(reader, raw):
    """Read the bytes by reader name and by file name, as sync does; return the outcomes."""
    choices = [{"filename": f"export{SUFFIXES[reader]}"}]
    if reader in READERS:
        choices.append({"format": reader})
    outcomes = []
    for options in choices:
        read_or_refuse(transcript_text, raw, **options)
        result = read_or_refuse(parse_transcript_bytes, raw, **options)
        if isinstance(result, ValueError):
            outcomes.append(type(result).__name__)
            continue
        assert result.utterances
        for utterance in result.utterances:
            assert isinstance(utterance, Utterance)
            assert utterance.text.strip()
            assert utterance.start_seconds is None or utterance.start_seconds >= 0
            # The store hashes and saves these as UTF-8.
            f"{utterance.speaker}{utterance.text}".encode()
        f"{result.title}{result.header}".encode()
        outcomes.append(result.report.reader)
    return outcomes


# ---------------------------------------------------------------------------------------------
# Mutations

FRAGMENTS = [
    b"\x00", b"\xff", b"\xff\xfe", b"\xfe\xff", b"\xef\xbb\xbf", b"\xed\xa0\x80", b"\r", b"\n\n",
    "\u2028".encode(), "\u00a0".encode(), "\u0301".encode(), "\U0001f600".encode(),
    b" --> ", b"00:99:99.999 --> 00:00:00.000", b"99999999999:00:00,000 --> -1", b"--> 00:01.000",
    b"WEBVTT\n\n", b"NOTE ", b"<v ", b"<v.a.b >", b"</v>", b"<font ", b"&#0;", b"&#x110000;",
    b"&#55296;", b"&nope;", b"[", b"]: ", b"[Ana 99:99] ", b"(1:2) ", b": ", b"Ana: ", b"9" * 5000,
    b"---\n", b"...\n", b"```\n", b"> ", b"- ", b"\t", b"# ", b"===\n", b"<!--", b"*a **", b"![",
    b"{", b"}", b'"', b"\\ud800", b"NaN", b"1e999", b"null", b"[[[[",
    b"<w:p>", b"</w:p>", b"<w:br w:type='x'/>", b"&lt;", b"<!DOCTYPE a [<!ENTITY b 'c'>]>&b;",
]  # fmt: skip
YAML_VALUES = [
    "!!bool maybe", "!!int ''", "!!float ''", "!!timestamp soon", "!!null x", "!!binary '*'",
    "!!python/name:os.system", "!!set {a}", "!!omap [1]", "2026-99-99", "2026-01-01 25:00:00",
    "0b_", "1:99:99", ".inf", '"\\ud800"', "*missing", "&a [*a]", "{<<: 1}", "{[a]: b}", "'", "[",
    "-", "? x", "|", "\x00", "9" * 5000, "Ana: hi", "~", "",
]  # fmt: skip
ENCODINGS = ["utf-8-sig", "utf-16", "utf-16-le", "utf-32", "cp1251", "latin-1"]


@st.composite
def edited(draw, raw):
    """One to three byte edits anywhere in the file."""
    for _ in range(draw(st.integers(1, 3))):
        start = draw(st.integers(0, len(raw)))
        end = min(len(raw), start + draw(st.integers(1, 64)))
        kind = draw(st.sampled_from(["truncate", "delete", "insert", "replace", "repeat"]))
        if kind == "truncate":
            raw = raw[:start]
        elif kind == "delete":
            raw = raw[:start] + raw[end:]
        elif kind == "repeat":
            times = min(draw(st.integers(2, 5000)), MAX_GROWN_BYTES // max(1, end - start))
            raw = raw[:start] + raw[start:end] * times + raw[end:]
        else:
            new = draw(st.one_of(st.sampled_from(FRAGMENTS), st.binary(min_size=1, max_size=16)))
            raw = raw[:start] + new + raw[start if kind == "insert" else end :]
    return raw


@st.composite
def edited_lines(draw, raw):
    """Whole lines dropped, emptied, repeated, moved or replaced, as a broken export has them."""
    lines = raw.splitlines(keepends=True)
    for _ in range(draw(st.integers(1, 4))):
        index = draw(st.integers(0, len(lines) - 1))
        kind = draw(st.sampled_from(["drop", "empty", "repeat", "move", "replace"]))
        line = lines.pop(index)
        if kind == "empty":
            lines.insert(index, b"\n")
        elif kind == "repeat":
            lines[index:index] = [line] * draw(st.integers(2, 200))
        elif kind == "move":
            lines.insert(draw(st.integers(0, len(lines))), line)
        elif kind == "replace":
            lines.insert(index, draw(st.sampled_from(FRAGMENTS)) + b"\n")
        lines = lines or [b"\n"]
    return b"".join(lines)


def reencoded(raw):
    text = raw.decode()
    return st.sampled_from(ENCODINGS).map(lambda name: text.encode(name, "replace"))


JSON_VALUES = st.recursive(
    st.one_of(
        st.none(),
        st.booleans(),
        st.integers(),
        st.floats(),
        st.text(max_size=20),
        st.sampled_from(["\ud800", "\udc00 x", " ", -1, 10**400, 1e308, "00:01"]),
    ),
    lambda inner: st.lists(inner, max_size=3) | st.dictionaries(st.text(max_size=5), inner, max_size=3),
    max_leaves=5,
)


@st.composite
def edited_json(draw, raw):
    data = json.loads(raw)
    for _ in range(draw(st.integers(1, 3))):
        segments = data.get("segments")
        kind = draw(st.sampled_from(["field", "field", "field", "missing", "segment", "top"]))
        if kind == "top" or not isinstance(segments, list) or not segments:
            data[draw(st.sampled_from(["segments", "language"]))] = draw(JSON_VALUES)
            continue
        index = draw(st.integers(0, len(segments) - 1))
        field = draw(st.sampled_from(["text", "speaker", "start", "end"]))
        if kind == "segment" or not isinstance(segments[index], dict):
            segments[index] = draw(JSON_VALUES)
        elif kind == "missing":
            segments[index].pop(field, None)
        else:
            segments[index][field] = draw(JSON_VALUES)
    return json.dumps(data).encode()


@st.composite
def edited_front_matter(draw, raw):
    key = draw(st.sampled_from(["title", "date", "author", "Ana", "? a", "<<"]))
    blank = draw(st.sampled_from(["", "\n"]))
    return f"---\n{blank}{key}: {draw(st.sampled_from(YAML_VALUES))}\n---\n".encode() + raw


def zipped(members, compression=zipfile.ZIP_DEFLATED):
    """Fixed member metadata, so that one seed always gives the same bytes."""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        for name, content in members:
            archive.writestr(zipfile.ZipInfo(name), content, compression)
    return output.getvalue()


def unzipped(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        return [(name, archive.read(name)) for name in archive.namelist()]


@st.composite
def edited_archive(draw, raw):
    """A valid archive around a damaged, missing or renamed part."""
    members = unzipped(raw)
    names = [name for name, _ in members]
    likely = [n for n in names if n.endswith(("document.xml", ".rels", "[Content_Types].xml"))]
    index = names.index(draw(st.sampled_from(likely) | st.sampled_from(names)))
    name, content = members[index]
    kind = draw(st.sampled_from(["bytes", "attribute", "tag", "missing", "renamed"]))
    if kind == "missing":
        del members[index]
    elif kind == "renamed":
        members[index] = (draw(st.sampled_from(["x.xml", "../x", "/", "word/"])), content)
    elif kind == "bytes":
        members[index] = (name, draw(edited(content)))
    else:
        pattern = rb'\s[\w:]+="[^"]*"' if kind == "attribute" else rb"</?[\w:]+"
        found = list(re.finditer(pattern, content))
        if found:
            match = draw(st.sampled_from(found))
            new = draw(st.sampled_from([b"", b' w:val="x"', b' Id=""', b"<w:t", b"</w:body"]))
            members[index] = (name, content[: match.start()] + new + content[match.end() :])
    methods = [zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA]
    return zipped(members, draw(st.sampled_from(methods)))


def rich_docx():
    """Runs, breaks, a table and a real style part, which the small fixture does not have."""
    document = docx.Document()
    document.add_heading("Planning", 1)
    paragraph = document.add_paragraph("Ana: first line")
    paragraph.add_run().add_break()
    paragraph.add_run("second\tline").bold = True
    document.add_table(1, 1).cell(0, 0).text = "cell"
    document.add_paragraph("Ben: done")
    output = io.BytesIO()
    document.save(output)
    return zipped(unzipped(output.getvalue()))


def seeds_for(reader):
    if reader == "markdown":
        return MARKDOWN_SEEDS
    seeds = [(FIXTURES / FIXTURE_FOR_READER[reader]).read_bytes()]
    if reader == "docx":
        seeds.append(rich_docx())
    if reader in ("webvtt", "srt"):
        exports = sorted((FIXTURES.parent / "exports").glob(f"*{SUFFIXES[reader]}"))
        assert exports
        seeds += [path.read_bytes() for path in exports]
    return seeds


def mutations(reader):
    def mutate(raw):
        choices = [edited(raw)]
        if reader == "docx":
            return st.one_of(*choices, edited_archive(raw), edited_archive(raw))
        choices += [edited_lines(raw), edited_lines(raw).flatmap(edited), reencoded(raw)]
        if reader == "whisper":
            choices += [edited_json(raw), edited_json(raw)]
        if reader == "markdown":
            choices += [edited_front_matter(raw), edited_front_matter(raw)]
        return st.one_of(*choices)

    return st.sampled_from(seeds_for(reader)).flatmap(mutate)


def test_every_reader_is_fuzzed():
    assert set(SUFFIXES) == {*READERS, "markdown"}


@pytest.mark.parametrize("reader", SUFFIXES)
def test_mutated_fixtures(reader, monkeypatch):
    """SEC-002 'CI profile'."""
    # Hypothesis also draws constants found in the imported modules of this project. Without
    # this line the inputs of one seed would depend on which other tests ran before.
    monkeypatch.setattr(providers, "_get_local_constants", providers.Constants)
    outcomes = []
    digest = sha256()

    @seed(175)
    @settings(
        max_examples=EXAMPLES,
        database=None,
        deadline=None,  # time_limit measures each read alone
        phases=[Phase.generate, Phase.shrink],
        suppress_health_check=list(HealthCheck),
    )
    @given(mutations(reader))
    def exercise(raw):
        found = check(reader, raw)
        outcomes.extend(found)
        digest.update(sha256(raw).digest() + repr(found).encode())

    exercise()
    # Compare two runs with: pytest -s tests/test_reader_fuzz.py
    print(f"\n{reader}: {len(outcomes)} reads, {digest.hexdigest()[:16]}")
    assert len(outcomes) >= EXAMPLES * (1 if reader == "markdown" else 2)
    # A generator that only makes refused files, or only readable ones, tests half of the rule.
    refused = sum(outcome.endswith("Error") for outcome in outcomes)
    assert 0 < refused < len(outcomes)


# ---------------------------------------------------------------------------------------------
# Inputs that failed once (SEC-002 'Found failures stay fixed')

INVALID = "invalid Markdown front matter"


@pytest.mark.parametrize(
    "value",
    # PyYAML raised KeyError, AttributeError and IndexError for these.
    ["!!bool maybe", "!!timestamp soon", "!!int", "!!int ''", "!!float ''"],
)
def test_tag_that_does_not_fit_its_value(value):
    metadata = f"---\ntitle: Sync\nx: {value}\n---\nAna: hello\n".encode()
    assert check("markdown", metadata) == ["ValueError"]
    with pytest.raises(ValueError, match=INVALID):
        parse_transcript_bytes(metadata, filename="notes.md")

    # Speech between two rules is not metadata, so the same words stay speech.
    speech = f"---\n\nAna: {value}\n---\nBen: hi\n".encode()
    assert check("markdown", speech) == ["speaker-lines"]
    utterances = parse_transcript_bytes(speech, filename="notes.md").utterances
    assert [(u.speaker, u.text) for u in utterances] == [("Ana", value), ("Ben", "hi")]


def test_half_of_a_surrogate_pair():
    """The reader returned text that UTF-8 cannot hold, and one such file stopped `mnv build`."""
    raw = rb'''{"segments": [{"text": "one \ud800 two", "speaker": "Ana \udc00"},
                           {"text": "smile \ud83d\ude00", "speaker": "Ben"}]}'''
    assert check("whisper", raw) == ["whisper", "whisper"]
    utterances = parse_transcript_bytes(raw, filename="a.json").utterances
    assert [(u.speaker, u.text) for u in utterances] == [
        ("Ana \ufffd", "one \ufffd two"),
        ("Ben", "smile \U0001f600"),
    ]
    assert transcript_text(raw, filename="a.json") == "one \ufffd two\nsmile \U0001f600"

    raw = b'---\ntitle: "Sync \\ud800"\n---\nAna: hello\n'
    assert check("markdown", raw) == ["speaker-lines"]
    assert parse_transcript_bytes(raw, filename="a.md").title == "Sync \ufffd"


def _clock(milliseconds, mark):
    seconds = milliseconds // 1000
    clock = f"{seconds // 3600:02}:{seconds // 60 % 60:02}:{seconds % 60:02}"
    return f"{clock}{mark}{milliseconds % 1000:03}"


WORDS = " ".join(["the same person keeps talking about the next quarter and nobody interrupts"] * 10)
CUE = "1\n00:00:00,000 --> 00:00:00,900\nAna: hello\n\n"


def _one_speaker_srt(count):
    return "\n".join(
        f"{i + 1}\n{_clock(i * 1000, ',')} --> {_clock(i * 1000 + 900, ',')}\nAna: {WORDS}\n"
        for i in range(count)
    )


def _one_speaker_json(count):
    segments = [
        {"start": i, "end": i + 0.9, "speaker": "Ana", "text": WORDS} for i in range(count)
    ]
    return json.dumps({"segments": segments}, indent=1)


# Each took longer than MAX_SECONDS: text was extended in a loop, and Markdown brackets went
# through the inline parser, whose result nobody used. Values: reader, file text, whole speech.
SLOW_REGRESSIONS = {
    "continuation lines": lambda: (
        "speaker-lines",
        "Ana: hello\n" + f"{WORDS}\n" * 15_000,
        "hello" + f" {WORDS}" * 15_000,
    ),
    "stray caption text": lambda: (
        "srt",
        CUE + f"{WORDS}\n\n" * 15_000,
        "hello" + f" {WORDS}" * 15_000,
    ),
    "one speaker in captions": lambda: (
        "srt",
        _one_speaker_srt(15_000),
        " ".join([WORDS] * 15_000),
    ),
    "one speaker in Whisper JSON": lambda: (
        "whisper",
        _one_speaker_json(15_000),
        " ".join([WORDS] * 15_000),
    ),
    "brackets in Markdown": lambda: (
        "markdown",
        "Ana: hello\n" + ("[" * 100 + "\n") * 4000,
        "hello" + (" " + "[" * 100) * 4000,
    ),
}


@pytest.mark.parametrize("name", SLOW_REGRESSIONS)
def test_slow_input(name):
    reader, text, speech = SLOW_REGRESSIONS[name]()
    options = {"format": reader} if reader in READERS else {"filename": "notes.md"}
    transcript = read_or_refuse(parse_transcript_bytes, text.encode(), **options)
    assert [(u.speaker, u.text) for u in transcript.utterances] == [("Ana", speech)]


# ---------------------------------------------------------------------------------------------
# Ordinary large files stay readable

SPEAKERS = ["Olena Kovalenko", "Tomás Ruiz", "O'Brien", "Анна"]
LINES = [
    "Good morning, let us start with the release plan: two items are open.",
    "The budget is 12,500 per month, so 3 > 2 offers fit [see the sheet] & we can choose.",
    "Почнімо з бюджету: він менший, ніж торік, але об'єм роботи той самий.",
    "At 10:30 we call the vendor -- https://example.com/offers?id=7&page=2 has the list.",
    "Yes.",
    "I think *that* is fine; what about the {template} and the 50% discount?",
    "One long answer follows. " + "We looked at the numbers again and they did not change. " * 12,
]
# One hour, a turn every four seconds.
TURNS = [
    (SPEAKERS[i % 4], i * 4, f"{LINES[i % len(LINES)].strip()} (item {i})") for i in range(900)
]
HEADER = ["Weekly planning", "2026-11-10", "Duration: 60 min"]


def _as_lines():
    return [f"[{_clock(at * 1000, '.')[:8]}] {name}: {text}" for name, at, text in TURNS]


def _as_txt():
    return "\n".join(HEADER + _as_lines()).encode("utf-8")


def _as_utf16_txt():
    return "\r\n".join(HEADER + _as_lines()).encode("utf-16")


def _as_paragraphs():
    return "\n\n".join(["# Weekly planning"] + [text for _, _, text in TURNS]).encode()


def _as_markdown():
    lines = _as_lines()
    head = ["---", "title: Weekly planning", "date: 2026-11-10", "---", "# Notes", ""]
    return "\n".join([*head, *lines[:450], "", "## Second half", "", *lines[450:]]).encode()


def _as_vtt():
    cues = [
        f"{i}-0\n{_clock(at * 1000, '.')} --> {_clock(at * 1000 + 3500, '.')}\n"
        f"<v {name}>{text.replace('&', '&amp;').replace('>', '&gt;')}</v>\n"
        for i, (name, at, text) in enumerate(TURNS)
    ]
    return "\n".join(["WEBVTT\n", "NOTE exported by a meeting tool\n", *cues]).encode()


def _as_srt():
    return "\r\n".join(
        f"{i}\r\n{_clock(at * 1000, ',')} --> {_clock(at * 1000 + 3500, ',')}\r\n{name}: {text}\r\n"
        for i, (name, at, text) in enumerate(TURNS, 1)
    ).encode("utf-8-sig")


def _as_whisper():
    """With word timings, as WhisperX writes them, over a megabyte for one hour."""
    segments = [
        {
            "start": at + 0.25,
            "end": at + 3.5,
            "text": f" {text}",
            "words": [
                {"word": word, "start": at + 0.25, "end": at + 0.5, "score": 0.912}
                for word in text.split()
            ],
            "speaker": name,
        }
        for name, at, text in TURNS
    ]
    # One line per value: a line above limits.max_line_chars is refused for JSON too.
    return json.dumps({"segments": segments, "language": "en"}, indent=2).encode()


def _as_docx():
    document = docx.Document()
    for line in HEADER + _as_lines():
        document.add_paragraph(line)
    output = io.BytesIO()
    document.save(output)
    return output.getvalue()


@pytest.mark.parametrize(
    ("build", "name", "reader"),
    [
        (_as_txt, "call.txt", "speaker-lines"),
        (_as_utf16_txt, "call.txt", "speaker-lines"),
        (_as_paragraphs, "call.txt", "paragraphs"),
        (_as_markdown, "call.md", "speaker-lines"),
        (_as_vtt, "call.vtt", "webvtt"),
        (_as_srt, "call.srt", "srt"),
        (_as_whisper, "call.json", "whisper"),
        (_as_docx, "call.docx", "docx"),
    ],
)
def test_one_hour_meeting(tmp_path, build, name, reader):
    raw = build()
    path = tmp_path / name
    path.write_bytes(raw)
    with time_limit():
        transcript = read_transcript(path)

    expected = TURNS if reader != "paragraphs" else [(None, None, text) for _, _, text in TURNS]
    found = [(u.speaker, u.start_seconds, u.text) for u in transcript.utterances]
    assert found == expected
    assert transcript.report.reader == reader
    assert transcript.report.appended_lines == ()
    if reader in ("webvtt", "srt", "whisper"):
        assert transcript.title == "call"  # captions and JSON have no title line
    else:
        assert transcript.title == "Weekly planning"
    if reader in ("speaker-lines", "docx"):
        assert transcript.date == date(2026, 11, 10)
