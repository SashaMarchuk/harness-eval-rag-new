"""Atomic enrichment publication and CLI failure handling."""

import ctypes
import errno
import json
import os
import pwd
import select
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import duckdb
import numpy as np
import pytest
import yaml
from test_enrich_cli import FIXTURES, REPLIES, calls, change_model, setup_project

import mnv.build
from mnv.cli import main
from mnv.embeddings import HashEmbedder
from mnv.enrich_store import read_meetings
from mnv.providers import ProviderError
from mnv.terms import term_rows

FILES = {
    "a.txt": (FIXTURES.parent / "topics.txt").read_text(),
    "b.txt": (FIXTURES / "meeting.txt").read_text(),
}


def read_notes(store):
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        if "meeting_notes" not in {row[0] for row in conn.execute("SHOW TABLES").fetchall()}:
            return [], []
        return (conn.execute("SELECT * FROM segment_notes ORDER BY segment_id").fetchall(),
                conn.execute("SELECT * FROM meeting_notes ORDER BY meeting_id").fetchall())


@pytest.mark.parametrize("previous", [False, True])
def test_failed_segment_preserves_meeting_and_continues(
    tmp_path, monkeypatch, capsys, offline_network, previous,
):
    initial = [*REPLIES["topics"], REPLIES["segment"], REPLIES["meeting"]]
    store = setup_project(tmp_path, monkeypatch, capsys, FILES, initial)
    if previous:
        assert main(["enrich"]) == 0
        capsys.readouterr()
        assert len(calls(tmp_path)) == 6
        (tmp_path / "calls.json").unlink()
        change_model(tmp_path)
    before_segments, before_meetings = read_notes(store)
    long = {"title": " ".join(["word"] * 20), "summary": "Too long.", "items": []}
    (tmp_path / "replies.json").write_text(json.dumps([
        {"title": "Changed title", "summary": "Changed", "items": []}, long, long,
        REPLIES["segment"], {"summary": "Later meeting finished."},
    ]))
    assert main(["enrich"]) == 1
    out, err = capsys.readouterr()
    assert "a#s02" in err and "invalid structured reply after one correction" in err
    assert "b: enriched" in out
    prompts = calls(tmp_path)
    assert len(prompts) == 5
    assert "Correct the previous JSON reply" in prompts[2]
    assert sum("Write a meeting summary" in prompt for prompt in prompts) == 1
    segments, meetings = read_notes(store)
    assert [row for row in segments if row[0].startswith("a#")] == [
        row for row in before_segments if row[0].startswith("a#")]
    assert [row for row in meetings if row[0] == "a"] == [
        row for row in before_meetings if row[0] == "a"]
    assert ("b", "Later meeting finished.") in meetings
    assert list(store.parent.glob("*.tmp*")) == []


def test_selection_is_exact_and_primary(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys,
        {"a.txt": FILES["b.txt"], "b.txt": FILES["b.txt"], "c.txt": "Dana: Separate text.\n"},
        [REPLIES["segment"], REPLIES["meeting"]])
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        duplicate = conn.execute("SELECT meeting_id FROM meetings WHERE duplicate_of IS NOT NULL").fetchone()[0]
    assert main(["enrich", "--meeting", duplicate]) == 0
    assert main(["enrich", "--meeting", "' OR 1=1 --"]) == 0
    assert main(["enrich", "--collection", "unknown"]) == 1
    assert calls(tmp_path) == []
    capsys.readouterr()
    assert main(["enrich", "--collection", "eng", "--meeting", "c"]) == 0
    assert len(calls(tmp_path)) == 2
    assert read_notes(store)[1] == [("c", REPLIES["meeting"]["summary"])]


def test_enrich_while_build_is_running(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"b.txt": FILES["b.txt"]}, [])
    (tmp_path / "meetings" / "eng" / "c.txt").write_text("New meeting.\n")
    assert main(["sync"]) == 0
    capsys.readouterr()
    replace = mnv.build.os.replace
    attempts = []

    def check_lock(tmp, target):
        if Path(target).resolve() == store.resolve():
            before = store.read_bytes()
            result = subprocess.run([Path(sys.executable).with_name("mnv"), "enrich"],
                                    check=False, capture_output=True, text=True, timeout=30)
            attempts.append(result)
            assert store.read_bytes() == before
        replace(tmp, target)

    monkeypatch.setattr(mnv.build.os, "replace", check_lock)
    assert main(["build"]) == 0
    assert len(attempts) == 1
    assert attempts[0].returncode == 1
    assert attempts[0].stdout == ""
    assert attempts[0].stderr.splitlines() == ["mnv: error: a build is running. Wait for it to finish and retry."]
    assert calls(tmp_path) == []


