"""`mnv sync` over Google Drive sources through fake Google modules (SRC-001, SRC-004).

Requirement text: openspec/changes/add-providers-and-readers/specs/sources/spec.md

No test imports a real Google module or opens a socket: the fixture puts fake
`google*` and `googleapiclient*` modules into sys.modules, and every Drive test
also runs under the `offline_network` guard.
"""

import errno
import sqlite3
import subprocess
import sys
import types
from contextlib import closing
from datetime import date
from pathlib import Path

import duckdb
import pytest

import mnv.build
import mnv.sources
from mnv.cli import main
from mnv.config import load_config
from mnv.manifest import open_manifest
from mnv.routing import route_manifest

SCOPE = "https://www.googleapis.com/auth/drive.readonly"
FORMATS = Path(__file__).resolve().parent / "fixtures" / "formats"
# Hand-written parse summaries (SRC-009), never computed by calling the reader.
# One `Name: text` line:
SPEAKER_ONE = "reader=speaker-lines utterances=1 appended=none no_speaker=0 no_time=1 timed=0/1"
# One WebVTT cue with a voice tag:
VTT_ANNA = "reader=webvtt utterances=1 appended=none no_speaker=0 no_time=0 timed=1/1"
# One WebVTT cue without a voice tag:
WEBVTT_ONE = "reader=webvtt utterances=1 appended=none no_speaker=1 no_time=0 timed=1/1"
CUE = b"WEBVTT\n\n00:01.000 --> 00:02.000\nhi\n"
FOLDER = "application/vnd.google-apps.folder"
DOC = "application/vnd.google-apps.document"
SHORTCUT = "application/vnd.google-apps.shortcut"
SHEET = "application/vnd.google-apps.spreadsheet"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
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
    "httplib2",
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
        self.uri = self
        self.http = types.SimpleNamespace(credentials=None)
        self.headers = {}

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
    state = types.SimpleNamespace(tree={}, blobs={}, calls=[], scopes=[], loaders=[])

    def module(name, **attrs):
        mod = types.ModuleType(name)
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, mod)
        return mod

    class Credentials:
        @classmethod
        def from_service_account_file(cls, filename, **kwargs):
            # Like google-auth, a key without its fields fails with the file name inside.
            if "broken" in Path(filename).read_text(encoding="utf-8"):
                raise ValueError(f"No key could be detected in {filename}")
            state.loaders.append("service_account")
            state.scopes.append(tuple(kwargs["scopes"]))
            return cls()

        @classmethod
        def from_authorized_user_file(cls, filename, scopes=None):
            state.loaders.append("authorized_user")
            state.scopes.append(tuple(scopes))
            return cls()

    class GoogleAuthError(Exception):
        pass

    class ApiClientError(Exception):
        pass

    class HttpError(ApiClientError):
        pass

    class HttpLib2Error(Exception):
        pass

    class ServerNotFoundError(HttpLib2Error):
        pass

    service = types.SimpleNamespace(files=lambda: FakeFiles(state))
    service_account = module("google.oauth2.service_account", Credentials=Credentials)
    user_credentials = module("google.oauth2.credentials", Credentials=Credentials)
    oauth2 = module("google.oauth2", service_account=service_account, credentials=user_credentials)
    exceptions = module("google.auth.exceptions", GoogleAuthError=GoogleAuthError)
    auth = module("google.auth", exceptions=exceptions)
    module("google", oauth2=oauth2, auth=auth)

    class Session:
        def __init__(self, credentials):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def get(self, request, *, stream, headers, timeout):
            assert stream
            data = request.execute()
            self.headers = state.response_headers
            self.iter_content = lambda chunk_size: (
                data[i:i + chunk_size] for i in range(0, len(data), chunk_size)
            )
            return self

        def raise_for_status(self):
            pass

    module("requests.exceptions", RequestException=OSError)
    module("google.auth.transport", requests=module("google.auth.transport.requests", AuthorizedSession=Session))
    discovery = module("googleapiclient.discovery", build=lambda *args, **kwargs: service)
    errors = module("googleapiclient.errors", Error=ApiClientError, HttpError=HttpError)
    module("googleapiclient", discovery=discovery, errors=errors)
    module("httplib2", HttpLib2Error=HttpLib2Error, ServerNotFoundError=ServerNotFoundError)
    state.response_headers = {}
    state.HttpError = HttpError
    state.ApiClientError = ApiClientError
    state.ServerNotFoundError = ServerNotFoundError
    state.discovery = discovery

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
        f"parsed\tdrive\tMeetings/Q3 plan v2.1\t{SPEAKER_ONE}",
        "new\tdrive\tcall.vtt\tcall",
        f"parsed\tdrive\tcall.vtt\t{VTT_ANNA}",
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


def _cache(tmp_path: Path, row: sqlite3.Row) -> Path:
    return tmp_path / ".mnv" / row["cache_path"]


def test_drive_rename_keeps_row_and_meeting_id(fake_drive, tmp_path, capsys):
    _meeting_tree(fake_drive)
    assert _sync(capsys)[0] == 0
    before = _rows(tmp_path)

    fake_drive.tree["root1"] = [
        {"files": [_file("sub1", "Meetings", FOLDER), _file("v1", "meeting.vtt")]}
    ]
    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == [
        "unchanged\tdrive\tMeetings/Q3 plan v2.1\tq3-plan-v2-1",
        f"parsed\tdrive\tMeetings/Q3 plan v2.1\t{SPEAKER_ONE}",
        "unchanged\tdrive\tmeeting.vtt\tcall",
        f"parsed\tdrive\tmeeting.vtt\t{VTT_ANNA}",
    ]
    rows = _rows(tmp_path)
    assert len(rows) == len(before) == 2
    renamed = {row["source_file_id"]: row for row in rows}["v1"]
    assert renamed["meeting_id"] == "call"
    assert renamed["name"] == "meeting.vtt"
    assert renamed["status"] == "unchanged"
    assert renamed["first_sync"] == before[1]["first_sync"]


