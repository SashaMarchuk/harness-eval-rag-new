"""Generated CLI histories for STO-004, with an independent model of live copies."""

import json
import os
import re
import shutil
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule, run_state_machine_as_test
from test_remove_cache import _files, _manifest_tables, _store_tables

from mnv import build, enrich, local_translation, manifest, remove, remove_cache, translation
from mnv.cli import main

COLLECTIONS = ("red", "blue")
ROOTS = {"red": Path("originals/north"), "blue": Path("originals/south")}
SOURCE = st.sampled_from(COLLECTIONS)
ALIAS = st.integers(0, 3)
SELECTOR = st.sampled_from(("all", "collection", "store"))
MANIFEST_WRITES = (
    "files", "drive_file_provenance", "routing", "person_decisions", "duplicate_pairs",
    "classify_scores", "records", "checkpoint", "vacuum", "compacted", "compaction",
)
LEFTOVERS = ("ingest", "build")
FAULTS = (*LEFTOVERS, "cache", "summary", "shared", "source", "copy", "staged", "before", "after", "between", "manifest", *MANIFEST_WRITES)
DATA = Path(".mnv")
INDEX = Path("index")
HISTORIES = settings(derandomize=True, database=None, max_examples=6, stateful_step_count=8, deadline=None)


def _summarize(config, budget, prompt, schema, check):
    marker = re.search(r"quartz[a-z]+", prompt["content"]).group()
    summary = f"The team decided to meet at {marker}."
    if schema == enrich.MEETING_SCHEMA:
        return {"summary": summary}
    return {"summary": summary, "title": "Meeting plan", "items": [
        {"type": "decision", "first_utterance": 1, "last_utterance": 1, "text": summary}
    ]}


def _scan(root, tables, forbidden):
    if not forbidden:
        return
    for name, rows in tables.items():
        for marker in forbidden:
            assert marker not in repr(rows), (root, name, marker)
    for path, content in _files(root).items():
        for marker in forbidden:
            assert marker.encode() not in content, (path, marker)


def test_scan_detects_residue(tmp_path):
    marker = "quartzcontrol"
    with pytest.raises(AssertionError):
        _scan(tmp_path, {"items": [(marker,)]}, {marker})
    (tmp_path / "cache").write_text(marker)
    with pytest.raises(AssertionError):
        _scan(tmp_path, {}, {marker})


def _survivors(tables, removed):
    """Project the unrelated rows, including indirect links from terms and notes."""
    if isinstance(removed, str):
        removed = {removed}
    segments = {r["segment_id"] for r in tables["segments"] if r["meeting_id"] not in removed}
    documents = {(r["item_type"], r["item_id"]) for r in tables["term_docs"] if r["meeting_id"] not in removed}
    result = {}
    for name, rows in tables.items():
        if name == "removed_meetings":
            continue
        if name == "segment_notes":
            rows = [r for r in rows if r["segment_id"] in segments]
        elif name == "terms":
            rows = [r for r in rows if (r["item_type"], r["item_id"]) in documents]
        elif name == "store_info":
            rows = [r for r in rows if not any(r["key"].endswith(":" + name) for name in removed)]
        else:
            rows = [r for r in rows if r["meeting_id"] not in removed]
        if name == "meetings":
            rows = [dict(r, duplicate_of=None) if r["duplicate_of"] in removed else r for r in rows]
        result[name] = sorted(rows, key=repr)
    return result


