"""Tests for WEB-001 (the search page) and WEB-003 (a result links to its meeting line).

The requirement text lives in openspec/specs/web/spec.md.
"""

from collections import Counter
from contextlib import closing
from html import escape
from html.parser import HTMLParser
from pathlib import Path

import duckdb
import httpx
import pytest
from fastapi.testclient import TestClient
from test_api import empty_client, find_citations, write_damaged_index

from mnv.api import INDEX_UNAVAILABLE, create_app
from mnv.store import STORE_FILE, ingest

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FIELDS = ("title", "speaker", "time", "snippet")


class PageParser(HTMLParser):
    """Collect what a browser shows: forms, inputs, buttons, results, links and messages."""

    def __init__(self) -> None:
        super().__init__()
        self.tags: Counter[str] = Counter()
        self.forms: list[dict] = []
        self.inputs: list[dict] = []
        self.buttons: list[dict] = []
        self.results: list[dict] = []
        self.links: list[tuple[int | None, dict]] = []
        self.messages: list[str] = []
        self._open_result: int | None = None
        self._open_tag: str | None = None
        self._open_field: str | None = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.tags[tag] += 1
        if tag == "form":
            self.forms.append(attributes)
        elif tag == "input":
            self.inputs.append(attributes)
        elif tag == "button":
            self.buttons.append(attributes)
        classes = (attributes.get("class") or "").split()
        if tag == "li" and "result" in classes:
            self.results.append({})
            self._open_result = len(self.results) - 1
        if tag == "a":
            self.links.append((self._open_result, attributes))
        for field in FIELDS:
            if field in classes and self.results:
                self._open_tag, self._open_field = tag, field
                self.results[-1][field] = ""
        if "message" in classes:
            self._open_tag, self._open_field = tag, "message"
            self.messages.append("")

    def handle_endtag(self, tag):
        if tag == "li":
            self._open_result = None
        if tag == self._open_tag:
            self._open_tag = self._open_field = None

    def handle_data(self, data):
        if self._open_field == "message":
            self.messages[-1] += data
        elif self._open_field is not None:
            self.results[-1][self._open_field] += data


def parse_page(body: str) -> PageParser:
    parser = PageParser()
    parser.feed(body)
    parser.close()
    return parser


@pytest.fixture
def client(tmp_path):
    ingest(DATA_DIR, tmp_path / "index", "hash")
    return TestClient(create_app(tmp_path / "index"))


