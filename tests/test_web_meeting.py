"""Tests for WEB-002: the meeting page at /meetings/<id>.

The requirement text lives in openspec/specs/web/spec.md.
"""

import re
import shutil
from collections import Counter
from html import escape
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import INDEX_UNAVAILABLE, MEETING_NOT_FOUND, create_app
from mnv.chunking import chunk_utterances
from mnv.index import IndexBuildError, build_index, index_folder, save_index
from mnv.ingest import Utterance, read_transcript

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
HTML = "text/html; charset=utf-8"


def write(path: Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def client_for(folder: Path, tmp_path: Path) -> TestClient:
    index_folder(folder, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


@pytest.fixture
def client(tmp_path):
    index_folder(DATA_DIR, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


class MeetingPage(HTMLParser):
    """Collect what the tests check: tags, attribute values, title, h1, utterances, messages."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: Counter[str] = Counter()
        self.attr_values: list[str] = []
        self.attrs_by_tag: list[tuple[str, dict[str, str | None]]] = []
        self.title = ""
        self.h1 = ""
        self.utterances: list[tuple[int, str, str, str]] = []
        self.messages: list[str] = []
        self._open: list[tuple[str, str]] = []  # (tag, field) of the collectors still open
        self._buffers: dict[str, str] = {}
        self._item: dict[str, object] | None = None

    def handle_starttag(self, tag, attrs):
        self.tags[tag] += 1
        attr_map = dict(attrs)
        self.attrs_by_tag.append((tag, attr_map))
        self.attr_values.extend(value for _, value in attrs if value is not None)
        classes = (attr_map.get("class") or "").split()
        field = None
        if tag in ("title", "h1"):
            field = tag
        elif tag == "li" and "utterance" in classes:
            self._item = {"seconds": int(attr_map["data-seconds"] or "0")}
        elif tag == "span" and self._item is not None:
            field = next((name for name in ("time", "speaker", "text") if name in classes), None)
        elif "message" in classes:
            field = "message"
        if field is not None:
            self._open.append((tag, field))
            self._buffers[field] = ""

    def handle_endtag(self, tag):
        if tag == "li" and self._item is not None:
            item = self._item
            self.utterances.append((item["seconds"], item["time"], item["speaker"], item["text"]))
            self._item = None
        if not self._open or self._open[-1][0] != tag:
            return
        _, field = self._open.pop()
        value = self._buffers[field]
        if field in ("title", "h1"):
            setattr(self, field, value)
        elif field == "message":
            self.messages.append(value)
        elif self._item is not None:
            self._item[field] = value

    def handle_data(self, data):
        if self._open:
            self._buffers[self._open[-1][1]] += data


def parse(response) -> MeetingPage:
    page = MeetingPage()
    page.feed(response.text)
    page.close()
    return page


def test_meeting_page_shows_title_and_every_utterance_in_order(client):
    response = client.get("/meetings/2026-11-10-product-review")

    assert response.status_code == 200
    assert response.headers["content-type"] == HTML
    page = parse(response)
    assert "form" not in page.tags
    assert page.title == "Product review — 2026-11-10"
    assert page.h1 == "Product review — 2026-11-10"
    expected = read_transcript(DATA_DIR / "2026-11-10-product-review.txt").utterances
    assert len(expected) == 9
    times = [
        "00:00:03",
        "00:00:15",
        "00:00:42",
        "00:00:55",
        "00:01:20",
        "00:01:38",
        "00:02:05",
        "00:02:30",
        "00:02:52",
    ]
    assert page.utterances == [
        (u.start_seconds, time, u.speaker, u.text) for u, time in zip(expected, times, strict=True)
    ]
    assert page.utterances[0][1:3] == ("00:00:03", "Lena")
    assert page.utterances[-1][1:3] == ("00:02:52", "Lena")
    assert escape("Let's review") in response.text


@pytest.mark.parametrize(
    "meeting_id",
    ["2026-11-03-weekly-sync", "2026-11-10-product-review", "2026-11-17-incident-retro"],
)
def test_meeting_page_shows_the_meeting_api_data(client, meeting_id):
    body = client.get(f"/api/meetings/{meeting_id}").json()

    page = parse(client.get(f"/meetings/{meeting_id}"))

    assert page.title == body["title"]
    assert page.utterances == [
        (u["start_seconds"], u["time"], u["speaker"], u["text"]) for u in body["utterances"]
    ]


@pytest.mark.parametrize(
    ("path_id", "needle"),
    [
        ("no-such-meeting", "no-such-meeting"),
        ("2026-11-03-weekly-sync.txt", "weekly-sync.txt"),
        ("%3Cscript%3Ealert(1)%3C%20script%3E", "alert(1)"),
    ],
    ids=["unknown", "file-name-with-suffix", "markup-id"],
)
def test_unknown_meeting_returns_html_404(client, path_id, needle):
    response = client.get(f"/meetings/{path_id}")

    assert response.status_code == 404
    assert response.headers["content-type"] == HTML
    assert parse(response).messages == [MEETING_NOT_FOUND]
    assert needle not in response.text


@pytest.mark.parametrize(
    "contents",
    [
        None,  # no index folder at all
        "{not json",
        '{"version": 1, "meetings": [{"meeting_id": "x"}]}',
        '{"version": 2, "meetings": [{"meeting_id": "x", "title": null}]}',
        "[]",
    ],
    ids=["missing", "not-json", "version-1", "row-without-utterances", "wrong-shape"],
)
def test_index_unavailable_returns_html_503(tmp_path, contents):
    index_dir = tmp_path / "index"
    if contents is not None:
        index_dir.mkdir()
        (index_dir / "index.json").write_text(contents, encoding="utf-8")

    response = TestClient(create_app(index_dir)).get("/meetings/x")

    assert response.status_code == 503
    assert response.headers["content-type"] == HTML
    assert parse(response).messages == [INDEX_UNAVAILABLE]
    assert escape(INDEX_UNAVAILABLE) in response.text
    assert "Errno" not in response.text
    assert "Traceback" not in response.text
    assert str(tmp_path) not in response.text


def test_transcript_markup_is_shown_as_text(tmp_path):
    """SRC-006: `<b>Eve</b>` is not a TXT speaker name, so the markup speaker now comes from a
    WebVTT voice tag (v.vtt). x.txt keeps the markup title and text. Both pages escape it."""
    folder = tmp_path / "t"
    folder.mkdir()
    write(
        folder / "x.txt",
        [
            "# <i>T</i> & co",
            "[00:00:01] Eve: <b>Eve</b> <script>alert(1)</script> & \"q\" 'a'",
        ],
    )
    write(
        folder / "v.vtt",
        [
            "WEBVTT",
            "",
            "00:00:01.000 --> 00:00:02.000",
            "<v &lt;b&gt;Eve&lt;/b&gt;>&lt;script&gt;alert(1)&lt;/script&gt; &amp; \"q\" 'a'",
        ],
    )
    client = client_for(folder, tmp_path)
    assert read_transcript(folder / "v.vtt").utterances[0].speaker == "<b>Eve</b>"

    for meeting_id in ("x", "v"):
        transcript = read_transcript(next(folder.glob(f"{meeting_id}.*")))
        speaker, text = transcript.utterances[0].speaker, transcript.utterances[0].text
        assert "<script>alert(1)</script>" in text

        response = client.get(f"/meetings/{meeting_id}")

        assert response.status_code == 200
        body = response.text
        assert "<script>alert(1)</script>" not in body
        assert "<b>" not in body
        assert "<i>" not in body
        assert escape(speaker) in body
        assert escape(text) in body
        page = parse(response)
        assert page.title == transcript.title
        assert page.h1 == transcript.title
        assert page.utterances == [(1, "00:00:01", speaker, text)]
        assert "b" not in page.tags
        assert "i" not in page.tags
        if meeting_id == "x":
            assert transcript.title == "<i>T</i> & co"
            assert body.count(escape(transcript.title)) == 2


def test_meeting_id_in_fallback_title_is_escaped(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    write(folder / "x<i>&y.txt", ["[00:00:01] Ann: No title line"])

    response = client_for(folder, tmp_path).get("/meetings/x%3Ci%3E%26y")

    assert response.status_code == 200
    page = parse(response)
    assert page.title == "x<i>&y"
    assert page.h1 == "x<i>&y"
    assert response.text.count(escape("x<i>&y")) >= 2
    assert "<i>" not in response.text


@pytest.mark.parametrize("meeting_id", ["2026-11-17-incident-retro", "n", "b"])
def test_title_falls_back_to_meeting_id(tmp_path, meeting_id):
    folder = tmp_path / "t"
    folder.mkdir()
    shutil.copy(DATA_DIR / "2026-11-17-incident-retro.vtt", folder)
    write(folder / "n.txt", ["[00:00:01] Ann: No title line"])
    write(folder / "b.txt", ["#", "[00:00:01] Bo: Bare title line"])
    source = next(folder.glob(f"{meeting_id}.*"))
    expected = read_transcript(source).utterances

    page = parse(client_for(folder, tmp_path).get(f"/meetings/{meeting_id}"))

    assert page.title == meeting_id
    assert page.h1 == meeting_id
    assert len(page.utterances) == len(expected)
    if meeting_id in ("n", "b"):
        assert len(page.utterances) == 1


def test_utterances_keep_transcript_order_not_time_order(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    write(
        folder / "m.txt",
        [
            "# T",
            "[00:00:30] A: third by clock",
            "[00:00:10] B: first by clock",
            "[00:00:20] C: second",
            "[01:02:05] E: past the hour",
        ],
    )
    (folder / "v.vtt").write_text(
        "WEBVTT\n\n"
        "00:00:30.000 --> 00:00:31.000\n<v A>late cue\n\n"
        "00:00:05.000 --> 00:00:06.000\n<v B>early cue\n",
        encoding="utf-8",
    )
    client = client_for(folder, tmp_path)

    assert parse(client.get("/meetings/m")).utterances == [
        (30, "00:00:30", "A", "third by clock"),
        (10, "00:00:10", "B", "first by clock"),
        (20, "00:00:20", "C", "second"),
        (3725, "01:02:05", "E", "past the hour"),
    ]
    assert parse(client.get("/meetings/v")).utterances == [
        (30, "00:00:30", "A", "late cue"),
        (5, "00:00:05", "B", "early cue"),
    ]


def test_same_second_utterances_stay_separate_in_file_order(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    write(
        folder / "s.txt",
        [
            "# S",
            "[00:00:10] A: first at ten",
            "[00:00:10] A: second at ten",
            "[00:00:10] B: third at ten",
        ],
    )

    page = parse(client_for(folder, tmp_path).get("/meetings/s"))

    assert page.utterances == [
        (10, "00:00:10", "A", "first at ten"),
        (10, "00:00:10", "A", "second at ten"),
        (10, "00:00:10", "B", "third at ten"),
    ]


def title_only_client(tmp_path: Path) -> TestClient:
    """SRC-009: mnv index refuses a title-only file, so the page still renders an index row
    without utterances, but that row is now built directly with build_index."""
    folder = tmp_path / "t"
    folder.mkdir()
    write(folder / "a.txt", ["# A", "[00:00:01] Ann: Hello"])
    write(folder / "e.txt", ["# Only title"])
    with pytest.raises(IndexBuildError, match=re.escape("cannot read e.txt: no utterances")):
        index_folder(folder, tmp_path / "refused")

    hello = [Utterance("Ann", 1, "Hello")]
    index = build_index(
        [("a.txt", chunk_utterances(hello, "a")), ("e.txt", [])],
        {"a.txt": "A", "e.txt": "Only title"},
        {"a.txt": hello},
    )
    save_index(index, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


def test_title_only_meeting_shows_no_lines(tmp_path):
    # SRC-009: the title-only meeting comes from build_index; see title_only_client.
    response = title_only_client(tmp_path).get("/meetings/e")

    assert response.status_code == 200
    page = parse(response)
    assert page.title == "Only title"
    assert page.h1 == "Only title"
    assert page.utterances == []
    assert "li" not in page.tags


def test_meeting_page_preserves_internal_whitespace(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    title = "Product  review"
    speaker = "Ann  Lee"
    text = "Keep  spaces\tand tabs."
    write(folder / "spacing.txt", [f"# {title}", f"[00:00:01] {speaker}: {text}"])

    response = client_for(folder, tmp_path).get("/meetings/spacing")
    page = parse(response)

    assert page.h1 == title
    assert page.utterances == [(1, "00:00:01", speaker, text)]
    assert "white-space: pre-wrap" in response.text


def test_long_meeting_is_shown_whole_on_one_page(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    lines = ["# Long"]
    for i in range(300):
        seconds = i * 7
        stamp = f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"
        text = "start " + "x" * 600 + " end" if i == 0 else f"line {i}"
        lines.append(f"[{stamp}] S{i % 3}: {text}")
    write(folder / "long.txt", lines)
    expected = read_transcript(folder / "long.txt").utterances

    response = client_for(folder, tmp_path).get("/meetings/long")
    page = parse(response)

    assert "overflow-wrap: anywhere" in response.text
    assert len(page.utterances) == 300
    assert [(s, speaker, text) for s, _, speaker, text in page.utterances] == [
        (u.start_seconds, u.speaker, u.text) for u in expected
    ]
    first_text = page.utterances[0][3]
    assert len(first_text) == 610
    assert first_text.endswith(" end")
    assert page.utterances[-1][1] == "00:34:53"


def test_meeting_page_loads_nothing_external(client):
    response = client.get("/meetings/2026-11-10-product-review")

    page = parse(response)
    for tag in ("link", "img", "iframe", "object", "embed", "video", "audio", "source"):
        assert tag not in page.tags
    assert not [
        attrs for tag, attrs in page.attrs_by_tag if tag == "script" and "src" in attrs
    ]
    for value in page.attr_values:
        assert "://" not in value
        assert not value.startswith("//")
    assert "url(" not in response.text
    assert "@import" not in response.text


def li_ids(page: MeetingPage) -> list[str | None]:
    """The id attribute of every utterance item, None when it has none."""
    return [attrs.get("id") for tag, attrs in page.attrs_by_tag if tag == "li"]


def test_first_utterance_of_each_second_gets_the_anchor(tmp_path):
    folder = tmp_path / "t"
    folder.mkdir()
    write(
        folder / "s.txt",
        [
            "# S",
            "[00:00:10] A: first at ten",
            "[00:00:10] A: second at ten",
            "[00:00:05] B: earlier by clock",
            "[00:00:10] B: ten again",
            "[00:00:20] C: twenty",
        ],
    )

    response = client_for(folder, tmp_path).get("/meetings/s")

    page = parse(response)
    assert li_ids(page) == ["t-10", None, "t-5", None, "t-20"]
    assert response.text.count('id="t-10"') == 1
    assert page.utterances == [
        (10, "00:00:10", "A", "first at ten"),
        (10, "00:00:10", "A", "second at ten"),
        (5, "00:00:05", "B", "earlier by clock"),
        (10, "00:00:10", "B", "ten again"),
        (20, "00:00:20", "C", "twenty"),
    ]


@pytest.mark.parametrize(
    "meeting_id",
    ["2026-11-03-weekly-sync", "2026-11-10-product-review", "2026-11-17-incident-retro"],
)
def test_sample_meetings_have_one_anchor_per_distinct_second(client, meeting_id):
    page = parse(client.get(f"/meetings/{meeting_id}"))

    seconds = [attrs["data-seconds"] for tag, attrs in page.attrs_by_tag if tag == "li"]
    assert len(set(seconds)) == len(seconds)
    ids = li_ids(page)
    assert ids == [f"t-{value}" for value in seconds]
    assert len(set(ids)) == len(ids)


def test_target_line_is_highlighted_and_kept_clear_of_the_top_edge(client):
    response = client.get("/meetings/2026-11-10-product-review")

    body = response.text
    start = body.index("li.utterance:target {")
    target_rule = body[start : body.index("}", start)]
    assert "background:" in target_rule
    assert "outline:" in target_rule
    start = body.index("li.utterance {")
    line_rule = body[start : body.index("}", start)]
    assert "scroll-margin-top: 1rem" in line_rule
    assert "script" not in parse(response).tags


def test_single_utterance_and_title_only_meetings(tmp_path):
    # SRC-009: the title-only meeting comes from build_index; see title_only_client.
    client = title_only_client(tmp_path)

    assert li_ids(parse(client.get("/meetings/a"))) == ["t-1"]
    empty = client.get("/meetings/e")
    assert empty.status_code == 200
    assert "li" not in parse(empty).tags
    assert 'id="t-' not in empty.text


class UtteranceItems(HTMLParser):
    """Collect each utterance item as (id, data-seconds, time, speaker, text); absent is None."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.items: list[dict] = []
        self._field: str | None = None

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        classes = (attr_map.get("class") or "").split()
        if tag == "li" and "utterance" in classes:
            self.items.append({"id": attr_map.get("id"), "seconds": attr_map.get("data-seconds")})
        elif tag == "span" and self.items:
            self._field = next((c for c in ("time", "speaker", "text") if c in classes), None)
            if self._field is not None:
                self.items[-1][self._field] = ""

    def handle_endtag(self, tag):
        if tag == "span":
            self._field = None

    def handle_data(self, data):
        if self._field is not None:
            self.items[-1][self._field] += data


def test_untimed_utterances_have_no_anchor_and_show_unknown_and_dashes(tmp_path):
    """ING-002: an untimed item gets no id and no data-seconds; it shows --:--:-- and Unknown.

    Timed items keep the WEB-003 rule: only the first utterance of each second has the id.
    """
    utterances = [
        Utterance("Anna", 5, "first"),
        Utterance(None, None, "second"),
        Utterance("Omar", None, "third"),
        Utterance("Bo", 5, "fourth"),
    ]
    index = build_index(
        [("mixed.txt", chunk_utterances(utterances, "mixed"))],
        {"mixed.txt": "Mixed"},
        {"mixed.txt": utterances},
    )
    save_index(index, tmp_path / "index")
    client = TestClient(create_app(tmp_path / "index"), raise_server_exceptions=False)

    response = client.get("/meetings/mixed")

    assert response.status_code == 200
    page = UtteranceItems()
    page.feed(response.text)
    page.close()
    assert page.items == [
        {"id": "t-5", "seconds": "5", "time": "00:00:05", "speaker": "Anna", "text": "first"},
        {"id": None, "seconds": None, "time": "--:--:--", "speaker": "Unknown", "text": "second"},
        {"id": None, "seconds": None, "time": "--:--:--", "speaker": "Omar", "text": "third"},
        {"id": None, "seconds": "5", "time": "00:00:05", "speaker": "Bo", "text": "fourth"},
    ]
    assert response.text.count('id="t-') == 1
    assert "00:00:00" not in response.text


def test_real_reader_nulls_show_unknown_and_dashes_on_the_pages(tmp_path):
    """ING-002: real reader output with no speaker or time shows Unknown and --:--:--, and an
    untimed line gets no anchor on the meeting page and no #t- fragment in the result link."""
    folder = tmp_path / "t"
    folder.mkdir()
    (folder / "retro.vtt").write_text(
        "WEBVTT\n\n00:00:05.000 --> 00:00:06.000\nJust text\n", encoding="utf-8"
    )
    write(
        folder / "notes.txt",
        ["The budget review moved to Friday.", "", "We agreed to ship the dashboard next sprint."],
    )
    client = client_for(folder, tmp_path)

    meeting = client.get("/meetings/notes")
    assert meeting.status_code == 200
    assert "--:--:--" in meeting.text
    assert "Unknown" in meeting.text
    assert 'id="t-' not in meeting.text
    page = UtteranceItems()
    page.feed(meeting.text)
    page.close()
    assert page.items == [
        {
            "id": None,
            "seconds": None,
            "time": "--:--:--",
            "speaker": "Unknown",
            "text": "The budget review moved to Friday.",
        },
        {
            "id": None,
            "seconds": None,
            "time": "--:--:--",
            "speaker": "Unknown",
            "text": "We agreed to ship the dashboard next sprint.",
        },
    ]

    search = client.get("/", params={"q": "budget"})
    assert search.status_code == 200
    assert 'href="/meetings/notes"' in search.text
    assert "#t-" not in search.text
    assert "--:--:--" in search.text
    assert "Unknown" in search.text

    cue = client.get("/", params={"q": "just text"})
    assert 'href="/meetings/retro#t-5"' in cue.text
    assert "00:00:05" in cue.text
    assert "Unknown" in cue.text