def test_open_reader_retains_previous_notes(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"b.txt": FILES["b.txt"]},
        [REPLIES["segment"], REPLIES["meeting"], REPLIES["segment"], {"summary": "New summary"}])
    assert main(["enrich"]) == 0
    capsys.readouterr()
    script = """
import duckdb
import sys
conn = duckdb.connect(sys.argv[1], read_only=True)
print(conn.execute('SELECT summary FROM meeting_notes').fetchone()[0], flush=True)
sys.stdin.readline()
print(conn.execute('SELECT summary FROM meeting_notes').fetchone()[0], flush=True)
conn.close()
"""
    with subprocess.Popen([sys.executable, "-c", script, str(store)],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          text=True) as proc:
        try:
            assert select.select([proc.stdout], [], [], 30)[0], "reader did not open store"
            assert proc.stdout.readline().strip() == REPLIES["meeting"]["summary"]
            change_model(tmp_path)
            assert main(["enrich"]) == 0
            assert read_notes(store)[1] == [("b", "New summary")]
            out, err = proc.communicate("\n", timeout=30)
            assert (proc.returncode, out.strip(), err) == (0, REPLIES["meeting"]["summary"], "")
        finally:
            if proc.poll() is None:
                proc.kill()


def test_headers_vectors_and_terms(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"b.txt": FILES["b.txt"]},
        [REPLIES["segment"], REPLIES["meeting"]])
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        original = conn.execute("SELECT * FROM windows ORDER BY position").fetchall()
        extractive = conn.execute("SELECT * FROM meetings").fetchall()
    assert main(["enrich"]) == 0
    assert capsys.readouterr().err == ""
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        enriched = conn.execute("SELECT * FROM windows ORDER BY position").fetchall()
        assert conn.execute("SELECT * FROM meetings").fetchall() == extractive
        for before, after in zip(original, enriched, strict=True):
            assert before[:8] == after[:8]
            assert before[9] == after[9]
            assert " | Release plan | " in after[8]
            assert before[10] != after[10]
            doc = f"{after[8]}\n{after[9]}"
            assert np.allclose(after[10], HashEmbedder().embed([doc])[0])
            terms, length = term_rows("window", after[0], doc)
            assert conn.execute(
                "SELECT * FROM terms WHERE item_type='window' AND item_id=? ORDER BY term", [after[0]],
            ).fetchall() == terms
            assert conn.execute(
                "SELECT length FROM term_docs WHERE item_type='window' AND item_id=?", [after[0]],
            ).fetchone() == (length,)


@pytest.mark.parametrize("previous", [False, True])
def test_embedding_failure_discards_private_store(tmp_path, monkeypatch, capsys, offline_network, previous):
    store = setup_project(tmp_path, monkeypatch, capsys, {"b.txt": FILES["b.txt"]},
        [REPLIES["segment"], REPLIES["meeting"]] * 2)
    if previous:
        assert main(["enrich"]) == 0
        capsys.readouterr()
        change_model(tmp_path)
    before = store.read_bytes()

    def fail(_self, _texts):
        raise ProviderError("embedding failed")

    monkeypatch.setattr(HashEmbedder, "embed", fail)
    assert main(["enrich"]) == 1
    assert "embedding failed" in capsys.readouterr().err
    assert store.read_bytes() == before
    assert not list(store.parent.glob("*.tmp*"))
    assert not (store.parent / ".layers-staging").exists()


@pytest.mark.parametrize("remove", [False, True])
def test_build_cleans_enriched_meeting(tmp_path, monkeypatch, capsys, offline_network, remove):
    store = setup_project(tmp_path, monkeypatch, capsys,
        {"a.txt": "Anna: Original plan.\n", "a#b.txt": "Omar: Separate meeting.\n"},
        [REPLIES["segment"], REPLIES["meeting"]] * 2)
    assert main(["enrich"]) == 0
    capsys.readouterr()
    segments, meetings = read_notes(store)
    assert len(segments) == len(meetings) == 2
    target = tmp_path / "meetings" / "eng" / "a.txt"
    if remove:
        target.unlink()
    else:
        target.write_text("Anna: Changed plan.\n")
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert capsys.readouterr().err == ""
    remaining_segments, remaining_meetings = read_notes(store)
    assert remaining_segments == [row for row in segments if not row[0].startswith("a#s")]
    assert remaining_meetings == [row for row in meetings if row[0] != "a"]