class RemovalHistory(RuleBasedStateMachine):
    def __init__(self, tmp_path, capsys):
        super().__init__()
        self.project = TemporaryDirectory(dir=tmp_path)
        self.patch = pytest.MonkeyPatch()
        self.patch.chdir(self.project.name)
        self.patch.setattr(translation, "meeting_languages", lambda texts: ["es" for _ in texts])
        self.patch.setattr(local_translation, "check_runtime", lambda: None)
        self.patch.setattr(local_translation, "load_model", lambda: lambda text: f"Meet at {text.split()[-1]}")
        self.patch.setattr(enrich, "_summarize", _summarize)
        self.capsys = capsys
        Path("mnv.yaml").write_text(
            "language: {mode: english}\n"
            "models: {embed: {type: hash}, translate: {type: local}, summarize: {type: command, argv: [unused]}}\n"
            "sources: {north: {type: folder, path: originals/north}, south: {type: folder, path: originals/south}}\n"
            "collections: {red: {}, blue: {}}\n"
            "routing: {rules: [{folder: red/, collection: red}, {folder: blue/, collection: blue},"
            " {source: red-upload, collection: red}, {source: blue-upload, collection: blue}]}\n"
        )
        self.paths = {
            "red": Path("originals/north/red/oak.txt"),
            "blue": Path("originals/south/blue/elm.txt"),
        }
        self.revisions = dict.fromkeys(COLLECTIONS, 0)
        self.originals = {}
        self.markers = {}
        self.cached = {}
        self.tracked = set()
        self.uploads = set()
        self.owner = {}
        self.stored = {name: {} for name in COLLECTIONS}
        self.blocked = {name: set() for name in COLLECTIONS}
        self.excluded = set()
        self.erased = {name: set() for name in COLLECTIONS}
        self.erased_data = set()
        self.previous = {}
        self.renames = 0
        self.linked = False
        for name, path in self.paths.items():
            path.parent.mkdir(parents=True)
            self.edit(name)
        self.sync()
        self.build()
        self.command("enrich")
        for name in COLLECTIONS:
            assert self.markers[name] in repr(self.tables(name)["meeting_notes"])

    def teardown(self):
        self.patch.undo()
        self.project.cleanup()

    def command(self, *args, status=0):
        result = main(list(args))
        output = self.capsys.readouterr()
        assert result == status, (args, output)
        return output.out

    def tables(self, name):
        return _store_tables(INDEX / name / "layers.duckdb")

    @rule(name=SOURCE)
    def edit(self, name):
        self.revisions[name] += 1
        marker = "quartz" + name + chr(96 + self.revisions[name])
        self.markers[name] = marker
        path = self.paths[name]
        self.originals[path] = f"# {marker}\nAda: La reunión será en {marker}\n".encode()
        path.write_bytes(self.originals[path])

    @rule(name=SOURCE)
    def rename(self, name):
        self.renames += 1
        old = self.paths[name]
        new = old.with_name(f"{name}{self.renames}.txt")
        old.rename(new)
        self.originals[new] = self.originals.pop(old)
        self.paths[name] = new

    def _record(self, name, path, line):
        """Learn the assigned ID; the manifest decides which row of a file gets the plain name."""
        meeting = line.split("\t")[3]
        self.owner[meeting] = path
        self.tracked.add(meeting)
        self.cached[meeting] = (name, self.markers[name])
        return meeting

    @rule()
    def sync(self):
        output = self.command("sync").splitlines()
        self.cached = {key: value for key, value in self.cached.items() if key in self.uploads}
        for name, path in self.paths.items():
            label = path.relative_to(ROOTS[name]).as_posix()
            [line] = [line for line in output
                      if line.split("\t")[2] == label and not line.startswith("parsed")]
            if path in self.excluded:
                assert line.startswith("removed")
            else:
                self._record(name, path, line)

    @rule(name=SOURCE)
    def add(self, name):
        path = self.paths[name]
        line = self.command("add", str(path), "--source", f"{name}-upload").splitlines()[0]
        self.uploads.add(self._record(name, path, line))
        # Naming the file restores it in the manifest and in every store.
        self.excluded.discard(path)
        for blocked in self.blocked.values():
            blocked.discard(path)

    @rule()
    def build(self):
        output = self.command("build")
        self.linked = True
        for name in COLLECTIONS:
            # A named import without a live manifest row survives a build.
            self.stored[name] = {key: value for key, value in self.stored[name].items() if key not in self.tracked}
            for meeting, (owner, marker) in self.cached.items():
                if owner == name:
                    if self.owner[meeting] in self.blocked[name]:
                        assert "removed" in output
                    else:
                        self.stored[name][meeting] = marker

    @rule(name=SOURCE, named=st.booleans())
    def ingest(self, name, named):
        path = self.paths[name]
        output = self.command("ingest", str(path if named else path.parent), "--store", str(INDEX / name))
        if named:
            self.excluded.discard(path)
            self.blocked[name].discard(path)
        if path in self.excluded or path in self.blocked[name]:
            assert "removed" in output
        else:
            self._ingested(name, output)

    def _ingested(self, name, output, store=None):
        """A file that the store knows keeps one of its IDs. Another one gets its own name."""
        store = store or name
        path = self.paths[name]
        meeting = output.split(":")[0]
        known = {key for key in self.stored[store] if self.owner[key] == path}
        assert meeting in (known or {path.stem}), (meeting, known)
        self.owner[meeting] = path
        self.stored[store][meeting] = self.markers[name]

    @rule(name=SOURCE, selector=SELECTOR, upload=st.booleans(), alias=ALIAS)
    def named_alias(self, name, selector, upload, alias):
        path = self.paths[name]
        renamed = path.with_name(f"Plan{self.renames}.txt")
        self.renames += 1
        path.rename(renamed)
        self.originals[renamed] = self.originals.pop(path)
        self.paths[name] = renamed
        if upload:
            self.add(name)
        else:
            self.sync()
        self.check()
        # The build gives the file a second ID beside that of the direct ingest.
        self.ingest(name, True)
        self.check()
        self.build()
        self.check()
        self._remove(name, selector, alias=alias)
        self.check()
        self.ingest(name, False)
        self.check()
        self.sync()
        self.check()
        self.build()

    def _live(self, name, selector):
        """The IDs of the current file that the selector can see."""
        seen = set(self.stored[name]) | (set(self.cached) if selector == "all" else set())
        return sorted(meeting for meeting in seen if self.owner[meeting] == self.paths[name])

    def _remove(self, name, selector, fault=None, alias=0):
        path = self.paths[name]
        live = self._live(name, selector)
        if not live:
            return
        meeting = live[alias % len(live)]
        args = ["remove", meeting, "--yes"]
        if selector == "store":
            args.extend(["--store", str(INDEX / name)])
        elif selector == "collection":
            args.extend(["--collection", name])
        if fault == "between":
            other = next(key for key in COLLECTIONS if key != name)
            self._ingested(name, self.command("ingest", str(path), "--store", str(INDEX / other)), other)
            self.check()
        if fault in LEFTOVERS:
            self._leave_staging(name, fault)
            fault = None
        before = {key: self.tables(key) for key in COLLECTIONS}
        if fault:
            self._interrupt(args, name, fault, before)
        self.command(*args)
        cleared = INDEX / name if selector == "store" else INDEX
        assert not [path for path in cleared.rglob("*") if path.name.startswith(".layers-")]
        owned = {key for key, owner in self.owner.items() if owner == path}
        if selector == "store":
            self.blocked[name].add(path)
        else:
            self.excluded.add(path)
            self.tracked -= owned
            self.uploads -= owned
            for key in owned & self.cached.keys():
                self.erased_data.add(self.cached.pop(key)[1])
        for key in COLLECTIONS:
            removed = owned & self.stored[key].keys()
            if not removed or (key != name and selector == "store"):
                assert self.tables(key) == before[key]
                continue
            for identifier in removed:
                marker = self.stored[key].pop(identifier)
                self.erased[key].add(marker)
                if selector != "store":
                    self.erased_data.add(marker)
            assert _survivors(before[key], removed) == _survivors(self.tables(key), removed)

    def _interrupt(self, args, name, fault, before):
        cache = INDEX / ".translations" / ("a" * 64)
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(self.markers[name])
        summary = DATA / "enrich-cache" / ("b" * 64 + ".json")
        if fault == "summary":
            summary.parent.mkdir(exist_ok=True)
            summary.write_text("{}")
        if fault == "shared" and not self._share_summary(args, name):
            return
        original_unlink = Path.unlink
        original_replace = os.replace

        def unlink(path, *args, **kwargs):
            if (fault == "cache" and path.resolve() == cache.resolve()
                    or fault == "summary" and path.resolve() == summary.resolve()
                    or fault == "source" and "cache" in path.parts):
                raise OSError("interrupted cache write")
            return original_unlink(path, *args, **kwargs)

        def replace(source, destination):
            if Path(destination).name == "layers.duckdb":
                if fault == "between" and Path(destination).parent.name == "blue":
                    return original_replace(source, destination)
                if fault == "after":
                    original_replace(source, destination)
                raise OSError("interrupted publication")
            return original_replace(source, destination)

        def interrupt_after(module, operation):
            original = getattr(module, operation)

            def interrupt(*args, **kwargs):
                original(*args, **kwargs)
                raise OSError(f"interrupted {operation}")

            patch.setattr(module, operation, interrupt)

        class InterruptedConnection(sqlite3.Connection):
            def execute(self, sql, *args, **kwargs):
                result = super().execute(sql, *args, **kwargs)
                if sql.startswith(f"DELETE FROM {fault} ") or (fault == "vacuum" and sql == "VACUUM"):
                    raise OSError(f"interrupted {fault}")
                return result

            def executemany(self, sql, *args, **kwargs):
                result = super().executemany(sql, *args, **kwargs)
                if fault == "records" and "removed_meetings" in sql:
                    raise OSError("interrupted records")
                return result

        calls = []
        checkpoint = manifest._checkpoint

        def interrupt_second(conn):
            checkpoint(conn)
            calls.append(conn)
            if len(calls) == 2:
                raise OSError("interrupted compaction")

        connect = sqlite3.connect
        with pytest.MonkeyPatch.context() as patch:
            if fault in ("manifest", "compaction"):
                interrupt_after(manifest, "erase")
            elif fault == "compacted":
                patch.setattr(manifest, "_checkpoint", interrupt_second)
            elif fault == "shared":
                interrupt_after(remove_cache, "write_entry")
            elif fault == "checkpoint":
                interrupt_after(manifest, "_checkpoint")
            elif fault in MANIFEST_WRITES:
                patch.setattr(sqlite3, "connect", lambda *a, **kw: connect(*a, factory=InterruptedConnection, **kw))
            elif fault == "copy":
                interrupt_after(remove, "_copy")
            elif fault == "staged":
                interrupt_after(build, "_copy_store_access")
            elif fault in ("cache", "source", "summary"):
                patch.setattr(Path, "unlink", unlink)
            else:
                patch.setattr(os, "replace", replace)
            self.command(*args, status=1)
        if fault == "between":
            assert self.tables("red") == before["red"]
            name = "blue"
        current = self.tables(name)
        before = before[name]
        if fault in ("after", "between"):
            removed = {key for key, owner in self.owner.items() if owner == self.owner[args[1]]}
            assert _survivors(before, removed) == _survivors(current, removed)
            assert removed.isdisjoint(r["meeting_id"] for r in current["meetings"])
        else:
            assert current == before
        assert _files(Path("originals")) == self.originals

    def _leave_staging(self, name, command):
        """Stop a write where its store would be published, without any cleanup."""
        if command == "build":
            self.edit(name)
            self.sync()

        def stop(original):
            def publish(source, target, *args, **kwargs):
                if Path(target).name == "layers.duckdb":
                    raise OSError("interrupted publication")
                return original(source, target, *args, **kwargs)
            return publish

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(os, "link", stop(os.link))
            patch.setattr(os, "replace", stop(os.replace))
            patch.setattr(shutil, "rmtree", lambda *args, **kwargs: None)
            patch.setattr(TemporaryDirectory, "cleanup", lambda folder: folder._finalizer.detach())
            if command == "ingest":
                self.command("ingest", str(self.paths[name]), "--store", str(INDEX), status=1)
            else:
                self.command("build", status=1)
        assert any(self.markers[name].encode() in content for path, content in _files(INDEX).items()
                   if any(part.startswith(".layers-") for part in path.parts))

    def _share_summary(self, args, name):
        """Let the meeting co-own a live summary of the other collection, if one is left."""
        other = next(key for key in COLLECTIONS if key != name)
        entries = {path: json.loads(path.read_text()) for path in (DATA / "enrich-cache").glob("*.json")}
        entries = {path: entry for path, entry in entries.items() if entry}
        mine = [entry["source"] for entry in entries.values() if self.markers[name] in repr(entry)]
        for path, entry in entries.items():
            if mine and self.markers[other] in repr(entry):
                path.write_text(json.dumps({**entry, "owners": sorted({entry["source"], mine[0]})}))
        preview = self.command(*(arg for arg in args if arg != "--yes"), status=1)
        return "\nupdate " in preview

    @rule(name=SOURCE, selector=SELECTOR, alias=ALIAS)
    def remove(self, name, selector, alias):
        self._remove(name, selector, alias=alias)

    @rule(name=SOURCE, fault=st.sampled_from(FAULTS))
    def interrupted_remove(self, name, fault):
        if fault in LEFTOVERS:
            if self._live(name, "all") and self.paths[name] not in self.blocked[name]:
                self._remove(name, "all", fault)
        elif fault in ("manifest", "between", "source", "summary", "shared", *MANIFEST_WRITES):
            if set(self._live(name, "store")) & self.cached.keys():
                self._remove(name, "all", fault)
        else:
            self._remove(name, "store", fault)

    @invariant()
    def check(self):
        assert _files(Path("originals")) == self.originals
        manifest = _manifest_tables(DATA / "manifest.sqlite")
        active = {r["meeting_id"]: r for r in manifest["files"] if r["status"] != "removed"}
        assert active.keys() == self.cached.keys()
        for meeting, (_, marker) in self.cached.items():
            assert marker in (DATA / active[meeting]["cache_path"]).read_text()
        live = {marker for _, marker in self.cached.values()}
        for name in COLLECTIONS:
            tables = self.tables(name)
            rows = {row["meeting_id"]: row["title"] for row in tables["meetings"]}
            assert rows == self.stored[name]
            # Naming a removed file with add clears its record and changes nothing else.
            records = tables.pop("removed_meetings", [])
            # An unchanged file can add the hash of its path (STO-002).
            paths = [row for row in tables["store_info"] if row["key"].startswith("ingest_source:")]
            tables["store_info"] = [row for row in tables["store_info"] if row not in paths]
            current = tables
            if name in self.previous and rows == self.previous[name][0]:
                earlier = self.previous[name][1]
                if self.linked:
                    # A build alone can link a stored meeting to one with the same text (COL-004).
                    earlier, tables = ({**content, "meetings": [
                        {**row, "duplicate_of": None} for row in content["meetings"]
                    ]} for content in (earlier, current))
                assert tables == earlier
            self.previous[name] = rows, current
            for meeting, marker in self.stored[name].items():
                assert any(r["meeting_id"] == meeting and marker in r["text"] for r in tables["utterances"])
            live.update(rows.values())
            # A text that another meeting holds is erased only by the removal of that meeting.
            self.erased[name] -= set(rows.values())
            _scan(INDEX / name, {**current, "removed_meetings": records, "paths": paths}, self.erased[name])
        self.linked = False
        self.erased_data -= live
        _scan(DATA, manifest, self.erased_data)
        _scan(INDEX / ".translations", {}, self.erased_data)


