"""`mnv sync` over Google Drive sources through fake Google modules (SRC-001, SRC-004).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md

No test imports a real Google module or opens a socket: the fixture puts fake
`google*` and `googleapiclient*` modules into sys.modules, and every Drive test
also runs under the `offline_network` guard.
"""

import sqlite3
import sys
import types
from pathlib import Path

import pytest

from mnv.cli import main

SCOPE = "https://www.googleapis.com/auth/drive.readonly"
FOLDER = "application/vnd.google-apps.folder"
DOC = "application/vnd.google-apps.document"
DRIVE_CONFIG = (
    "sources:\n"
    "  drive:\n"
    "    type: gdrive\n"
    "    folder_ids: [root1]\n"
    "    credentials_env: TEST_DRIVE_KEY\n"
)
GOOGLE_MODULES = (
    "google",
    "google.oauth2",
    "google.oauth2.service_account",
    "google.oauth2.credentials",
    "google.auth",
    "google.auth.exceptions",
    "googleapiclient",
    "googleapiclient.discovery",
    "googleapiclient.errors",
)
# The keyword sets of the 2.204.1 discovery document; the real client raises
# TypeError for any other keyword (googleapiclient/discovery.py).
_ALLOWED = {
    "list": {
        "corpora", "driveId", "includeItemsFromAllDrives", "orderBy", "pageSize",
        "pageToken", "q", "spaces", "supportsAllDrives", "fields",
    },
    "get_media": {"fileId", "supportsAllDrives", "acknowledgeAbuse", "fields"},
    "export_media": {"fileId", "mimeType", "fields"},
}


class _Request:
    def __init__(self, value):
        self._value = value

    def execute(self):
        if isinstance(self._value, Exception):
            raise self._value
        return self._value


class FakeFiles:
    def __init__(self, state):
        self.state = state

    def _call(self, method, kwargs, value):
        extra = set(kwargs) - _ALLOWED[method]
        if extra:
            raise TypeError(f"Got an unexpected keyword argument {min(extra)}")
        self.state.calls.append((method, kwargs))
        return _Request(value)

    def list(self, **kwargs):
        parent = kwargs["q"].split("'")[1]
        pages = self.state.tree.get(parent, [{"files": []}])
        index = int(kwargs.get("pageToken") or 0)
        page = pages[index]
        if not isinstance(page, Exception) and index + 1 < len(pages):
            page = {**page, "nextPageToken": str(index + 1)}
        return self._call("list", kwargs, page)

    def get_media(self, **kwargs):
        return self._call("get_media", kwargs, self.state.blobs[kwargs["fileId"]])

    def export_media(self, **kwargs):
        return self._call("export_media", kwargs, self.state.blobs[kwargs["fileId"]])


@pytest.fixture
def fake_drive(monkeypatch, tmp_path, offline_network):
    """Fake Google client modules; the test fills `tree` (pages per folder id) and `blobs`."""
    state = types.SimpleNamespace(tree={}, blobs={}, calls=[], scopes=[])

    def module(name, **attrs):
        mod = types.ModuleType(name)
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, mod)
        return mod

    class Credentials:
        @classmethod
        def from_service_account_file(cls, filename, **kwargs):
            state.scopes.append(tuple(kwargs["scopes"]))
            return cls()

        @classmethod
        def from_authorized_user_file(cls, filename, scopes=None):
            state.scopes.append(tuple(scopes))
            return cls()

    class GoogleAuthError(Exception):
        pass

    class HttpError(Exception):
        pass

    service = types.SimpleNamespace(files=lambda: FakeFiles(state))
    service_account = module("google.oauth2.service_account", Credentials=Credentials)
    user_credentials = module("google.oauth2.credentials", Credentials=Credentials)
    oauth2 = module("google.oauth2", service_account=service_account, credentials=user_credentials)
    exceptions = module("google.auth.exceptions", GoogleAuthError=GoogleAuthError)
    auth = module("google.auth", exceptions=exceptions)
    module("google", oauth2=oauth2, auth=auth)
    discovery = module("googleapiclient.discovery", build=lambda *args, **kwargs: service)
    errors = module("googleapiclient.errors", HttpError=HttpError)
    module("googleapiclient", discovery=discovery, errors=errors)
    state.HttpError = HttpError

    key = tmp_path / "key.json"
    key.write_text('{"type": "service_account"}', encoding="utf-8")
    state.key = key
    monkeypatch.setenv("TEST_DRIVE_KEY", str(key))
    monkeypatch.chdir(tmp_path)
    (tmp_path / "mnv.yaml").write_text(DRIVE_CONFIG, encoding="utf-8")
    return state


def _file(file_id: str, name: str, mime: str = "text/vtt") -> dict:
    return {
        "id": file_id,
        "name": name,
        "mimeType": mime,
        "modifiedTime": "2026-12-01T10:00:00.000Z",
        "createdTime": "2026-11-30T09:00:00.000Z",
        "size": "12",
    }


def _sync(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(["sync", *args])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _rows(tmp_path: Path) -> list[sqlite3.Row]:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        conn.row_factory = sqlite3.Row
        return conn.execute("SELECT * FROM files ORDER BY source, source_file_id").fetchall()
    finally:
        conn.close()


def _meeting_tree(state) -> None:
    """root1: the folder Meetings (sub1, holding a Doc) and call.vtt."""
    state.tree["root1"] = [{"files": [_file("sub1", "Meetings", FOLDER), _file("v1", "call.vtt")]}]
    state.tree["sub1"] = [{"files": [_file("d1", "Q3 plan v2.1", DOC)]}]
    state.blobs["d1"] = b"\xef\xbb\xbfAnna: plan for Q3\r\n"
    state.blobs["v1"] = b"WEBVTT\n\n00:01.000 --> 00:02.000\n<v Anna>hi\n"


def test_drive_source_exports_doc_and_downloads_vtt(fake_drive, tmp_path, capsys):
    _meeting_tree(fake_drive)

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == [
        "new\tdrive\tMeetings/Q3 plan v2.1\tq3-plan-v2-1",
        "new\tdrive\tcall.vtt\tcall",
    ]
    assert fake_drive.scopes == [(SCOPE,)]
    lists = [kwargs for method, kwargs in fake_drive.calls if method == "list"]
    assert {kwargs["q"].split("'")[1] for kwargs in lists} == {"root1", "sub1"}
    for kwargs in lists:
        assert kwargs["supportsAllDrives"] is True
        assert kwargs["includeItemsFromAllDrives"] is True
        assert "corpora" not in kwargs
    assert ("export_media", {"fileId": "d1", "mimeType": "text/plain"}) in fake_drive.calls
    media = [kwargs for method, kwargs in fake_drive.calls if method == "get_media"]
    assert [kwargs["fileId"] for kwargs in media] == ["v1"]

    rows = {row["source_file_id"]: row for row in _rows(tmp_path)}
    assert set(rows) == {"d1", "v1"}
    assert rows["d1"]["name"] == "Q3 plan v2.1"
    assert rows["d1"]["meeting_id"] == "q3-plan-v2-1"
    assert rows["d1"]["cache_path"].endswith(".txt")
    assert rows["v1"]["cache_path"].endswith(".vtt")
    assert rows["v1"]["modified_time"] == "2026-12-01T10:00:00.000Z"
    assert rows["v1"]["created_time"] == "2026-11-30T09:00:00.000Z"
    for file_id, row in rows.items():
        assert row["source"] == "drive"
        assert row["origin"] == "sync"
        assert (tmp_path / ".mnv" / row["cache_path"]).read_bytes() == fake_drive.blobs[file_id]
