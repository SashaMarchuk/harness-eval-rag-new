"""Generated CLI histories for STO-004, with an independent model of live copies."""

import os
import re
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule, run_state_machine_as_test
from test_remove_cache import _files, _manifest_tables, _store_tables

from mnv import build, enrich, local_translation, manifest, remove, translation
from mnv.cli import main

COLLECTIONS = ("red", "blue")
SOURCE = st.sampled_from(COLLECTIONS)
SELECTOR = st.sampled_from(("all", "collection", "store"))
MANIFEST_WRITES = (
    "files", "drive_file_provenance", "routing", "person_decisions", "duplicate_pairs",
    "classify_scores", "records", "checkpoint", "vacuum", "compaction",
)
FAULTS = ("cache", "summary", "source", "copy", "staged", "before", "after", "between", "manifest", *MANIFEST_WRITES)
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
            "routing: {rules: [{folder: red/, collection: red}, {folder: blue/, collection: blue}]}\n"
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
        self.stored = {name: {} for name in COLLECTIONS}
        self.blocked = {name: set() for name in COLLECTIONS}
        self.excluded = set()
        self.erased = {name: set() for name in COLLECTIONS}
        self.erased_data = set()
        self.previous = {}
        self.renames = 0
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

    @rule()
    def sync(self):
        output = self.command("sync")
        self.cached.clear()
        for name, path in self.paths.items():
            stem = path.stem.lower()
            if stem in self.excluded:
                assert "removed" in output
            else:
                self.tracked.add(stem)
                self.cached[stem] = (name, self.markers[name])

    @rule()
    def build(self):
        output = self.command("build")
        for name in COLLECTIONS:
            # A named import without a live manifest row survives a build.
            self.stored[name] = {key: value for key, value in self.stored[name].items() if key not in self.tracked}
            for meeting, (owner, marker) in self.cached.items():
                if owner == name:
                    if meeting in self.blocked[name]:
                        assert "removed" in output
                    else:
                        self.stored[name][meeting] = marker

    @rule(name=SOURCE, named=st.booleans())
    def ingest(self, name, named):
        path = self.paths[name]
        output = self.command("ingest", str(path if named else path.parent), "--store", str(INDEX / name))
        if named:
            self.excluded.discard(path.stem.lower())
            self.blocked[name].discard(path.stem)
            self.blocked[name].discard(path.stem.lower())
        if path.stem.lower() in self.excluded or path.stem in self.blocked[name]:
            assert "removed" in output
        else:
            self.stored[name][path.stem] = self.markers[name]

    @rule(name=SOURCE, selector=SELECTOR)
    def named_alias(self, name, selector):
        path = self.paths[name]
        alias = path.with_name(f"Plan{self.renames}.txt")
        self.renames += 1
        path.rename(alias)
        self.originals[alias] = self.originals.pop(path)
        self.paths[name] = alias
        self.sync()
        self.check()
        self.build()
        self.check()
        self.ingest(name, True)
        self.check()
        self._remove(name, selector)
        self.check()
        self.sync()
        self.check()
        self.build()

    def _remove(self, name, selector, fault=None):
        meeting = self.paths[name].stem
        normalized = meeting.lower()
        if meeting not in self.stored[name] and (selector != "all" or meeting not in self.cached):
            return
        args = ["remove", meeting, "--yes"]
        if selector == "store":
            args.extend(["--store", str(INDEX / name)])
        elif selector == "collection":
            args.extend(["--collection", name])
        if fault == "between":
            other = next(key for key in COLLECTIONS if key != name)
            self.command("ingest", str(self.paths[name]), "--store", str(INDEX / other))
            self.stored[other][meeting] = self.markers[name]
            self.check()
        before = {key: self.tables(key) for key in COLLECTIONS}
        if fault:
            self._interrupt(args, name, fault, before)
        self.command(*args)
        if selector != "store":
            self.excluded.add(normalized)
            self.tracked.discard(normalized)
            if normalized in self.cached:
                self.erased_data.add(self.cached.pop(normalized)[1])
        for key in COLLECTIONS:
            if key != name and selector == "store":
                assert self.tables(key) == before[key]
            elif meeting in self.stored[key]:
                removed = set()
                for identifier in {meeting, normalized}:
                    if identifier not in self.stored[key]:
                        continue
                    marker = self.stored[key].pop(identifier)
                    self.blocked[key].add(identifier)
                    self.erased[key].add(marker)
                    if selector != "store":
                        self.erased_data.add(marker)
                    removed.add(identifier)
                assert _survivors(before[key], removed) == _survivors(self.tables(key), removed)
            else:
                assert self.tables(key) == before[key]

    def _interrupt(self, args, name, fault, before):
        cache = INDEX / ".translations" / ("a" * 64)
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(self.markers[name])
        summary = DATA / "enrich-cache" / ("b" * 64 + ".json")
        if fault == "summary":
            summary.parent.mkdir(exist_ok=True)
            summary.write_text("{}")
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

        connect = sqlite3.connect
        with pytest.MonkeyPatch.context() as patch:
            if fault in ("manifest", "compaction"):
                interrupt_after(manifest, "erase")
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
            assert _survivors(before, args[1]) == _survivors(current, args[1])
            assert args[1] not in {r["meeting_id"] for r in current["meetings"]}
        else:
            assert current == before
        assert _files(Path("originals")) == self.originals

    @rule(name=SOURCE, selector=SELECTOR)
    def remove(self, name, selector):
        self._remove(name, selector)

    @rule(name=SOURCE, fault=st.sampled_from(FAULTS))
    def interrupted_remove(self, name, fault):
        if fault in ("manifest", "between", "source", "summary", *MANIFEST_WRITES):
            if self.paths[name].stem in self.stored[name] and self.paths[name].stem.lower() in self.cached:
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
            if name in self.previous and rows == self.previous[name][0]:
                assert tables == self.previous[name][1]
            self.previous[name] = rows, tables
            for meeting, marker in self.stored[name].items():
                assert any(r["meeting_id"] == meeting and marker in r["text"] for r in tables["utterances"])
            live.update(rows.values())
            _scan(INDEX / name, tables, self.erased[name] - set(rows.values()))
        _scan(DATA, manifest, self.erased_data - live)
        _scan(INDEX / ".translations", {}, self.erased_data - live)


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
            (history.remove, ("red", "collection")),
            (history.ingest, ("red", False)),
            (history.ingest, ("red", True)),
            (history.interrupted_remove, ("blue", "before")),
            (history.ingest, ("blue", True)),
            (history.interrupted_remove, ("blue", "after")),
            (history.ingest, ("blue", True)),
            (history.interrupted_remove, ("blue", "between")),
            (history.named_alias, ("red", "collection")),
            (history.rename, ("blue",)),
            (history.sync, ()),
            (history.build, ()),
        ):
            action(*args)
            history.check()
    finally:
        history.teardown()
