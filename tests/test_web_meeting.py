"""Tests for WEB-002: the meeting page at /meetings/<id>.

The requirement text lives in openspec/changes/add-web-ui/specs/web/spec.md.
"""

from collections import Counter
from html import escape
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import INDEX_UNAVAILABLE, MEETING_NOT_FOUND, create_app
from mnv.index import index_folder
from mnv.ingest import read_transcript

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