def test_publish_preserves_private_store_mode(tmp_path, monkeypatch, capsys, offline_network):
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": FILES["b.txt"]},
                          [REPLIES["segment"], REPLIES["meeting"]])
    store.chmod(0o600)
    observed_wals = []
    commit = duckdb.DuckDBPyConnection.commit

    def check_committed_wal(conn):
        result = commit(conn)
        wal, = store.parent.rglob("layers.duckdb.tmp.wal")
        assert wal.stat().st_size > 0
        assert wal.parent != store.parent
        assert wal.parent.stat().st_mode & 0o777 == 0o700
        observed_wals.append(wal)
        return result

    monkeypatch.setattr(duckdb.DuckDBPyConnection, "commit", check_committed_wal)
    previous = os.umask(0o022)
    try:
        assert main(["enrich"]) == 0
    finally:
        os.umask(previous)
    assert len(observed_wals) == 1
    assert not observed_wals[0].parent.exists()
    assert store.stat().st_mode & 0o777 == 0o600


@pytest.mark.parametrize("field", ["title", "summary"])
def test_wrong_language_retried_before_cache_or_publication(
    tmp_path, monkeypatch, capsys, offline_network, field,
):
    text = (FIXTURES.parent / "ukrainian-meeting.txt").read_text()
    good = {"title": "Планування спринту", "summary": "Команда обговорила план тестування.", "items": []}
    bad = {**good, field: REPLIES["segment"][field]}
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": text}, [bad, bad])
    before = store.read_bytes()
    assert main(["enrich"]) == 1
    assert len(calls(tmp_path)) == 2
    assert "Correct the previous JSON reply" in calls(tmp_path)[1]
    assert store.read_bytes() == before
    assert not list((tmp_path / ".mnv" / "enrich-cache").glob("*.json"))
    segments = len(read_meetings(store)[0].segments)
    (tmp_path / "replies.json").write_text(json.dumps([bad, bad, *[good] * segments,
                                                       {"summary": good["summary"]}]))
    assert main(["enrich"]) == 0
    assert len(read_notes(store)[0]) == segments


@pytest.mark.parametrize(("transcript", "field", "foreign_text"), [
    ((FIXTURES / "meeting.txt").read_text(), "title", "Entrega el viernes"),
    ((FIXTURES / "meeting.txt").read_text(), "title", "Alles fertig"),
    ((FIXTURES / "meeting.txt").read_text(), "title", "Lancement"),
    ("Anna: We ship on Friday.", "summary",
     "Nous allons publier la nouvelle version du logiciel vendredi matin avec toute notre équipe."),
])
def test_same_script_language_mismatch(tmp_path, monkeypatch, capsys, offline_network,
                                       transcript, field, foreign_text):
    good = REPLIES["segment"]
    bad = {**good, field: foreign_text}
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": transcript},
                          [bad, bad, good, REPLIES["meeting"]])
    before = store.read_bytes()
    assert main(["enrich"]) == 1
    assert len(calls(tmp_path)) == 2
    assert "Correct the previous JSON reply" in calls(tmp_path)[1]
    assert store.read_bytes() == before
    assert not list((tmp_path / ".mnv" / "enrich-cache").glob("*.json"))

    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 4
    assert read_notes(store)[0][0][1:] == (good["title"], good["summary"])


def cached_replies(tmp_path):
    return {path.name: json.loads(path.read_text())["reply"]
            for path in (tmp_path / ".mnv" / "enrich-cache").glob("*.json")}