def test_drive_rename_with_new_suffix_replaces_cache_copy(fake_drive, tmp_path, capsys):
    _meeting_tree(fake_drive)
    assert _sync(capsys)[0] == 0
    old_cache = _cache(tmp_path, {row["source_file_id"]: row for row in _rows(tmp_path)}["v1"])
    assert old_cache.suffix == ".vtt"

    fake_drive.tree["root1"] = [
        {"files": [_file("sub1", "Meetings", FOLDER), _file("v1", "call.srt", "application/x-subrip")]}
    ]
    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert "unchanged\tdrive\tcall.srt\tcall" in out
    row = {row["source_file_id"]: row for row in _rows(tmp_path)}["v1"]
    assert row["name"] == "call.srt"
    assert row["meeting_id"] == "call"
    assert row["cache_path"].endswith(".srt")
    assert not old_cache.exists()
    assert _cache(tmp_path, row).read_bytes() == fake_drive.blobs["v1"]



def test_drive_cache_write_failure_does_not_stop_the_others(
    fake_drive, tmp_path, monkeypatch, capsys
):
    _meeting_tree(fake_drive)
    real_write_cache = mnv.sources.write_cache

    def write_cache(path, data):
        if data == fake_drive.blobs["d1"]:
            raise OSError(errno.ENOSPC, "No space left on device")
        real_write_cache(path, data)

    monkeypatch.setattr(mnv.sources, "write_cache", write_cache)
    code, out, err = _sync(capsys)

    assert code == 1
    assert err == [
        "mnv: error: source drive: Meetings/Q3 plan v2.1: No space left on device. Check the source file and retry.",
    ]
    assert out == [
        "error\tdrive\tMeetings/Q3 plan v2.1\tNo space left on device",
        "new\tdrive\tcall.vtt\tcall",
        f"parsed\tdrive\tcall.vtt\t{VTT_ANNA}",
    ]
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["v1"]


def test_drive_stale_cache_delete_failure_keeps_the_committed_line(
    fake_drive, tmp_path, monkeypatch, capsys
):
    _meeting_tree(fake_drive)
    assert _sync(capsys)[0] == 0
    old_cache = _cache(tmp_path, {row["source_file_id"]: row for row in _rows(tmp_path)}["v1"])
    real_unlink = Path.unlink

    def unlink(self, missing_ok=False):
        if self.resolve() == old_cache.resolve():
            raise PermissionError(errno.EACCES, "Permission denied")
        real_unlink(self, missing_ok=missing_ok)

    monkeypatch.setattr(Path, "unlink", unlink)
    fake_drive.tree["root1"] = [
        {"files": [_file("sub1", "Meetings", FOLDER), _file("v1", "call.srt", "application/x-subrip")]}
    ]
    code, out, err = _sync(capsys)

    # The row is committed, so its line is printed; the old copy is only left behind.
    assert code == 0
    assert err == []
    assert "unchanged\tdrive\tcall.srt\tcall" in out
    row = {row["source_file_id"]: row for row in _rows(tmp_path)}["v1"]
    assert row["cache_path"].endswith(".srt")
    assert _cache(tmp_path, row).read_bytes() == fake_drive.blobs["v1"]


def test_drive_name_holding_a_slash_keeps_it_in_the_meeting_id(fake_drive, tmp_path, capsys):
    fake_drive.tree["root1"] = [
        {"files": [_file("v1", "2026/11 sync.vtt"), _file("v2", "2025/11 sync.vtt")]}
    ]
    fake_drive.blobs["v1"] = CUE
    fake_drive.blobs["v2"] = CUE

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == [
        "new\tdrive\t2025/11 sync.vtt\t2025-11-sync",
        f"parsed\tdrive\t2025/11 sync.vtt\t{WEBVTT_ONE}",
        "new\tdrive\t2026/11 sync.vtt\t2026-11-sync",
        f"parsed\tdrive\t2026/11 sync.vtt\t{WEBVTT_ONE}",
    ]
    assert all(row["cache_path"].endswith(".vtt") for row in _rows(tmp_path))

def test_drive_authorized_user_credentials_use_readonly_scope(fake_drive, tmp_path, capsys):
    fake_drive.key.write_text('{"type": "authorized_user"}', encoding="utf-8")
    _meeting_tree(fake_drive)

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert len(out) == 4
    assert fake_drive.loaders == ["authorized_user"]
    assert fake_drive.scopes == [(SCOPE,)]


def test_drive_skips_shortcuts_other_google_files_and_unaccepted_names(
    fake_drive, tmp_path, capsys
):
    fake_drive.tree["root1"] = [
        {
            "files": [
                _file("s1", "link.vtt", SHORTCUT),
                _file("g1", "Budget", SHEET),
                _file("p1", "notes.pdf", "application/pdf"),
                _file("d2", ".draft", DOC),
                _file("h1", ".hidden", FOLDER),
                _file("v1", "call.vtt"),
            ]
        }
    ]
    fake_drive.tree["h1"] = [{"files": [_file("v2", "secret.vtt")]}]
    for file_id in ("s1", "g1", "p1", "d2", "v1", "v2"):
        fake_drive.blobs[file_id] = b"Anna: hi\n"

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == [
        "skipped\tdrive\t.draft",
        "skipped\tdrive\t.hidden/",
        "skipped\tdrive\tBudget",
        "new\tdrive\tcall.vtt\tcall",
        f"parsed\tdrive\tcall.vtt\t{SPEAKER_ONE}",
        "skipped\tdrive\tlink.vtt",
        "skipped\tdrive\tnotes.pdf",
    ]
    fetched = [kwargs["fileId"] for method, kwargs in fake_drive.calls if method != "list"]
    assert fetched == ["v1"]
    listed = [kwargs["q"].split("'")[1] for method, kwargs in fake_drive.calls if method == "list"]
    assert listed == ["root1"]
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["v1"]


