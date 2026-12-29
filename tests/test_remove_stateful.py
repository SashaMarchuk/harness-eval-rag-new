"""Generated CLI histories for STO-004, with an independent model of live copies."""

import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import settings
from hypothesis import strategies as st
from hypothesis.stateful import RuleBasedStateMachine, invariant, rule, run_state_machine_as_test
from test_remove_cache import _files, _manifest_tables, _store_tables

from mnv import enrich, local_translation, manifest, translation
from mnv.cli import main

COLLECTIONS = ("red", "blue")
SOURCE = st.sampled_from(COLLECTIONS)
SELECTOR = st.sampled_from(("all", "collection", "store"))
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
    segments = {r["segment_id"] for r in tables["segments"] if r["meeting_id"] != removed}
    documents = {(r["item_type"], r["item_id"]) for r in tables["term_docs"] if r["meeting_id"] != removed}
    result = {}
    for name, rows in tables.items():
        if name == "removed_meetings":
            continue
        if name == "segment_notes":
            rows = [r for r in rows if r["segment_id"] in segments]
        elif name == "terms":
            rows = [r for r in rows if (r["item_type"], r["item_id"]) in documents]
        elif name == "store_info":
            rows = [r for r in rows if not r["key"].endswith(":" + removed)]
        else:
            rows = [r for r in rows if r["meeting_id"] != removed]
        if name == "meetings":
            rows = [dict(r, duplicate_of=None) if r["duplicate_of"] == removed else r for r in rows]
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
            if path.stem in self.excluded:
                assert "removed" in output
            else:
                self.cached[path.stem] = (name, self.markers[name])

    @rule()
    def build(self):
        output = self.command("build")
        for name in COLLECTIONS:
            self.stored[name].clear()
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
            self.excluded.discard(path.stem)
            self.blocked[name].discard(path.stem)
        if path.stem in self.excluded or path.stem in self.blocked[name]:
            assert "removed" in output
        else:
            self.stored[name][path.stem] = self.markers[name]

    def _remove(self, name, selector, fault=None):
        meeting = self.paths[name].stem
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
        before = {key: self.tables(key) for key in COLLECTIONS}
        if fault:
            self._interrupt(args, name, fault, before)
        self.command(*args)
        if selector != "store":
            self.excluded.add(meeting)
            if meeting in self.cached:
                self.erased_data.add(self.cached.pop(meeting)[1])
        for key in COLLECTIONS:
            if key != name and selector == "store":
                assert self.tables(key) == before[key]
            elif meeting in self.stored[key]:
                marker = self.stored[key].pop(meeting)
                self.blocked[key].add(meeting)
                self.erased[key].add(marker)
                if selector != "store":
                    self.erased_data.add(marker)
                assert _survivors(before[key], meeting) == _survivors(self.tables(key), meeting)
            else:
                assert self.tables(key) == before[key]

    def _interrupt(self, args, name, fault, before):
        cache = INDEX / ".translations" / ("a" * 64)
        cache.parent.mkdir(exist_ok=True)
        cache.write_text(self.markers[name])
        original_unlink = Path.unlink
        original_replace = os.replace

        def unlink(path, *args, **kwargs):
            if path.resolve() == cache.resolve():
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

        erase = manifest.erase

        def interrupt_manifest(*args):
            erase(*args)
            raise OSError("interrupted manifest")

        with pytest.MonkeyPatch.context() as patch:
            if fault == "manifest":
                patch.setattr(manifest, "erase", interrupt_manifest)
            elif fault == "cache":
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

    @rule(name=SOURCE, fault=st.sampled_from(("cache", "before", "after", "manifest", "between")))
    def interrupted_remove(self, name, fault):
        if fault in ("manifest", "between"):
            if self.paths[name].stem in self.stored[name]:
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
            (history.rename, ("blue",)),
            (history.sync, ()),
            (history.build, ()),
        ):
            action(*args)
            history.check()
    finally:
        history.teardown()