def test_removal_histories(tmp_path, capsys, offline_network):
    run_state_machine_as_test(lambda: RemovalHistory(tmp_path, capsys), settings=HISTORIES)


def test_generated_write_boundaries(tmp_path, capsys, offline_network):
    # Sample the order and source independently, but always exercise every write.
    @settings(derandomize=True, database=None, max_examples=1, deadline=None)
    @given(order=st.permutations(FAULTS), names=st.lists(SOURCE, min_size=len(FAULTS), max_size=len(FAULTS)))
    def run(order, names):
        for fault, name in zip(order, names, strict=True):
            history = RemovalHistory(tmp_path, capsys)
            try:
                history.check()
                history.interrupted_remove(name, fault)
                history.check()
                history.sync()
                history.check()
                history.build()
                history.check()
            finally:
                history.teardown()

    run()


def test_build_links_a_restored_meeting(tmp_path, capsys, offline_network):
    history = RemovalHistory(tmp_path, capsys)
    try:
        for action, args in (
            (history.add, ("red",)),
            (history.rename, ("red",)),
            (history.sync, ()),
            (history.build, ()),
            (history.remove, ("red", "all", 0)),
            (history.ingest, ("red", True)),
            (history.sync, ()),
            (history.build, ()),
        ):
            action(*args)
            history.check()
        assert [row["duplicate_of"] for row in history.tables("red")["meetings"]].count(None) == 1
    finally:
        history.teardown()