def test_drive_file_listed_twice_is_one_row(fake_drive, tmp_path, capsys):
    (tmp_path / "mnv.yaml").write_text(
        DRIVE_CONFIG.replace("[root1]", "[root1, root2]"), encoding="utf-8"
    )
    fake_drive.tree["root1"] = [{"files": [_file("v1", "call.vtt")]}]
    # root2 holds the same file and, through a second parent, root1 itself.
    fake_drive.tree["root2"] = [{"files": [_file("v1", "call.vtt"), _file("root1", "Again", FOLDER)]}]
    fake_drive.blobs["v1"] = CUE

    code, out, err = _sync(capsys)

    assert code == 0
    assert err == []
    assert out == ["new\tdrive\tcall.vtt\tcall", f"parsed\tdrive\tcall.vtt\t{WEBVTT_ONE}"]
    media = [kwargs["fileId"] for method, kwargs in fake_drive.calls if method == "get_media"]
    assert media == ["v1"]
    listed = [kwargs["q"].split("'")[1] for method, kwargs in fake_drive.calls if method == "list"]
    assert listed == ["root1", "root2"]
    assert len(_rows(tmp_path)) == 1


def test_drive_download_error_is_an_error_line(fake_drive, tmp_path, capsys):
    _meeting_tree(fake_drive)
    good = fake_drive.blobs["v1"]
    fake_drive.blobs["v1"] = fake_drive.HttpError("boom")

    code, out, err = _sync(capsys)

    assert code == 1
    assert err == [
        "mnv: error: source drive: call.vtt: boom. Check the source file and retry.",
    ]
    assert out == [
        "new\tdrive\tMeetings/Q3 plan v2.1\tq3-plan-v2-1",
        f"parsed\tdrive\tMeetings/Q3 plan v2.1\t{SPEAKER_ONE}",
        "error\tdrive\tcall.vtt\tboom",
    ]
    rows = _rows(tmp_path)
    assert [row["source_file_id"] for row in rows] == ["d1"]
    assert _cache(tmp_path, rows[0]).read_bytes() == fake_drive.blobs["d1"]

    # A synced file that fails later keeps its row and cache copy; it is not removed.
    fake_drive.blobs["v1"] = good
    assert _sync(capsys)[0] == 0
    fake_drive.blobs["v1"] = fake_drive.HttpError("boom")
    code, out, err = _sync(capsys)
    assert code == 1
    assert "error\tdrive\tcall.vtt\tboom" in out
    assert not any(line.startswith("removed") for line in out)
    row = {row["source_file_id"]: row for row in _rows(tmp_path)}["v1"]
    assert row["status"] == "error"
    assert _cache(tmp_path, row).read_bytes() == good


def test_drive_doc_named_like_a_docx_file_is_read_as_text(fake_drive, tmp_path, capsys):
    # A Doc converted from Word often keeps `.docx` in its title. Its export is plain
    # text, never a DOCX package, so the title must not choose the DOCX reader.
    fake_drive.tree["root1"] = [{"files": [_file("d9", "Plan.docx", DOC)]}]
    fake_drive.blobs["d9"] = b"\xef\xbb\xbfAnna: plan for Q3\r\n"

    result = _sync(capsys)

    assert result == (
        0,
        ["new\tdrive\tPlan.docx\tplan-docx", f"parsed\tdrive\tPlan.docx\t{SPEAKER_ONE}"],
        [],
    )
    assert ("export_media", {"fileId": "d9", "mimeType": "text/plain"}) in fake_drive.calls


def test_drive_docx_file_is_detected_by_its_name(fake_drive, tmp_path, capsys):
    # A Word file stored in Drive (not a Doc) passes its own name, so `.docx` picks
    # the DOCX reader (SRC-005). Summary hand-written from document.expected.json.
    fake_drive.tree["root1"] = [{"files": [_file("w1", "notes.docx", DOCX)]}]
    fake_drive.blobs["w1"] = (FORMATS / "document.docx").read_bytes()
    summary = "reader=docx utterances=2 appended=5,7 no_speaker=0 no_time=1 timed=1/2"

    result = _sync(capsys)

    assert result == (
        0,
        ["new\tdrive\tnotes.docx\tnotes", f"parsed\tdrive\tnotes.docx\t{summary}"],
        [],
    )
    media = [kwargs["fileId"] for method, kwargs in fake_drive.calls if method == "get_media"]
    assert media == ["w1"]


def test_drive_damaged_docx_file_is_an_error_line(fake_drive, tmp_path, capsys, eof_docx):
    # CR-01 (37-REVIEW): zipfile raises EOFError on these bytes. The Word file is one
    # error line and the other files of the folder still sync (SRC-003).
    _meeting_tree(fake_drive)
    fake_drive.tree["root1"][0]["files"].append(_file("w1", "bad.docx", DOCX))
    fake_drive.blobs["w1"] = eof_docx

    code, out, err = _sync(capsys)

    assert code == 1
    assert err == [
        "mnv: error: source drive: bad.docx: cannot read the file as DOCX. Check the source file and retry.",
    ]
    assert out == [
        "new\tdrive\tMeetings/Q3 plan v2.1\tq3-plan-v2-1",
        f"parsed\tdrive\tMeetings/Q3 plan v2.1\t{SPEAKER_ONE}",
        "error\tdrive\tbad.docx\tcannot read the file as DOCX",
        "new\tdrive\tcall.vtt\tcall",
        f"parsed\tdrive\tcall.vtt\t{VTT_ANNA}",
    ]
    assert [row["source_file_id"] for row in _rows(tmp_path)] == ["d1", "v1"]