def test_root_shows_search_form(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    assert '<meta name="viewport" content="width=device-width, initial-scale=1">' in response.text
    page = parse_page(response.text)
    assert len(page.forms) == 1
    assert page.forms[0]["method"] == "get"
    assert page.forms[0]["action"] == "/"
    search_inputs = [item for item in page.inputs if item.get("type") == "search"]
    assert len(search_inputs) == 1
    assert search_inputs[0]["name"] == "q"
    assert search_inputs[0].get("value") == ""
    assert any(button.get("type") == "submit" for button in page.buttons)
    assert page.results == []
    assert page.messages == []


def test_scenario_status_page_lists_incident_retro(client, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    response = client.get("/", params={"q": "status page"})

    assert response.status_code == 200
    results = parse_page(response.text).results
    assert results[0]["title"] == "2026-11-17-incident-retro"
    assert results[0]["speaker"] == "Priya"
    assert results[0]["time"] == "00:00:04"
    assert results[0]["snippet"] != ""
    api_items = client.get("/api/search", params={"q": "status page"}).json()
    assert len(results) == 3
    assert results == [{field: item[field] for field in FIELDS} for item in api_items]
    assert [(item["meeting_id"], item["time"]) for item in api_items] == find_citations(
        "status page", capsys
    )


def test_form_submission_end_to_end(client):
    page = parse_page(client.get("/").text)
    assert len(page.forms) == 1
    form = page.forms[0]
    assert form["method"].lower() == "get"
    text_inputs = [item for item in page.inputs if item.get("type") in ("search", "text")]
    assert len(text_inputs) == 1
    assert any(button.get("type") == "submit" for button in page.buttons)

    response = client.get(form["action"], params={text_inputs[0]["name"]: "status page"})

    assert response.status_code == 200
    first = parse_page(response.text).results[0]
    assert first["title"] == "2026-11-17-incident-retro"
    assert first["speaker"] == "Priya"
    assert first["time"] == "00:00:04"


@pytest.fixture
def many_client(tmp_path):
    source = tmp_path / "in"
    source.mkdir()
    for i in range(25):
        (source / f"m{i:02}.txt").write_text(
            f"# Many\n[00:{i // 6:02}:{i % 6 * 10:02}] Ann: alpha\n"
        )
    ingest(source, tmp_path / "index", "hash")
    return TestClient(create_app(tmp_path / "index"))


def test_each_result_shows_title_speaker_time_snippet(client):
    response = client.get("/", params={"q": "charged twice"})

    assert response.status_code == 200
    assert parse_page(response.text).results == [
        {
            "title": "Weekly sync \u2014 2026-11-03",
            "speaker": "Anna",
            "time": "00:00:05",
            "snippet": "Anna: Morning everyone. Three items today: the onboarding flow, the billing bug"
            " and the Q4 hiring plan. Marco: On onboarding, the new welcome email went out...",
        },
        {
            "title": "Product review — 2026-11-10",
            "speaker": "Lena",
            "time": "00:00:03",
            "snippet": "Lena: Let's review the search feature demo. Tom, go ahead. Tom: Search now covers"
            " tickets and docs. Median latency is 180 milliseconds. Lena: What about...",
        },
        {
            "title": "2026-11-17-incident-retro",
            "speaker": "Priya",
            "time": "00:00:04",
            "snippet": "Priya: This is the retro for the outage on November 15th. The API was down for"
            " 47 minutes. Omar: The database ran out of connections. A new batch job opened...",
        },
    ]


def test_at_most_five_results(many_client):
    response = many_client.get("/", params={"q": "alpha"})

    assert response.status_code == 200
    results = parse_page(response.text).results
    assert [result["time"] for result in results] == [
        "00:00:00",
        "00:00:10",
        "00:00:20",
        "00:00:30",
        "00:00:40",
    ]


@pytest.mark.parametrize("q", ["zzzznomatch", "!!!"], ids=["unknown_word", "punctuation_only"])
def test_no_match_shows_message(tmp_path, q):
    client = empty_client(tmp_path / "index")
    response = client.get("/", params={"q": q})

    assert response.status_code == 200
    page = parse_page(response.text)
    assert page.results == []
    assert page.messages == ["No matches found."]
    assert page.inputs[0]["value"] == q


def test_transcript_text_is_escaped(tmp_path):
    """SRC-006: `<b>Ann</b> & Co` is not a TXT speaker name, so the HTML-looking speaker now
    comes from a WebVTT voice tag (v.vtt). x.txt keeps the HTML-looking title and text."""
    source = tmp_path / "in"
    source.mkdir()
    (source / "x.txt").write_text(
        '# <script>alert(1)</script> & "T"\n'
        '[00:00:01] Ann: zebra <img src=x onerror=alert(1)> "quoted" & more\n',
        encoding="utf-8",
    )
    (source / "v.vtt").write_text(
        "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n"
        '<v &lt;b&gt;Ann&lt;/b&gt; &amp; Co>zebra &lt;img src=x onerror=alert(1)&gt; "quoted" '
        "&amp; more\n",
        encoding="utf-8",
    )
    ingest(source, tmp_path / "index", "hash")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/", params={"q": "zebra"})

    assert response.status_code == 200
    body = response.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt; &amp; &quot;T&quot;" in body
    assert "&lt;b&gt;Ann&lt;/b&gt; &amp; Co" in body
    assert "zebra &lt;img src=x onerror=alert(1)&gt; &quot;quoted&quot; &amp; more" in body
    assert "<script>alert(1)</script>" not in body
    assert "<b>Ann</b>" not in body
    assert "<img" not in body
    page = parse_page(body)
    assert page.tags["script"] == 0
    assert page.tags["img"] == 0
    assert page.tags["b"] == 0
    assert sorted(page.results, key=lambda result: result["title"]) == [
        {
            "title": '<script>alert(1)</script> & "T"',
            "speaker": "Ann",
            "time": "00:00:01",
            "snippet": 'Ann: zebra <img src=x onerror=alert(1)> "quoted" & more',
        },
        {
            "title": "v",
            "speaker": "<b>Ann</b> & Co",
            "time": "00:00:01",
            "snippet": '<b>Ann</b> & Co: zebra <img src=x onerror=alert(1)> "quoted" & more',
        },
    ]


@pytest.mark.parametrize(
    ("q", "raw_value"),
    [
        ("status page", 'value="status page"'),
        (
            '"><script>alert(1)</script>',
            'value="&quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt;"',
        ),
    ],
    ids=["plain_words", "attribute_breakout"],
)
def test_query_is_echoed_into_input(client, q, raw_value):
    response = client.get("/", params={"q": q})

    assert response.status_code == 200
    assert raw_value in response.text
    page = parse_page(response.text)
    assert page.inputs[0]["value"] == q
    assert page.tags["script"] == 0


def test_root_and_no_match_pages_have_no_links_and_each_result_has_one(client, tmp_path):
    empty = empty_client(tmp_path / "empty")
    for params in ({}, {"q": "zzzznomatch"}):
        response = empty.get("/", params=params)
        assert parse_page(response.text).tags["a"] == 0
        assert "<a " not in response.text

    found = client.get("/", params={"q": "status page"})
    page = parse_page(found.text)

    assert [owner for owner, _ in page.links] == [0, 1, 2]
    assert [attributes["href"] for _, attributes in page.links] == [
        "/meetings/2026-11-17-incident-retro#t-4",
        "/meetings/2026-11-10-product-review#t-3",
        "/meetings/2026-11-03-weekly-sync#t-5",
    ]
    api_items = client.get("/api/search", params={"q": "status page"}).json()
    assert [(item["meeting_id"], item["start_seconds"]) for item in api_items] == [
        ("2026-11-17-incident-retro", 4),
        ("2026-11-10-product-review", 3),
        ("2026-11-03-weekly-sync", 5),
    ]
    assert found.text.count("<a ") == 3


def test_result_link_opens_the_cited_line_of_its_meeting(client):
    found = client.get("/", params={"q": "status page"})
    href = parse_page(found.text).links[0][1]["href"]
    path, fragment = href.split("#", 1)

    assert path == "/meetings/2026-11-17-incident-retro"
    assert fragment == "t-4"
    response = client.get(path)

    assert response.status_code == 200
    body = response.text
    assert (
        '<li class="utterance" id="t-4" data-seconds="4">'
        '<span class="time">00:00:04</span> <span class="speaker">Priya</span>'
    ) in body
    assert body.count('id="t-4"') == 1
    start = body.index("li.utterance:target {")
    rule = body[start : body.index("}", start)]
    assert "background:" in rule
    assert "outline:" in rule


def test_scenario_result_opens_weekly_sync_at_00_01_02(tmp_path):
    sentence = "Any complaints about the verification link?"
    source = (DATA_DIR / "2026-11-03-weekly-sync.txt").read_text(encoding="utf-8")
    assert source.count(sentence) == 1
    folder = tmp_path / "in"
    folder.mkdir()
    (folder / "2026-11-03-weekly-sync.txt").write_text(
        source.replace(sentence, sentence + " filler" * 140), encoding="utf-8"
    )
    ingest(folder, tmp_path / "index", "hash")
    client = TestClient(create_app(tmp_path / "index"))

    results = client.get("/api/search", params={"q": "expired"}).json()
    assert len(results) == 2
    assert results[0]["meeting_id"] == "2026-11-03-weekly-sync"
    assert results[0]["start_seconds"] == 62
    assert results[0]["time"] == "00:01:02"
    assert results[0]["speaker"] == "Marco"

    page = parse_page(client.get("/", params={"q": "expired"}).text)
    assert [attributes["href"] for _, attributes in page.links] == [
        "/meetings/2026-11-03-weekly-sync#t-62",
        "/meetings/2026-11-03-weekly-sync#t-5",
    ]
    path = page.links[0][1]["href"].split("#", 1)[0]
    response = client.get(path)

    assert response.status_code == 200
    body = response.text
    assert "<h1>Weekly sync \u2014 2026-11-03</h1>" in body
    assert (
        '<li class="utterance" id="t-62" data-seconds="62">'
        '<span class="time">00:01:02</span> <span class="speaker">Marco</span> '
        '<span class="text">Two users said the link expired too fast.'
    ) in body
    assert body.count('id="t-62"') == 1


def test_two_results_of_one_meeting_land_on_their_own_lines(tmp_path):
    source = tmp_path / "2026-11-03-weekly-sync.txt"
    source.write_text(
        "[00:00:05] Anna: verification link " + "review " * 150 + "\n"
        "[00:03:01] Anna: verification link " + "review " * 150
    )
    ingest(source, tmp_path / "index", "hash")
    client = TestClient(create_app(tmp_path / "index"))
    results = client.get("/api/search", params={"q": "verification link"}).json()
    assert [item["meeting_id"] for item in results] == ["2026-11-03-weekly-sync"] * 2
    assert [item["start_seconds"] for item in results] == [5, 181]

    page = parse_page(client.get("/", params={"q": "verification link"}).text)
    hrefs = [attributes["href"] for _, attributes in page.links]
    assert hrefs == [
        "/meetings/2026-11-03-weekly-sync#t-5",
        "/meetings/2026-11-03-weekly-sync#t-181",
    ]
    assert [owner for owner, _ in page.links] == [0, 1]
    assert len({href.split("#", 1)[1] for href in hrefs}) == 2
    first = client.get(hrefs[0].split("#", 1)[0])
    second = client.get(hrefs[1].split("#", 1)[0])

    assert first.status_code == 200
    assert second.status_code == 200
    assert (
        '<li class="utterance" id="t-5" data-seconds="5">'
        '<span class="time">00:00:05</span> <span class="speaker">Anna</span>'
    ) in first.text
    assert (
        '<li class="utterance" id="t-181" data-seconds="181">'
        '<span class="time">00:03:01</span> <span class="speaker">Anna</span>'
    ) in second.text
    assert first.text.count('id="t-5"') == 1
    assert second.text.count('id="t-181"') == 1


@pytest.mark.anyio
async def test_result_link_preserves_literal_percent_escape(tmp_path):
    (tmp_path / "demo%2e.txt").write_text("[00:00:01] Ann: zebra here\n", encoding="utf-8")
    ingest(tmp_path, tmp_path / "index", "hash")
    # Starlette's TestClient unquotes the already decoded URL path.
    transport = httpx.ASGITransport(app=create_app(tmp_path / "index"))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/", params={"q": "zebra"})
        href = parse_page(response.text).links[0][1]["href"]
        assert href == "/meetings/demo%252e#t-1"
        meeting = await client.get(href)
        assert meeting.status_code == 200
        assert 'id="t-1"' in meeting.text
        result = await client.get("/api/meetings/demo%252e")
        assert result.json()["meeting_id"] == "demo%2e"
        assert (await client.get("/meetings/%252e%252e")).status_code == 404


def test_result_link_quotes_and_escapes_the_meeting_id(tmp_path):
    source = tmp_path / "in"
    source.mkdir()
    (source / 'a b#c%d?e<i>&"y.txt').write_text("[00:00:01] Ann: zebra here\n", encoding="utf-8")
    ingest(source, tmp_path / "index", "hash")
    client = TestClient(create_app(tmp_path / "index"))
    expected = "/meetings/a%20b%23c%25d%3Fe%3Ci%3E%26%22y#t-1"

    response = client.get("/", params={"q": "zebra"})

    assert response.status_code == 200
    assert f'href="{expected}"' in response.text
    assert "<i>" not in response.text
    page = parse_page(response.text)
    assert page.links == [(0, {"href": expected})]
    href = page.links[0][1]["href"]
    assert href.startswith("/meetings/")
    assert "://" not in href
    meeting = client.get(href.split("#", 1)[0])
    assert meeting.status_code == 200
    assert 'id="t-1"' in meeting.text


@pytest.mark.parametrize(
    "params",
    [{}, {"q": ""}, {"q": "   "}, {"q": "\t\n "}],
    ids=["missing", "empty", "spaces", "tabs_newlines"],
)
def test_blank_query_shows_empty_page(tmp_path, params):
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/", params=params)

    assert response.status_code == 200
    assert response.text == client.get("/").text
    page = parse_page(response.text)
    assert page.inputs[0]["value"] == ""
    assert page.results == []
    assert page.messages == []
    assert not (tmp_path / "index").exists()


@pytest.mark.parametrize(
    "damage",
    [
        "missing_file",
        "index_path_is_a_folder",
        "not_database",
        "invalid_utf8",
        "json_null",
        "transcript_marker",
    ],
)
def test_unavailable_index_returns_503(tmp_path, damage):
    write_damaged_index(tmp_path / "index", damage)
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/", params={"q": "alpha"})

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("text/html")
    page = parse_page(response.text)
    assert page.messages == [INDEX_UNAVAILABLE]
    assert escape(INDEX_UNAVAILABLE) in response.text
    assert "<folder>" not in response.text
    assert len(page.forms) == 1
    assert page.inputs[0]["value"] == "alpha"
    assert page.results == []
    for forbidden in ("Errno", "SECRET", tmp_path.as_posix()):
        assert forbidden not in response.text


def test_untimed_hit_with_markup_speaker_is_escaped_and_links_without_fragment(tmp_path):
    """ING-002 with T-35-01: an untimed hit keeps its speaker escaped and has no #t- link."""
    source = tmp_path / "x y.txt"
    source.write_text("zebra")
    ingest(source, tmp_path / "index", "hash")
    with closing(duckdb.connect(str(tmp_path / "index" / STORE_FILE))) as conn:
        conn.execute("UPDATE windows SET speakers=['<b>Ann</b> & Co']")
    client = TestClient(create_app(tmp_path / "index"))

    response = client.get("/", params={"q": "zebra"})

    assert response.status_code == 200
    body = response.text
    assert '<span class="speaker">&lt;b&gt;Ann&lt;/b&gt; &amp; Co</span>' in body
    assert "<b>Ann</b>" not in body
    page = parse_page(body)
    assert page.results == [
        {"title": "x y", "speaker": "<b>Ann</b> & Co", "time": "--:--:--", "snippet": "zebra"}
    ]
    assert [attributes["href"] for _, attributes in page.links] == ["/meetings/x%20y"]
