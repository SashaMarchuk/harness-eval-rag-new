"""Tests for WEB-001: the search page.

The requirement text lives in openspec/changes/add-web-ui/specs/web/spec.md.
"""

from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mnv.api import create_app
from mnv.index import index_folder

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
FIELDS = ("title", "speaker", "time", "snippet")


class PageParser(HTMLParser):
    """Collect what a browser shows: forms, inputs, buttons, results and messages."""

    def __init__(self) -> None:
        super().__init__()
        self.tags: Counter[str] = Counter()
        self.forms: list[dict] = []
        self.inputs: list[dict] = []
        self.buttons: list[dict] = []
        self.results: list[dict] = []
        self.messages: list[str] = []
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
        for field in FIELDS:
            if field in classes and self.results:
                self._open_tag, self._open_field = tag, field
                self.results[-1][field] = ""
        if "message" in classes:
            self._open_tag, self._open_field = tag, "message"
            self.messages.append("")

    def handle_endtag(self, tag):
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
    index_folder(DATA_DIR, tmp_path / "index")
    return TestClient(create_app(tmp_path / "index"))


def test_root_shows_search_form(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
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


def test_scenario_status_page_lists_incident_retro(client):
    response = client.get("/", params={"q": "status page"})

    assert response.status_code == 200
    results = parse_page(response.text).results
    assert results[0]["title"] == "2026-11-17-incident-retro"
    assert results[0]["speaker"] == "Priya"
    assert results[0]["time"] == "00:00:04"
    assert results[0]["snippet"] != ""
    api_items = client.get("/api/search", params={"q": "status page"}).json()
    assert len(results) == 2
    assert results == [{field: item[field] for field in FIELDS} for item in api_items]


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