def test_drive_file_without_utterances_is_an_error_line(fake_drive, tmp_path, capsys):
    _meeting_tree(fake_drive)
    good = fake_drive.blobs["v1"]
    fake_drive.blobs["v1"] = b"WEBVTT\n"

    code, out, err = _sync(capsys)

    # SRC-009: the file is named in an error line, never recorded as an empty meeting.
    assert code == 1
    assert err == [
        "mnv: error: source drive: call.vtt: transcript contains no utterances. Check the source file and retry.",
    ]
    assert out == [
        "new\tdrive\tMeetings/Q3 plan v2.1\tq3-plan-v2-1",
        f"parsed\tdrive\tMeetings/Q3 plan v2.1\t{SPEAKER_ONE}",
        "error\tdrive\tcall.vtt\ttranscript contains no utterances",
    ]
    rows = _rows(tmp_path)
    assert [row["source_file_id"] for row in rows] == ["d1"]
    # The new key gets no cache copy either: only the Doc's copy is there.
    assert list((tmp_path / ".mnv" / "cache" / "drive").iterdir()) == [_cache(tmp_path, rows[0])]

    fake_drive.blobs["v1"] = good
    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "unchanged\tdrive\tMeetings/Q3 plan v2.1\tq3-plan-v2-1",
        f"parsed\tdrive\tMeetings/Q3 plan v2.1\t{SPEAKER_ONE}",
        "new\tdrive\tcall.vtt\tcall",
        f"parsed\tdrive\tcall.vtt\t{VTT_ANNA}",
    ]
    before = {row["source_file_id"]: row for row in _rows(tmp_path)}["v1"]

    # A synced file that later has no utterances keeps its row; it is not removed.
    fake_drive.blobs["v1"] = b"WEBVTT\n"
    code, out, err = _sync(capsys)
    assert code == 1
    assert err == [
        "mnv: error: source drive: call.vtt: transcript contains no utterances. Check the source file and retry.",
    ]
    assert "error\tdrive\tcall.vtt\ttranscript contains no utterances" in out
    assert not any(line.startswith("removed") for line in out)
    row = {row["source_file_id"]: row for row in _rows(tmp_path)}["v1"]
    assert row["status"] == "error"
    assert row["meeting_id"] == "call"
    assert row["sha256"] == before["sha256"]
    assert row["cache_path"] == before["cache_path"]
    assert _cache(tmp_path, row).read_bytes() == good


def test_drive_source_format_chooses_the_reader(fake_drive, tmp_path, capsys):
    # The detected reader of teams.vtt is webvtt; the source format overrides it.
    (tmp_path / "mnv.yaml").write_text(DRIVE_CONFIG + "    format: paragraphs\n", encoding="utf-8")
    fake_drive.tree["root1"] = [{"files": [_file("t1", "teams.vtt")]}]
    fake_drive.blobs["t1"] = (FORMATS / "teams.vtt").read_bytes()
    summary = "reader=paragraphs utterances=8 appended=none no_speaker=8 no_time=8 timed=0/8"

    result = _sync(capsys)

    assert result == (
        0,
        ["new\tdrive\tteams.vtt\tteams", f"parsed\tdrive\tteams.vtt\t{summary}"],
        [],
    )
    assert [row["format"] for row in _rows(tmp_path)] == ["paragraphs"]


def test_drive_transport_errors_are_error_lines(fake_drive, tmp_path, capsys):
    """httplib2 and other client errors are not HttpError or OSError."""
    _meeting_tree(fake_drive)
    fake_drive.blobs["v1"] = fake_drive.ServerNotFoundError("Unable to find the server")
    fake_drive.blobs["d1"] = fake_drive.ApiClientError("unknown api")

    code, out, err = _sync(capsys)

    assert code == 1
    assert err == [
        "mnv: error: source drive: Meetings/Q3 plan v2.1: unknown api. Check the source file and retry.",
        "mnv: error: source drive: call.vtt: Unable to find the server. Check the source file and retry.",
    ]
    assert out == [
        "error\tdrive\tMeetings/Q3 plan v2.1\tunknown api",
        "error\tdrive\tcall.vtt\tUnable to find the server",
    ]

    fake_drive.tree["root1"] = [fake_drive.ServerNotFoundError("Unable to find the server")]
    code, out, err = _sync(capsys)

    assert code == 1
    assert out == []
    assert err == ["mnv: error: source drive: cannot list folder root1: Unable to find the server. Check the source settings and access."]


def test_drive_client_build_failure_is_one_error_line(fake_drive, tmp_path, capsys):
    def build(*args, **kwargs):
        raise fake_drive.ServerNotFoundError("Unable to find the server")

    fake_drive.discovery.build = build
    _meeting_tree(fake_drive)

    code, out, err = _sync(capsys)

    assert code == 1
    assert out == []
    assert err == ["mnv: error: source drive: cannot open the Drive client. Check the source settings and access."]

def test_drive_listing_failure_removes_nothing(fake_drive, tmp_path, capsys):
    _meeting_tree(fake_drive)
    assert _sync(capsys)[0] == 0
    doc_cache = _cache(tmp_path, _rows(tmp_path)[0])

    fake_drive.tree["sub1"] = [fake_drive.HttpError("boom")]
    code, out, err = _sync(capsys)

    assert code == 1
    assert out == ["unchanged\tdrive\tcall.vtt\tcall", f"parsed\tdrive\tcall.vtt\t{VTT_ANNA}"]
    assert err == ["mnv: error: source drive: cannot list folder sub1: boom. Check the source settings and access."]
    # The Doc was not listed this time: its row keeps the status of the last full sync.
    assert {row["source_file_id"]: row["status"] for row in _rows(tmp_path)} == {
        "d1": "new",
        "v1": "unchanged",
    }
    assert doc_cache.is_file()

    # A complete listing without the Doc does remove it, by its Drive name.
    fake_drive.tree["sub1"] = [{"files": []}]
    code, out, err = _sync(capsys)
    assert code == 0
    assert err == []
    assert out == [
        "unchanged\tdrive\tcall.vtt\tcall",
        f"parsed\tdrive\tcall.vtt\t{VTT_ANNA}",
        "removed\tdrive\tQ3 plan v2.1\tq3-plan-v2-1",
    ]
    assert not doc_cache.exists()


def test_drive_incomplete_search_removes_nothing(fake_drive, tmp_path, capsys):
    _meeting_tree(fake_drive)
    assert _sync(capsys)[0] == 0
    caches = [_cache(tmp_path, row) for row in _rows(tmp_path)]

    fake_drive.tree["root1"] = [{"files": [_file("v1", "call.vtt")], "incompleteSearch": True}]
    code, out, err = _sync(capsys)

    assert code == 1
    assert out == ["unchanged\tdrive\tcall.vtt\tcall", f"parsed\tdrive\tcall.vtt\t{VTT_ANNA}"]
    assert len(err) == 1
    assert err[0].startswith("mnv: error: source drive: ")
    # The Doc was not listed this time: its row keeps the status of the last full sync.
    assert {row["source_file_id"]: row["status"] for row in _rows(tmp_path)} == {
        "d1": "new",
        "v1": "unchanged",
    }
    assert all(cache.is_file() for cache in caches)