def test_mixed_history(tmp_path, capsys, offline_network):
    """Exercise every transition even when the generated examples miss one."""
    history = RemovalHistory(tmp_path, capsys)
    try:
        history.check()
        for action, args in (
            (history.edit, ("red",)),
            (history.sync, ()),
            (history.build, ()),
            (history.interrupted_remove, ("red", "cache")),
            (history.sync, ()),
            (history.build, ()),
            (history.ingest, ("red", False)),
            (history.interrupted_remove, ("red", "manifest")),
            (history.sync, ()),
            (history.build, ()),
            (history.ingest, ("red", True)),
            (history.remove, ("red", "collection", 0)),
            (history.add, ("red",)),
            (history.build, ()),
            (history.ingest, ("red", True)),
            (history.sync, ()),
            (history.build, ()),
            (history.remove, ("red", "store", 1)),
            (history.add, ("red",)),
            (history.build, ()),
            (history.interrupted_remove, ("red", "shared")),
            (history.ingest, ("red", False)),
            (history.ingest, ("red", True)),
            (history.interrupted_remove, ("blue", "before")),
            (history.ingest, ("blue", True)),
            (history.interrupted_remove, ("blue", "after")),
            (history.ingest, ("blue", True)),
            (history.interrupted_remove, ("blue", "between")),
            (history.named_alias, ("red", "collection", False, 0)),
            (history.named_alias, ("red", "all", True, 1)),
            (history.rename, ("blue",)),
            (history.sync, ()),
            (history.build, ()),
        ):
            action(*args)
            history.check()
    finally:
        history.teardown()