@pytest.mark.parametrize(("field", "foreign_text"), [
    ("title", "Liefertermin"),
    ("title", "Lieferstatus"),
    ("summary", "Lieferstatus"),
    ("title", "Liefertermin November"),
    ("title", "Releasetermin November"),
    ("title", "Lieferstatus November"),
    ("summary", "Lieferstatus November"),
    ("title", "Projektplan in Arbeit"),
    ("summary", "Projektplan in Arbeit"),
    ("title", "Projektplan in Papierform"),
    ("summary", "Projektplan in Papierform"),
    ("title", "Projektplan"),
    ("title", "Projektstatus"),
    ("title", "Releasetermin"),
    ("title", "Entregables"),
    ("title", "Date de publication"),
    ("summary", "Date de publication"),
    ("summary", "Nous allons publier la nouvelle version du logiciel vendredi matin avec toute notre équipe."),
])
def test_segment_language_correction(tmp_path, monkeypatch, capsys, offline_network, field, foreign_text):
    good = REPLIES["segment"]
    meeting = REPLIES["meeting"]
    bad = {**good, field: foreign_text}
    transcript = FILES["b.txt"]
    if foreign_text in {
        "Releasetermin November", "Lieferstatus November", "Projektplan in Arbeit", "Projektplan in Papierform",
    }:
        transcript = transcript.replace("The launch is ready.", f"The German slide says {foreign_text}.")
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": transcript}, [bad, good, meeting])

    assert main(["enrich"]) == 0
    first, correction, final = calls(tmp_path)
    assert "Correct the previous JSON reply" not in first
    assert "Correct the previous JSON reply" in correction
    assert "Write a meeting summary" in final
    expected_notes = ([("a#s01", good["title"], good["summary"])], [("a", meeting["summary"])])
    assert read_notes(store) == expected_notes
    cache = cached_replies(tmp_path)
    assert len(cache) == 2 and good in cache.values() and meeting in cache.values()

    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 3
    assert read_notes(store) == expected_notes
    assert cached_replies(tmp_path) == cache


@pytest.mark.parametrize(("field", "second"), [
    ("title", "Entregables"),
    ("summary", "Date de publication"),
    ("title", "Lieferstatus"),
    ("summary", "Lieferstatus"),
    ("title", "Projektplan"),
    ("summary", "Projektplan"),
])
def test_invalid_language_correction_preserves_publication(tmp_path, monkeypatch, capsys, offline_network,
                                                           field, second):
    good = REPLIES["segment"]
    meeting = REPLIES["meeting"]
    replacement = {**good, "title": "Status"}
    replies = [good, meeting, {**good, "title": "Liefertermin"},
               {**good, field: second}, replacement, meeting]
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": FILES["b.txt"]}, replies)
    assert main(["enrich"]) == 0
    original_notes = read_notes(store)
    original_cache = cached_replies(tmp_path)
    change_model(tmp_path)

    assert main(["enrich"]) == 1
    attempts = calls(tmp_path)[2:]
    assert len(attempts) == 2
    assert "Correct the previous JSON reply" in attempts[1]
    assert read_notes(store) == original_notes
    assert cached_replies(tmp_path) == original_cache

    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 6
    assert read_notes(store)[0] == [("a#s01", replacement["title"], good["summary"])]
    new_cache = cached_replies(tmp_path)
    added = [reply for key, reply in new_cache.items() if key not in original_cache]
    assert len(added) == 2 and replacement in added and meeting in added
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 6
    assert cached_replies(tmp_path) == new_cache


@pytest.mark.parametrize(("title", "transcript_line"), [
    ("Status", "The launch is ready"),
    ("Summary", "The launch is ready"),
    ("Finalisation", "The launch is ready"),
    ("WireGuard is ready", "WireGuard is ready"),
    ("WireGuard is ready", "The WireGuard deployment is ready"),
    ("Proxmox is ready", "Proxmox is ready"),
    ("Vuex is ready", "Vuex is ready"),
    ("WireGuard update", "WireGuard update"),
    ("Vuex update", "The Vuex update is ready"),
    ("Proxmox update", "The Proxmox update is ready"),
    ("Vuex and Proxmox", "The Vuex and Proxmox update is ready"),
    ("WireGuard on Proxmox", "We deployed WireGuard on Proxmox"),
    ("Proxmox WireGuard update", "The Proxmox WireGuard update is ready"),
    ("Proxmox WireGuard migration", "The Proxmox WireGuard migration is ready"),
])
def test_short_english_title_is_published(tmp_path, monkeypatch, capsys, offline_network, title, transcript_line):
    reply = {**REPLIES["segment"], "title": title}
    transcript = (FIXTURES / "meeting.txt").read_text()
    transcript = transcript.replace("The launch is ready.", f"{transcript_line}.")
    store = setup_project(tmp_path, monkeypatch, capsys, {"a.txt": transcript}, [reply, REPLIES["meeting"]])
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 2
    assert read_notes(store)[0][0][1] == title
    assert read_notes(store)[0][0][2] == reply["summary"]
    cache = cached_replies(tmp_path)
    assert len(cache) == 2 and reply in cache.values() and REPLIES["meeting"] in cache.values()
    assert main(["enrich"]) == 0
    assert len(calls(tmp_path)) == 2
    assert cached_replies(tmp_path) == cache