def test_drive_folder_id_outside_the_id_alphabet_is_never_queried(fake_drive, tmp_path, capsys):
    _meeting_tree(fake_drive)
    assert _sync(capsys)[0] == 0
    fake_drive.calls.clear()

    # An id from the API goes into the `q` string only when it is [A-Za-z0-9_-]+.
    fake_drive.tree["root1"] = [
        {"files": [_file("x' or 'y", "Meetings", FOLDER), _file("v1", "call.vtt")]}
    ]
    code, out, err = _sync(capsys)

    assert code == 1
    assert out == ["unchanged\tdrive\tcall.vtt\tcall", f"parsed\tdrive\tcall.vtt\t{VTT_ANNA}"]
    assert err == ["mnv: error: source drive: folder Meetings/ has an invalid id. Check the source settings and access."]
    listed = [kwargs["q"] for method, kwargs in fake_drive.calls if method == "list"]
    assert listed == ["'root1' in parents and trashed = false"]
    assert "removed" not in {row["status"] for row in _rows(tmp_path)}


def test_drive_without_extra_is_one_error_line(fake_drive, tmp_path, monkeypatch, capsys):
    for name in GOOGLE_MODULES:
        monkeypatch.setitem(sys.modules, name, None)
    (tmp_path / "mnv.yaml").write_text(
        DRIVE_CONFIG + "  team:\n    type: folder\n    path: notes\n", encoding="utf-8"
    )
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "a.txt").write_text("Anna: hi\n", encoding="utf-8")

    code, out, err = _sync(capsys)

    assert code == 1
    assert out == ["new\tteam\ta.txt\ta", f"parsed\tteam\ta.txt\t{SPEAKER_ONE}"]
    assert len(err) == 1
    assert err[0].startswith("mnv: error: source drive: ")
    assert "uv sync --extra gdrive" in err[0]
    assert fake_drive.calls == []


def test_drive_unset_credentials_variable_is_one_error_line(
    fake_drive, tmp_path, monkeypatch, capsys
):
    monkeypatch.delenv("TEST_DRIVE_KEY")
    _meeting_tree(fake_drive)

    code, out, err = _sync(capsys)

    assert code == 1
    assert out == []
    assert err == ["mnv: error: source drive: environment variable TEST_DRIVE_KEY is not set. Check the source settings and access."]
    assert fake_drive.scopes == []


@pytest.mark.parametrize(
    ("content", "message"),
    [
        ("{not json", "cannot read the credentials file"),
        ("[1]", "credentials type must be service_account or authorized_user"),
        ('{"type": "external_account"}', "credentials type must be service_account or authorized_user"),
        ('{"type": "service_account", "broken": true}', "cannot load the credentials"),
    ],
)
def test_drive_bad_credentials_file_never_prints_its_path(
    fake_drive, tmp_path, capsys, content, message
):
    fake_drive.key.write_text(content, encoding="utf-8")
    _meeting_tree(fake_drive)

    code, out, err = _sync(capsys)

    assert code == 1
    assert out == []
    assert err == [f"mnv: error: source drive: {message}. Check the source settings and access."]
    assert str(fake_drive.key) not in "\n".join(out + err)
    assert fake_drive.calls == []


def test_importing_cli_loads_no_google_module():
    code = (
        "import sys, mnv.cli\n"
        "roots = {'google', 'googleapiclient', 'httplib2'}\n"
        "print(sorted(name for name in sys.modules if name.split('.')[0] in roots))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "[]"


# Drive paths and `folder` rules (COL-001, D-07, resolution 6). Requirement text:
# openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md


def _build_config(tmp_path: Path, rule: str) -> None:
    """DRIVE_CONFIG's source, the collection eng and one routing rule."""
    text = DRIVE_CONFIG + "language: {mode: multilingual}\n" + f"collections:\n  eng: {{}}\nrouting:\n  rules:\n    - {rule}\n"
    (tmp_path / "mnv.yaml").write_text(text, encoding="utf-8")


def _build(capsys) -> tuple[int, list[str], list[str]]:
    code = main(["build"])
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _routing(tmp_path: Path) -> dict[str, tuple]:
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        rows = conn.execute("SELECT meeting_id, decision, collection, reason FROM routing")
        return {row[0]: row[1:] for row in rows.fetchall()}
    finally:
        conn.close()


def _stored(tmp_path: Path, query: str) -> list[tuple]:
    """Rows of the eng store, read and closed before the next `main` call."""
    path = tmp_path / "index" / "eng" / "layers.duckdb"
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return conn.execute(query).fetchall()


def _sync_ok(capsys) -> None:
    code, _, err = _sync(capsys)
    assert (code, err) == (0, [])


def _paths(tmp_path: Path) -> dict[str, tuple]:
    return {row["source_file_id"]: (row["status"], row["source_path"]) for row in _rows(tmp_path)}


def _p9_pair(drive, tmp_path, monkeypatch, title, mime, header=""):
    _build_config(tmp_path, "{source: drive, collection: eng}")
    subject = _file("a", title, mime)
    del subject["createdTime"]
    peer = _file("b", "2026-11-03 peer.txt", "text/plain")
    drive.tree["root1"] = [{"files": [subject, peer, _file("c", "other.txt", "text/plain")]}]
    words = [f"word{i}" for i in range(600)]
    copy = [f"changed{i}" if i % 10 == 0 else word for i, word in enumerate(words, 1)]
    for file_id, tokens in (("a", words), ("b", copy)):
        first = " ".join(tokens[:300])
        last = " ".join(tokens[300:])
        text = f"[00:00:00] Ada: {first}\n[00:05:00] Bo: {last}\n"
        drive.blobs[file_id] = (header + text if file_id == "a" else text).encode()
    drive.blobs["c"] = b"Ada: unrelated"

    dates = {}
    original = mnv.build.find_links

    def record(members, settings):
        dates.clear()
        dates.update({member.meeting_id: member.transcript.date for member in members})
        return original(members, settings)

    monkeypatch.setattr(mnv.build, "find_links", record)
    return subject, dates


def _p9_results(tmp_path):
    links = dict(_stored(tmp_path, "SELECT meeting_id, duplicate_of FROM meetings"))
    with closing(sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")) as conn:
        pairs = conn.execute("SELECT * FROM duplicate_pairs").fetchall()
    return links, pairs


def _p9_legacy_store(tmp_path):
    with closing(duckdb.connect(str(tmp_path / "index" / "eng" / "layers.duckdb"))) as store:
        store.execute("DELETE FROM store_info WHERE starts_with(key, 'doc_date:')")
    with closing(sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")) as conn:
        conn.execute("DROP TABLE drive_file_provenance")


@pytest.mark.parametrize(
    ("unreadable", "legacy", "created_time"),
    [
        (False, False, None),
        (True, False, None),
        (False, True, None),
        (False, False, "2026-11-30T09:00:00Z"),
        (False, False, "2026-11-03T09:00:00Z"),
        (False, True, "2026-11-03T09:00:00Z"),
    ],
    ids=[
        "unchanged", "unreadable", "legacy", "new-creation-time", "same-day-creation",
        "legacy-same-day",
    ],
)
def test_p9_undated_doc_retitled_as_txt(
    fake_drive, tmp_path, capsys, monkeypatch, unreadable, legacy, created_time
):
    doc, dates = _p9_pair(fake_drive, tmp_path, monkeypatch, "2026-11-03 agenda", DOC)
    _sync_ok(capsys)
    assert _build(capsys)[0] == 0
    agenda, peer, other = [row["meeting_id"] for row in _rows(tmp_path)]
    expected = {agenda: None, peer: date(2026, 11, 3)}
    assert dates == {**expected, other: date(2026, 11, 30)}
    display_dates = "SELECT meeting_id, date FROM meetings"
    assert dict(_stored(tmp_path, display_dates))[agenda] == "2026-11-03"
    assert _p9_results(tmp_path) == ({agenda: None, peer: None, other: None}, [])
    query = "SELECT meeting_id, text FROM utterances ORDER BY meeting_id, position"
    utterances = _stored(tmp_path, query)

    if legacy:
        _p9_legacy_store(tmp_path)
        assert _build(capsys)[0] == 0
        assert dates == {**expected, other: date(2026, 11, 30)}
        assert _p9_results(tmp_path) == ({agenda: None, peer: None, other: None}, [])
        with closing(open_manifest(tmp_path / ".mnv")) as conn:
            assert conn.execute("SELECT * FROM drive_file_provenance").fetchall() == []

    doc["name"] = "2026-11-03 agenda.txt"
    if created_time:
        doc["createdTime"] = created_time
    fake_drive.tree["root1"][0]["files"].pop()
    _sync_ok(capsys)
    row = _rows(tmp_path)[0]
    assert row["status"] == "unchanged"
    if legacy:
        with closing(open_manifest(tmp_path / ".mnv")) as conn:
            flags = conn.execute(
                "SELECT source, source_file_id, is_doc_export FROM drive_file_provenance"
                " WHERE source_file_id IN ('a', 'b') ORDER BY source_file_id"
            )
            assert [tuple(row) for row in flags] == [("drive", "a", 1), ("drive", "b", 0)]
    with closing(open_manifest(tmp_path / ".mnv")) as conn:
        routed = route_manifest(conn, load_config()).files[agenda].transcript.date
    if unreadable:
        _cache(tmp_path, row).write_bytes(b"\xff")
    code, out, err = _build(capsys)
    if unreadable:
        assert code != 0
        assert err[0].startswith(f"mnv: error: cannot read {agenda}")
    else:
        assert (code, err) == (0, [])
    assert f"{other}: removed" in out
    assert dict(_stored(tmp_path, display_dates))[agenda] == "2026-11-03"
    assert _stored(tmp_path, query) == [item for item in utterances if item[0] != other]
    assert (dates, _p9_results(tmp_path)) == (expected, ({agenda: None, peer: None}, []))
    assert routed == (date.fromisoformat(created_time[:10]) if created_time else None)


@pytest.mark.parametrize("legacy", [False, True], ids=["current", "legacy"])
def test_p9_doc_keeps_date_when_creation_time_disappears(
    fake_drive, tmp_path, capsys, monkeypatch, legacy
):
    doc, dates = _p9_pair(fake_drive, tmp_path, monkeypatch, "2026-11-03 agenda", DOC)
    doc["createdTime"] = "2026-11-03T09:00:00Z"
    _sync_ok(capsys)
    assert _build(capsys)[0] == 0
    agenda, peer, other = [row["meeting_id"] for row in _rows(tmp_path)]
    expected = ({agenda: None, peer: agenda, other: None}, [])
    assert _p9_results(tmp_path) == expected

    if legacy:
        _p9_legacy_store(tmp_path)
    del doc["createdTime"]
    _sync_ok(capsys)
    assert _rows(tmp_path)[0]["created_time"] is None
    assert _build(capsys)[0] == 0
    assert dates[agenda] == date(2026, 11, 3)
    assert _p9_results(tmp_path) == expected

    # A replacement without a date must discard the old creation day.
    fake_drive.blobs["a"] += b" more words"
    _sync_ok(capsys)
    for _ in range(2):
        assert _build(capsys)[0] == 0
        assert dates[agenda] is None
        assert _p9_results(tmp_path) == ({agenda: None, peer: None, other: None}, [])

    fake_drive.tree["root1"][0]["files"].remove(doc)
    _sync_ok(capsys)
    assert _build(capsys)[0] == 0
    assert _stored(tmp_path, "SELECT key FROM store_info WHERE key LIKE 'doc_date:%'") == []


@pytest.mark.parametrize(
    ("title", "mime", "header"),
    [
        ("2026-11-03 agenda.txt", "text/plain", ""),
        ("2026-11-04 agenda", DOC, "2026-11-03\n"),
    ],
    ids=["filename", "header"],
)
def test_p9_dated_pair_keeps_link(fake_drive, tmp_path, capsys, monkeypatch, title, mime, header):
    subject, dates = _p9_pair(fake_drive, tmp_path, monkeypatch, title, mime, header)
    _sync_ok(capsys)
    assert _build(capsys)[0] == 0
    agenda, peer, other = [row["meeting_id"] for row in _rows(tmp_path)]
    expected = {agenda: date(2026, 11, 3), peer: date(2026, 11, 3)}
    primary, duplicate = sorted([agenda, peer])
    links = {primary: None, duplicate: primary}
    assert dates == {**expected, other: date(2026, 11, 30)}
    assert _p9_results(tmp_path) == ({**links, other: None}, [])

    subject["name"] = "2026-11-05 renamed.txt"
    fake_drive.tree["root1"][0]["files"].pop()
    _sync_ok(capsys)
    assert [row["status"] for row in _rows(tmp_path)[:2]] == ["unchanged", "unchanged"]
    assert _build(capsys)[0] == 0
    assert dates == expected
    assert _p9_results(tmp_path) == (links, [])


def test_p9_upgrade_preserves_known_doc_export(fake_drive, tmp_path, capsys, monkeypatch):
    _, dates = _p9_pair(fake_drive, tmp_path, monkeypatch, "2026-11-03 agenda.txt", DOC)
    _sync_ok(capsys)
    assert _build(capsys)[0] == 0
    agenda, peer, other = [row["meeting_id"] for row in _rows(tmp_path)]
    assert dates[agenda] is None
    with closing(sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")) as conn:
        conn.execute("ALTER TABLE drive_file_provenance DROP COLUMN legacy_sha256")

    assert _build(capsys)[0] == 0
    assert dates[agenda] is None
    assert _p9_results(tmp_path) == ({agenda: None, peer: None, other: None}, [])


@pytest.mark.parametrize("restore", [False, True], ids=["first-build", "restored-bytes"])
def test_p9_reused_legacy_bytes_keep_doc_undated(fake_drive, tmp_path, capsys, monkeypatch, restore):
    _, dates = _p9_pair(fake_drive, tmp_path, monkeypatch, "2026-11-03 agenda.txt", DOC)
    _sync_ok(capsys)
    agenda, peer, other = [row["meeting_id"] for row in _rows(tmp_path)]
    with closing(sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")) as conn:
        conn.execute("DROP TABLE drive_file_provenance")

    original = fake_drive.blobs["a"]
    if restore:
        assert _build(capsys)[0] == 0
        assert _p9_results(tmp_path) == ({agenda: None, peer: agenda, other: None}, [])
        fake_drive.blobs["a"] += b" more words"
        _sync_ok(capsys)
        assert _build(capsys)[0] == 0
        assert dates[agenda] is None
        fake_drive.blobs["a"] = original

    _sync_ok(capsys)
    for _ in range(2):
        assert _build(capsys)[0] == 0
        assert dates[agenda] is None
        assert _p9_results(tmp_path) == ({agenda: None, peer: None, other: None}, [])


def test_p9_retry_after_publication_keeps_doc_undated(fake_drive, tmp_path, capsys, monkeypatch):
    _, dates = _p9_pair(fake_drive, tmp_path, monkeypatch, "2026-11-03 agenda.txt", DOC)
    _sync_ok(capsys)
    agenda, peer, other = [row["meeting_id"] for row in _rows(tmp_path)]
    with closing(sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")) as conn:
        conn.execute("DROP TABLE drive_file_provenance")
    _sync_ok(capsys)

    def interrupt(*args):
        raise RuntimeError("interrupted before saving pairs")

    expected = ({agenda: None, peer: None, other: None}, [])
    with monkeypatch.context() as patch:
        patch.setattr(mnv.build, "_save_pairs", interrupt)
        with pytest.raises(RuntimeError, match="interrupted before saving pairs"):
            _build(capsys)
    assert _p9_results(tmp_path) == expected
    assert _build(capsys)[0] == 0
    assert dates[agenda] is None
    assert _p9_results(tmp_path) == expected


def test_p9_unchanged_sync_preserves_legacy_doc_link(fake_drive, tmp_path, capsys, monkeypatch):
    _, dates = _p9_pair(fake_drive, tmp_path, monkeypatch, "2026-11-03 agenda.txt", DOC)
    _sync_ok(capsys)
    with closing(sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")) as conn:
        conn.execute("DROP TABLE drive_file_provenance")
    assert _build(capsys)[0] == 0
    agenda, peer, other = [row["meeting_id"] for row in _rows(tmp_path)]
    expected = {agenda: date(2026, 11, 3), peer: date(2026, 11, 3), other: date(2026, 11, 30)}
    links = {agenda: None, peer: agenda, other: None}
    assert dates == expected
    assert _p9_results(tmp_path) == (links, [])

    _sync_ok(capsys)
    assert all(row["status"] == "unchanged" for row in _rows(tmp_path))
    assert _build(capsys)[0] == 0
    assert (dates, _p9_results(tmp_path)) == (expected, (links, []))

    # A new revision is read as a Doc, even when retained by a subsequent build.
    fake_drive.blobs["a"] += b" more words"
    _sync_ok(capsys)
    assert _rows(tmp_path)[0]["status"] == "changed"
    for _ in range(2):
        assert _build(capsys)[0] == 0
        assert dates[agenda] is None
        assert _p9_results(tmp_path) == ({agenda: None, peer: None, other: None}, [])


def test_drive_path_is_stored_on_every_sync(fake_drive, tmp_path, capsys):
    """D-07: sync stores the path inside the source, and it follows a Drive move."""
    _meeting_tree(fake_drive)
    _sync_ok(capsys)
    assert _paths(tmp_path) == {
        "d1": ("new", "Meetings/Q3 plan v2.1"),
        "v1": ("new", "call.vtt"),
    }

    _sync_ok(capsys)
    assert _paths(tmp_path) == {
        "d1": ("unchanged", "Meetings/Q3 plan v2.1"),
        "v1": ("unchanged", "call.vtt"),
    }

    # The same file, same bytes, now listed in the Meetings folder.
    fake_drive.tree["root1"] = [{"files": [_file("sub1", "Meetings", FOLDER)]}]
    fake_drive.tree["sub1"] = [
        {"files": [_file("d1", "Q3 plan v2.1", DOC), _file("v1", "call.vtt")]}
    ]
    code, out, err = _sync(capsys)

    assert (code, err) == (0, [])
    assert "unchanged\tdrive\tMeetings/call.vtt\tcall" in out
    assert _paths(tmp_path) == {
        "d1": ("unchanged", "Meetings/Q3 plan v2.1"),
        "v1": ("unchanged", "Meetings/call.vtt"),
    }

    # Moved back to the root with new bytes: the changed row gets the new path too.
    fake_drive.tree["root1"] = [
        {"files": [_file("sub1", "Meetings", FOLDER), _file("v1", "call.vtt")]}
    ]
    fake_drive.tree["sub1"] = [{"files": [_file("d1", "Q3 plan v2.1", DOC)]}]
    fake_drive.blobs["v1"] = b"WEBVTT\n\n00:01.000 --> 00:02.000\n<v Anna>bye\n"
    code, out, err = _sync(capsys)

    assert (code, err) == (0, [])
    assert "changed\tdrive\tcall.vtt\tcall" in out
    assert _paths(tmp_path) == {
        "d1": ("unchanged", "Meetings/Q3 plan v2.1"),
        "v1": ("changed", "call.vtt"),
    }


def test_folder_rule_routes_drive_subfolder_file(fake_drive, tmp_path, capsys):
    """COL-001 Condition forms (D-07): `folder` reads the Drive path of a Drive file."""
    _meeting_tree(fake_drive)
    _build_config(tmp_path, '{folder: "Meetings/", collection: eng}')
    _sync_ok(capsys)

    code, out, err = _build(capsys)

    assert (code, err) == (0, [])
    assert _stored(tmp_path, "SELECT meeting_id FROM meetings") == [("q3-plan-v2-1",)]
    assert _routing(tmp_path) == {
        "q3-plan-v2-1": ("collection", "eng", "rule 1"),
        "call": ("hold", None, "no rule matched"),
    }
    assert out[-1] == "held: 1"


def test_drive_doc_export_builds_as_text_with_created_date(fake_drive, tmp_path, capsys):
    """Resolution 6, SRC-008: a Doc titled `Plan.docx` is built as text, dated by Drive."""
    fake_drive.tree["root1"] = [{"files": [_file("d9", "Plan.docx", DOC)]}]
    fake_drive.blobs["d9"] = b"\xef\xbb\xbfAnna: plan for Q3\r\n"
    _build_config(tmp_path, "{source: drive, collection: eng}")
    _sync_ok(capsys)

    code, out, err = _build(capsys)

    assert (code, err) == (0, [])
    assert "saved: index/eng/layers.duckdb" in out
    assert _routing(tmp_path) == {"plan-docx": ("collection", "eng", "rule 1")}
    # A Doc gets no file-name date, so the date is the Drive created time.
    assert _stored(tmp_path, "SELECT meeting_id, date FROM meetings") == [
        ("plan-docx", "2026-11-30")
    ]
    # Read as text: a DOCX reader would have refused the bytes or kept other text.
    assert _stored(tmp_path, "SELECT speaker, text FROM utterances") == [
        ("Anna", "plan for Q3")
    ]


def test_drive_row_without_path_routes_after_next_sync(fake_drive, tmp_path, capsys):
    """D-07: a Drive row synced before this phase has no path until the next sync."""
    _meeting_tree(fake_drive)
    _build_config(tmp_path, '{folder: "Meetings/", collection: eng}')
    _sync_ok(capsys)
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        conn.execute("UPDATE files SET source_path = NULL WHERE source_file_id = 'd1'")
        conn.commit()
    finally:
        conn.close()

    code, out, err = _build(capsys)

    assert (code, err) == (0, [])
    assert out[-1] == "held: 2"
    assert _routing(tmp_path)["q3-plan-v2-1"] == ("hold", None, "no rule matched")
    # Ticket 100, option A: eng gets an empty store.
    assert _stored(tmp_path, "SELECT meeting_id FROM meetings") == []

    _sync_ok(capsys)
    assert _paths(tmp_path)["d1"] == ("unchanged", "Meetings/Q3 plan v2.1")
    code, out, err = _build(capsys)

    assert (code, err) == (0, [])
    assert "saved: index/eng/layers.duckdb" in out
    assert _routing(tmp_path)["q3-plan-v2-1"] == ("collection", "eng", "rule 1")
    assert _stored(tmp_path, "SELECT meeting_id FROM meetings") == [("q3-plan-v2-1",)]


@pytest.mark.parametrize("headers", [{}, {"Content-Length": "4"}])
def test_streaming_refusal(fake_drive, tmp_path, capsys, monkeypatch, headers):
    _meeting_tree(fake_drive)
    fake_drive.response_headers = headers
    monkeypatch.setenv("MNV_LIMITS__MAX_FILE_MB", "1")
    for key in ("v1", "d1"):
        fake_drive.blobs[key] = b"x" * ((1 << 20) + 1)
    code, out, errors = _sync(capsys)
    assert code == 0
    assert len(errors) == 2
    assert all(line.startswith("mnv: error:") and "limits.max_file_mb" in line for line in errors)
    assert len(out) == 2
    assert all(line.startswith("refused") for line in out)
    assert [(row["status"], row["cache_path"]) for row in _rows(tmp_path)] == [
        ("refused", None), ("refused", None)
    ]


@pytest.mark.parametrize(("limit", "size"), [
    ("MAX_FILE_MB", (1 << 20) + 1),
    ("MAX_LINE_CHARS", 2),
])
def test_doc_id_after_refusal(fake_drive, tmp_path, capsys, monkeypatch, limit, size):
    _meeting_tree(fake_drive)
    fake_drive.blobs["d1"] = b"x" * size
    monkeypatch.setenv(f"MNV_LIMITS__{limit}", "1")
    code, out, _ = _sync(capsys)
    assert code == 0
    assert "refused\tdrive\tMeetings/Q3 plan v2.1" in out

    monkeypatch.delenv(f"MNV_LIMITS__{limit}")
    _meeting_tree(fake_drive)
    _sync_ok(capsys)
    assert _rows(tmp_path)[0]["meeting_id"] == "q3-plan-v2-1"