def test_cleanup_error_after_swap_preserves_publication_outcome(tmp_path, monkeypatch):
    store = tmp_path / "layers.duckdb"
    staging = tmp_path / ".layers-staging"
    rmdir = os.rmdir

    def busy_staging(path, *args, **kwargs):
        if Path(path) == staging:
            raise PermissionError("staging directory busy")
        return rmdir(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(os, "rmdir", busy_staging)
        with mnv.build.staged_store(store, exists=False) as conn:
            conn.execute("CREATE TABLE published AS SELECT 1 AS value")

    assert staging.is_dir()
    with mnv.build.staged_store(store) as conn:
        assert conn.execute("SELECT value FROM published").fetchall() == [(1,)]
    assert not staging.exists()


def test_build_preserves_configured_source_at_staging_path(tmp_path, monkeypatch, capsys):
    store = setup_project(tmp_path, monkeypatch, capsys, {"b.txt": FILES["b.txt"]}, [])
    source = store.parent / ".layers-staging"
    source.mkdir()
    transcript = source / "2026-11-03-release.txt"
    transcript.write_text(FILES["b.txt"])
    cfg = tmp_path / "mnv.yaml"
    config = yaml.safe_load(cfg.read_text())
    config["sources"]["team"]["path"] = str(source)
    config["routing"]["rules"] = [{"name": "release", "collection": "eng"}]
    cfg.write_text(yaml.safe_dump(config))
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    assert transcript.read_text() == FILES["b.txt"]
    with closing(duckdb.connect(str(store), read_only=True)) as conn:
        assert conn.execute("SELECT meeting_id FROM meetings").fetchall() == [
            ("2026-11-03-release",)
        ]


if sys.platform == "darwin":
    # Darwin sys/acl.h and membership.h.
    ACL_FIRST_ENTRY, ACL_NEXT_ENTRY = 0, -1
    ACL_EXTENDED_DENY = 2
    ACL_READ_DATA = 1 << 1
    libc = ctypes.CDLL(None, use_errno=True)
    pointer = ctypes.c_void_p
    integer = ctypes.c_int
    size = ctypes.c_ssize_t
    libc.acl_get_fd.argtypes = [integer]
    libc.acl_get_fd.restype = pointer
    libc.acl_free.argtypes = [pointer]
    libc.acl_size.argtypes = [pointer]
    libc.acl_size.restype = size
    libc.acl_copy_ext.argtypes = [pointer, pointer, size]
    libc.acl_copy_ext.restype = size
    libc.acl_get_entry.argtypes = [pointer, integer, ctypes.POINTER(pointer)]
    libc.acl_get_tag_type.argtypes = [pointer, ctypes.POINTER(integer)]
    libc.acl_get_permset.argtypes = [pointer, ctypes.POINTER(pointer)]
    libc.acl_get_perm_np.argtypes = [pointer, integer]
    libc.acl_get_qualifier.argtypes = [pointer]
    libc.acl_get_qualifier.restype = pointer
    libc.mbr_uid_to_uuid.argtypes = [ctypes.c_uint32, pointer]

    def _denies_nobody_read(acl):
        nobody = ctypes.create_string_buffer(16)
        assert libc.mbr_uid_to_uuid(pwd.getpwnam("nobody").pw_uid, nobody) == 0
        entry = pointer()
        index = ACL_FIRST_ENTRY
        while True:
            result = libc.acl_get_entry(acl, index, ctypes.byref(entry))
            if result == -1 and index == ACL_NEXT_ENTRY and ctypes.get_errno() == errno.EINVAL:
                # Darwin reports the end of a valid list as EINVAL.
                return False
            assert result == 0
            index = ACL_NEXT_ENTRY
            tag = integer()
            assert libc.acl_get_tag_type(entry, ctypes.byref(tag)) == 0
            if tag.value != ACL_EXTENDED_DENY:
                continue
            permissions = pointer()
            assert libc.acl_get_permset(entry, ctypes.byref(permissions)) == 0
            read = libc.acl_get_perm_np(permissions, ACL_READ_DATA)
            assert read in (0, 1)
            if not read:
                continue
            qualifier = libc.acl_get_qualifier(entry)
            assert qualifier
            try:
                if ctypes.string_at(qualifier, 16) == nobody.raw:
                    return True
            finally:
                libc.acl_free(qualifier)

    def _acl_snapshot(store, *, check_nobody=False):
        # ls can display the same principal as a name or a UUID.
        with store.open("rb") as file:
            acl = libc.acl_get_fd(file.fileno())
        if not acl and ctypes.get_errno() == errno.ENOENT:
            return b""
        assert acl
        try:
            if check_nobody:
                assert _denies_nobody_read(acl)
            length = libc.acl_size(acl)
            assert length > 0
            data = ctypes.create_string_buffer(length)
            assert libc.acl_copy_ext(data, acl, length) == length
            return data.raw
        finally:
            libc.acl_free(acl)

    def test_enrich_preserves_named_darwin_acl(tmp_path, monkeypatch, capsys):
        store = setup_project(tmp_path, monkeypatch, capsys, {"b.txt": FILES["b.txt"]},
                              [REPLIES["segment"], REPLIES["meeting"]])
        subprocess.run(["/bin/chmod", "+a", "user:nobody deny read", store], check=True)

        original = _acl_snapshot(store, check_nobody=True)
        assert original
        assert main(["enrich"]) == 0
        assert _acl_snapshot(store) == original
        assert read_notes(store)[1] == [("b", REPLIES["meeting"]["summary"])]

    def test_first_build_inherits_collection_file_acl(tmp_path):
        store = tmp_path / "layers.duckdb"
        subprocess.run(["/bin/chmod", "+a", "user:nobody deny read,file_inherit", tmp_path],
                       check=True)
        with mnv.build.staged_store(store, exists=False) as conn:
            conn.execute("CREATE TABLE notes(title VARCHAR)")
        entries = subprocess.check_output(["/bin/ls", "-le", store], text=True)
        assert "user:nobody inherited deny read" in entries


def test_access_copy_error_preserves_published_store(tmp_path, monkeypatch, capsys):
    store = setup_project(tmp_path, monkeypatch, capsys, {"b.txt": FILES["b.txt"]},
                          [REPLIES["segment"], REPLIES["meeting"]])
    before = store.read_bytes()
    inode = store.stat().st_ino

    def unavailable(source, staged):
        raise PermissionError(13, "access metadata unavailable")

    monkeypatch.setattr(mnv.build, "_copy_store_access", unavailable)
    assert main(["enrich"]) == 1
    assert "access metadata unavailable" in capsys.readouterr().err
    assert store.stat().st_ino == inode
    assert store.read_bytes() == before


def test_next_publication_recovers_fallback_staging(tmp_path, monkeypatch):
    store = tmp_path / "layers.duckdb"
    source = tmp_path / ".layers-staging"
    source.mkdir()
    transcript = source / "meeting.txt"
    transcript.write_text("A: Meeting notes.")
    unrelated = tmp_path / ".layers-staging-archive"
    unrelated.mkdir()
    archived = unrelated / "layers.duckdb.tmp"
    archived.write_text("keep")

    with monkeypatch.context() as patch:
        def busy_directory(path):
            raise PermissionError("busy")

        patch.setattr(mnv.build.shutil, "rmtree", busy_directory)
        with mnv.build.staged_store(store, exists=False) as conn:
            conn.execute("CREATE TABLE published AS SELECT 1 AS value")

    leftovers = set(tmp_path.glob(".layers-staging-*")) - {unrelated}
    assert len(leftovers) == 1
    with mnv.build.staged_store(store) as conn:
        assert conn.execute("SELECT value FROM published").fetchall() == [(1,)]
    assert not leftovers.pop().exists()
    assert transcript.read_text() == "A: Meeting notes."
    assert archived.read_text() == "keep"
