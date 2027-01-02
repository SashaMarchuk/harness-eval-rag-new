"""`mnv build`: route the manifest and write one layer store per collection (COL-006).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md
and openspec/changes/add-collections-and-hybrid-search/specs/store/spec.md (STO-002).
Design: openspec/changes/add-collections-and-hybrid-search/design.md, decision D2.

One build at a time (D-15): a non-blocking system lock on `<index_dir>/.build.lock` is
taken before any manifest or store change and held until the build returns. The lock
file is never deleted. A live store is only ever opened read-only (D-16): a changed
collection is copied to `layers.duckdb.tmp`, changed there, and moved over the store
in one atomic step, so a reader keeps the old file and a new reader gets the new one.

Duplicate links (COL-004, COL-005, D-13) are computed per collection on every build. A
meeting whose only change is its `duplicate_of` keeps every other row untouched; the link
change alone makes the store be written. Detection runs over every meeting the store keeps,
unreadable ones included, with the content the store keeps (ticket #104). Review-band pairs
replace the collection's `duplicate_pairs` rows in the manifest once the collection is handled.
"""

import ctypes
import datetime
import errno
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from collections.abc import Collection, Iterator
from contextlib import ExitStack, closing, contextmanager, suppress
from dataclasses import dataclass, field, replace
from pathlib import Path, PurePosixPath
from typing import NamedTuple

import duckdb

from mnv.config import Config, ConfigError, RoleConfig
from mnv.diagnostics import Diagnostic
from mnv.duplicates import DuplicateMember, Links, find_links
from mnv.embeddings import ModelLoadError, default_embedder, env_embedder, select_embedder
from mnv.file_lock import fcntl, try_lock
from mnv.file_swap import publish
from mnv.ingest import Transcript, Utterance, reader_date
from mnv.layers import meeting_id_date
from mnv.manifest import ManifestError, name_suffix, open_manifest, writer_lock
from mnv.openai_embeddings import OpenAIEmbedder
from mnv.path_checks import PathError, child, contained
from mnv.providers import ProviderError
from mnv.removal_ids import (
    file_key,
    id_key,
    remember,
    removed_sources,
    stored_sources,
)
from mnv.routing import (
    ManifestFile,
    RoutingRun,
    all_decisions,
    route_manifest,
    save_decisions,
)
from mnv.sources import configured_stores, known_stores, user_store
from mnv.store import (
    DOC_DATE_PREFIX,
    FAILED_PREFIX,
    STORE_FILE,
    Backend,
    Embedder,
    StoreError,
    check_mode,
    check_store_identity,
    create_store_schema,
    delete_meeting,
    insert_meeting,
    load_embedder,
    rebuild_command,
    store_file,
    stored_local_alias,
    take_over_log,
)
from mnv.translation import Translations

LOCK_FILE = ".build.lock"
_RECORD_STAYS = "It can still hold a removal record of this file."


class BuildError(Exception):
    """A build that cannot start; the command prints the message and exits 1."""


@dataclass
class BuildResult:
    lines: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return bool(self.errors)


class _FileRow(NamedTuple):
    """The manifest `files` values detection needs for a meeting read from the store."""

    source: str
    first_sync: str
    cache_path: str | None
    created_time: str | None
    name: str
    is_doc_export: bool | None = None
    legacy_sha256: str | None = None
    legacy_created_time: str | None = None


@dataclass
class _Store:
    """What a live store holds, read once before anything changes."""

    meetings: dict[str, tuple[str, str | None]]
    width: int | None
    failed: set[str]
    mode: str
    alias: str
    blocked: set[bytes]
    sources: dict[str, bytes]


@dataclass
class _Plan:
    name: str
    store: Path
    exists: bool
    width: int | None
    mode: str
    removals: set[str]
    inserts: set[str]
    changed: set[str]
    order: list[str]
    # D-17, resolution 1: a store outside `--collection` only loses meetings.
    removal_only: bool = False
    # D-13: the link target of every meeting that took part in duplicate detection.
    links: Links = field(default_factory=lambda: Links({}, []))
    # The `duplicate_of` each stored meeting has before this build.
    stored_links: dict[str, str | None] = field(default_factory=dict)
    # Kept meetings whose only change is `duplicate_of`.
    relinks: set[str] = field(default_factory=set)
    # The digest and `duplicate_of` of every stored meeting before this build. Set on full
    # plans only: the failed-write fallback reads the content the store keeps with it.
    stored: dict[str, tuple[str, str | None]] = field(default_factory=dict)
    # The source of every meeting in the manifest.
    identities: dict[str, bytes] = field(default_factory=dict)
    # Stored meetings with a removal record: a removal stopped early or was for another store.
    removed_copies: set[str] = field(default_factory=set)
    prepared: dict[str, Transcript] = field(default_factory=dict)
    failed: set[str] = field(default_factory=set)

    @property
    def changes(self) -> bool:
        return bool(self.removals or self.inserts or self.relinks)


def embedder_name(config: Config, command: str = "build") -> str:
    """`MNV_EMBEDDER` unless it names a credential, else the configured embed provider."""
    if config.uses_default_embedder:
        return default_embedder(config.language_mode)
    name = None if config.embedder_env_is_credential else env_embedder()
    if name is None:
        name = config.models["embed"].provider
        if name is None:
            raise ConfigError(Diagnostic("missing required key models.embed.type"))
        if name == "off":
            raise ConfigError(Diagnostic("{} requires the embed role, which is off", Diagnostic(command)))
    return name


class _Embedders:
    """Load the embedder at most once per build, and only when it is needed."""

    def __init__(
        self, alias: str, backend: Backend, remote_role: RoleConfig | None, resources: ExitStack,
        *, new_store: bool = False,
    ) -> None:
        self.alias = alias
        self.backend = backend
        self.remote_role = remote_role
        self.resources = resources
        self.new_store = new_store
        self.embedder: Embedder | None = None

    def get(self, stored_width: int | None) -> Embedder:
        if self.embedder is None:
            self.embedder = load_embedder(
                self.alias, self.backend, self.remote_role, self.resources, stored_width,
                new_store=self.new_store,
            )
        elif stored_width is not None and self.embedder.dimension != stored_width:
            raise StoreError(
                Diagnostic("store uses dimension {}, but provider returned dimension {}", stored_width, self.embedder.dimension)
            )
        return self.embedder

    def cuts(self) -> int:
        return self.embedder.cut_count if isinstance(self.embedder, OpenAIEmbedder) else 0


def build(config: Config, collection: str | None = None) -> BuildResult:
    """Route every manifest file and bring each collection's store up to date."""
    if not config.collections:
        raise ConfigError(Diagnostic("no collections configured"))
    if collection is not None and collection not in config.collections:
        raise ConfigError(Diagnostic("unknown collection {}", collection))
    role = config.models["embed"]
    try:
        alias, backend = select_embedder(embedder_name(config), role=role)
    except (ValueError, ProviderError) as exc:
        raise StoreError(Diagnostic("{}", exc)) from exc
    remote_role = role if backend is OpenAIEmbedder else None

    with build_lock(config.index_dir), writer_lock(config.data_dir, locked=[config.index_dir]):
        return _build_locked(config, collection, alias, backend, remote_role)


@contextmanager
def build_lock(index_dir: Path, *, standalone: bool = False, creating: bool = False) -> Iterator[None]:
    index_dir.mkdir(parents=True, exist_ok=True)
    # A standalone ingest must leave no lock file behind, so Unix writers of both kinds lock
    # the directory first. Windows cannot lock a directory.
    names = [] if fcntl is None else [index_dir]
    if fcntl is None or not standalone:
        names.append(child(index_dir, LOCK_FILE))
    with ExitStack() as locks:
        for name in names:
            fd = os.open(name, os.O_RDONLY if name == index_dir else os.O_RDWR | os.O_CREAT, 0o644)
            # Closing the descriptor releases the lock; the file stays (D-15).
            locks.callback(os.close, fd)
            if not try_lock(fd, shared=creating and name == index_dir):
                raise BuildError(Diagnostic("a build is running"))
        yield


@contextmanager
def store_locks(folders: Collection[Path], data_dir: Path) -> Iterator[None]:
    """Lock store folders and the manifest. Each folder is locked once, in a fixed order."""
    resolved = sorted({folder.resolve() for folder in folders if folder.is_dir()})
    with ExitStack() as locks:
        for folder in resolved:
            locks.enter_context(build_lock(folder, standalone=True))
        locks.enter_context(writer_lock(data_dir, locked=resolved))
        yield


def reachable_stores(config: Config, *stores: Path) -> tuple[list[Path], list[str]]:
    """Return each store whose records a named file clears, and a warning for each that cannot be read."""
    warnings = []
    try:
        known = known_stores(config)
    except PathError as exc:
        known = configured_stores(config)
        warnings.append(f"{exc}. {_RECORD_STAYS}")
    readable = []
    for root in {path.resolve(): path for path in sorted({*known, user_store(config), *stores})}.values():
        try:
            if store_file(root).exists():
                duckdb.connect(str(store_file(root)), read_only=True).close()
            readable.append(root)
        except (duckdb.Error, OSError):
            warnings.append(f"cannot read {store_file(root)}. {_RECORD_STAYS}")
    return readable, warnings


def clear_removals(config: Config, digests: Collection[bytes], stores: Collection[Path]) -> None:
    """Let a file that the user named into `stores` again (STO-004)."""
    for root in stores:
        store = store_file(root)
        if not store.exists():
            continue
        try:
            with closing(duckdb.connect(str(store), read_only=True)) as conn:
                kept_out = not removed_sources(conn).isdisjoint(digests)
            if not kept_out:
                continue
            with store_locks([config.index_dir, root], config.data_dir), staged_store(store) as conn:
                conn.execute("DELETE FROM removed_meetings WHERE source_digest IN (SELECT unnest(?))",
                             [list(digests)])
        except duckdb.Error as exc:
            raise StoreError(Diagnostic("cannot read layer store {}", store.as_posix())) from exc


def _read_store(path: Path, alias: str, backend: Backend, remote_role: RoleConfig | None, config: Config) -> _Store:
    label = path.as_posix()
    rebuild = rebuild_command(path.parent, path.parent.name)
    try:
        # Read-only and closed before any later connect in this process (Pitfall 1).
        with closing(duckdb.connect(str(path), read_only=True)) as conn:
            mode = check_mode(conn, config.requested_mode, rebuild)
            metadata = dict(conn.execute("SELECT key, value FROM store_info").fetchall())
            if config.uses_default_embedder:
                alias, backend = select_embedder(stored_local_alias(metadata, alias))
            # STO-002: a mismatch stops the build before any change or model load.
            width = check_store_identity(
                metadata, label, backend, remote_role, command="mnv build", rebuild=rebuild
            )
            blocked = removed_sources(conn)
            sources = stored_sources(conn)
            rows = conn.execute(
                "SELECT meeting_id, source_sha256, duplicate_of FROM meetings"
            ).fetchall()
    except duckdb.Error as exc:
        raise StoreError(Diagnostic("cannot read layer store {}", label)) from exc
    failed = {key.removeprefix(FAILED_PREFIX) for key in metadata if key.startswith(FAILED_PREFIX)}
    return _Store({meeting_id: (digest, link) for meeting_id, digest, link in rows}, width, failed, mode, alias, blocked, sources)


def _build_locked(
    config: Config,
    collection: str | None,
    alias: str,
    backend: Backend,
    remote_role: RoleConfig | None,
) -> BuildResult:
    names = sorted(config.collections)
    # D-18: a folder mnv does not own is only named, never opened. Files directly in
    # `index_dir` (an `mnv ingest` store, the lock) and dot folders are not warned about.
    warnings = [
        f"{entry.as_posix()} is not a configured collection; ignored"
        for entry in sorted(config.index_dir.iterdir())
        if not entry.is_symlink() and entry.is_dir()
        and not entry.name.startswith(".")
        and entry.name not in config.collections
    ]
    paths = {name: store_file(child(config.index_dir, name)) for name in names}
    stores = {}
    for name, path in paths.items():
        if path.exists():
            stores[name] = _read_store(path, alias, backend, remote_role, config)

    with closing(open_manifest(config.data_dir)) as conn:
        records = conn.execute("SELECT source_digest, id_digest FROM removed_meetings").fetchall()
        removed = {row[0] for row in records}
        # A store can still hold a removed meeting. Rows of an earlier release have no source, only an ID.
        erased = removed | {row[1] for row in records}
        run = route_manifest(conn, config)
        # A meeting that detection reads from the store (COL-005) takes its source and
        # first sync from its manifest row, which routing keeps also for an unreadable file.
        # Its name, cache path and Drive created time help to rebuild the date of the
        # stored content (`_stored_dates`). The created time stays raw text here: only a
        # meeting whose stored date needs it has it parsed, so an excluded one never blocks
        # a build.
        file_rows = {
            row["meeting_id"]: _FileRow(
                row["source"],
                row["first_sync"],
                row["cache_path"],
                row["created_time"],
                row["name"],
                row["is_doc_export"],
                row["legacy_sha256"],
                row["legacy_created_time"],
            )
            for row in conn.execute(
                "SELECT meeting_id, files.source, first_sync, cache_path, created_time, name,"
                " is_doc_export, legacy_sha256, legacy_created_time FROM files"
                " LEFT JOIN drive_file_provenance USING (source, source_file_id)"
            )
        }
        plans = []
        listings = {}
        identities = {
            meeting_id: file_key(config, file.source, file.source_file_id, listings)
            for meeting_id, file in run.files.items()
        }
        for name in names:
            members = {
                meeting_id
                for meeting_id, decision in run.decisions.items()
                if decision.action == "collection" and decision.collection == name
            }
            live = stores.get(name)
            if live and live.blocked:
                for meeting_id in members.copy():
                    identity = identities[meeting_id]
                    if not live.blocked.isdisjoint({identity, id_key(meeting_id)}):
                        members.remove(meeting_id)
                        removed.add(identity)
            stored = live.meetings if live is not None else {}
            # Named ingest can restore a meeting before its next sync creates a manifest row.
            # Only a manifest decision can move or remove such a meeting.
            untracked = set(stored) - file_rows.keys()
            removals = set(stored) - members - _unreadable_kept(run, name) - untracked
            stored_links = {meeting_id: value[1] for meeting_id, value in stored.items()}
            if collection is not None and name != collection:
                if live is None or not removals:
                    continue
                kept = _kept_members(
                    paths[name],
                    set(stored) - removals - untracked,
                    file_rows,
                )
                # Resolution 1: held, excluded, moved and removed meetings leave every
                # store, but nothing is added or replaced outside `--collection` (D-17).
                plans.append(
                    _removal_plan(
                        name,
                        paths[name],
                        live.width,
                        live.mode,
                        removals,
                        stored_links,
                        kept,
                        config,
                    )
                )
                continue
            inserts = {
                meeting_id
                for meeting_id in members
                if meeting_id not in stored or meeting_id in live.failed
                or stored[meeting_id][0] != run.files[meeting_id].sha256
            }
            # Inserted meetings use the content this plan writes; every other kept meeting
            # (unchanged or unreadable) uses the content the store keeps (COL-005, ticket
            # #104). The stored text of an inserted meeting is read only if the write fails.
            kept = (
                _kept_members(
                    paths[name],
                    set(stored) - removals - inserts - untracked,
                    file_rows,
                )
                if live is not None
                else {}
            )
            links = find_links(
                [_file_member(run.files[meeting_id]) for meeting_id in sorted(inserts)]
                + [kept[meeting_id] for meeting_id in sorted(kept)],
                config.duplicates,
            )
            plans.append(
                _Plan(
                    name=name,
                    store=paths[name],
                    exists=live is not None,
                    mode=live.mode if live else config.language_mode,
                    width=live.width if live is not None else None,
                    removals=removals,
                    inserts=inserts,
                    changed=inserts & set(stored),
                    order=sorted(members | set(stored)),
                    links=links,
                    stored_links=stored_links,
                    relinks=_relinks(links, stored_links) - inserts,
                    stored=stored,
                    identities=identities,
                    removed_copies={
                        meeting_id for meeting_id in untracked
                        if live.sources.get(meeting_id, id_key(meeting_id)) in erased
                    },
                )
            )
        translations = Translations(config, config.index_dir / ".translations")
        try:
            prepared = translations.prepare({
                name: run.files[name].transcript for plan in plans if plan.mode == "english" for name in sorted(plan.inserts)
            })
        except (ProviderError, OSError) as exc:
            raise StoreError(Diagnostic("{}", exc)) from exc
        for plan in plans:
            if plan.mode == "english":
                plan.prepared = prepared
                plan.failed = translations.failed_meetings
            else:
                plan.prepared = {name: run.files[name].transcript for name in plan.inserts}
        save_decisions(conn, run)
        # A collection that left the configuration gets no plan, so nothing would ever
        # replace its review-band pairs; they go here (D-12, D-18).
        conn.execute(
            f"DELETE FROM duplicate_pairs WHERE collection NOT IN ({', '.join('?' * len(names))})",
            names,
        )

    result = BuildResult(warnings=warnings, errors=list(run.errors))
    if removed:
        subject = "1 meeting stays" if len(removed) == 1 else f"{len(removed)} meetings stay"
        result.lines.append(f"removed: {subject} out. Ingest a file by name to store it again.")
    if translations.missing_extra:
        result.warnings.append(translations.missing_warning())
    if any(plan.mode == "english" for plan in plans) and translations.has_summary():
        result.lines.append(translations.summary())
    with ExitStack() as resources:
        # Only new collections use the default alias. Share their loader with any
        # existing collections using that model, regardless of collection order.
        by_alias = {
            alias: _Embedders(
                alias, backend, remote_role, resources,
                new_store=any(not plan.exists and plan.inserts for plan in plans),
            )
        }
        manifest = resources.enter_context(closing(open_manifest(config.data_dir)))
        for plan in plans:
            selected = stores[plan.name].alias if plan.name in stores else alias
            if selected not in by_alias:
                by_alias[selected] = _Embedders(selected, select_embedder(selected)[1], None, resources)
            embedders = by_alias[selected]
            # Retire a reused digest before publication so a retry sees the new reader.
            # An insert replaces a different digest or has no old row in this collection.
            for meeting_id in plan.inserts:
                digest = file_rows[meeting_id].legacy_sha256
                if digest is not None and digest == run.files[meeting_id].sha256:
                    manifest.execute(
                        "UPDATE drive_file_provenance SET legacy_sha256 = NULL"
                        " WHERE legacy_sha256 = ? AND (source, source_file_id) ="
                        " (SELECT source, source_file_id FROM files WHERE meeting_id = ?)",
                        (digest, meeting_id),
                    )
            try:
                _apply_plan(plan, result, run.files, embedders, config, remote_role)
            except StoreError as exc:
                # One failed store does not stop the others (COL-003, COL-006): the error
                # is recorded and the next collection is handled.
                result.errors.append(Diagnostic("{}", exc))
                if plan.removal_only or not plan.removals:
                    continue
                # Held, excluded, moved and removed meetings must still leave this store,
                # so it is written once more with its removals only. A failed write applied
                # nothing, so links use the content the store keeps; a failed insert is not
                # stored, so it is not among the stored meetings (ticket #104).
                try:
                    kept = _kept_members(
                        plan.store,
                        set(plan.stored) - plan.removals,
                        file_rows,
                    )
                except StoreError as again:
                    result.errors.append(
                        Diagnostic("cannot remove meetings from {}: {}", plan.store.as_posix(), again)
                    )
                    continue
                plan = _removal_plan(
                    plan.name,
                    plan.store,
                    plan.width,
                    plan.mode,
                    plan.removals,
                    plan.stored_links,
                    kept,
                    config,
                )
                try:
                    _apply_plan(plan, result, run.files, embedders, config, remote_role)
                except StoreError as again:
                    result.errors.append(
                        Diagnostic("cannot remove meetings from {}: {}", plan.store.as_posix(), again)
                    )
                    continue
            # Only a plan that was written replaces the collection's pairs.
            _save_pairs(manifest, plan)
    held = sum(decision.action == "hold" for decision in all_decisions(run).values())
    if held:
        result.lines.append(f"held: {held}")
    return result


def _apply_plan(
    plan: _Plan,
    result: BuildResult,
    files: dict[str, ManifestFile],
    embedders: _Embedders,
    config: Config,
    remote_role: RoleConfig | None,
) -> None:
    """Write one plan and add its lines; a failed write raises StoreError and adds none."""
    if plan.removal_only:
        # Only deletes and link updates: the embedder is never loaded.
        lines, _ = _write_collection(plan, files, embedders, config, remote_role)
        result.lines.extend(lines)
        result.lines.append(f"saved: {plan.store.as_posix()}")
    elif not plan.order:
        if not plan.exists:
            # An empty store, so default `mnv find` and `mnv show` can treat a missing
            # store as never built (ticket 100, option A). Written before any line.
            _write_collection(plan, files, embedders, config, remote_role)
            result.lines.append(f"{plan.name}: no meetings")
            result.lines.append(f"saved: {plan.store.as_posix()}")
        else:
            result.lines.append(f"{plan.name}: no meetings")
    elif not plan.changes:
        # D-16: nothing changed, so the store is not copied or rewritten.
        result.lines.extend(_kept_line(plan, meeting_id) for meeting_id in plan.order)
    else:
        lines, cuts = _write_collection(plan, files, embedders, config, remote_role)
        result.lines.extend(lines)
        if remote_role is not None:
            result.lines.append(f"truncated inputs: {cuts}")
        result.lines.append(f"saved: {plan.store.as_posix()}")


def _kept_line(plan: _Plan, meeting_id: str) -> str:
    if meeting_id in plan.removed_copies:
        return (
            f"{meeting_id} was removed, but a copy stays in {plan.store.as_posix()}. "
            f"Run mnv remove {meeting_id} to remove every copy."
        )
    return f"{meeting_id}: unchanged"


def _removal_plan(
    name: str,
    store: Path,
    width: int | None,
    mode: str,
    removals: set[str],
    stored_links: dict[str, str | None],
    kept: dict[str, DuplicateMember],
    config: Config,
) -> _Plan:
    """A plan that only removes meetings from a live store (D-17, resolution 1). The links
    of the meetings left behind are kept up to date (COL-005). Links use the content the
    store keeps, because a removal-only plan applies no new content (COL-006, ticket #104)."""
    links = find_links([kept[meeting_id] for meeting_id in sorted(kept)], config.duplicates)
    relinks = _relinks(links, stored_links)
    return _Plan(
        name=name,
        store=store,
        exists=True,
        width=width,
        mode=mode,
        removals=removals,
        inserts=set(),
        changed=set(),
        order=sorted(removals | relinks),
        removal_only=True,
        links=links,
        stored_links=stored_links,
        relinks=relinks,
    )


def _unreadable_kept(run: RoutingRun, name: str) -> set[str]:
    """Unreadable files whose rows stay in collection `name`.

    An unreadable file keeps its rows wherever they are (T-39-16), unless a person decided
    where it belongs: that decision needs no content (COL-003). An exclusion or a hold then
    removes it from every store, and a collection decision from every other store.
    """
    kept = set()
    for meeting_id in run.unreadable:
        person = run.unreadable_decisions.get(meeting_id)
        if person is None or (person.action == "collection" and person.collection == name):
            kept.add(meeting_id)
    return kept


def _file_member(file: ManifestFile) -> DuplicateMember:
    return DuplicateMember(
        meeting_id=file.meeting_id,
        source=file.source,
        first_sync=file.first_sync,
        transcript=file.transcript,
    )


def _kept_members(
    path: Path,
    kept: set[str],
    file_rows: dict[str, _FileRow],
) -> dict[str, DuplicateMember]:
    """COL-005: the duplicate-detection input of every kept stored meeting, as stored.

    A build does not rewrite a kept meeting, so its text and date are those of the stored
    content, never a fresh parse of its cache: a rename with the same bytes or a new reader
    (`files.format`) changes what a parse gives, but not the store. Its source and first
    sync come from its manifest row.
    """
    dates = _stored_dates(path, kept, file_rows)
    return {
        meeting_id: DuplicateMember(
            meeting_id,
            file_rows[meeting_id].source,
            file_rows[meeting_id].first_sync,
            replace(transcript, date=dates[meeting_id]),
        )
        for meeting_id, transcript in _stored_transcripts(path, kept).items()
    }


def _stored_dates(
    path: Path, meeting_ids: set[str], file_rows: dict[str, _FileRow]
) -> dict[str, datetime.date | None]:
    """The date the reader found for the content the store keeps (SRC-008, D-11).

    `meetings.date` is the reader's date, or the meeting id prefix when the reader found
    none (layers.py). Known Doc exports record the reader's date when the display day
    matches the id prefix. Older rows need the SRC-008 rule to find a date again: in the stored
    header, the stored file name (not for a Google Doc export, which is read without its
    name) or the Drive created time. For known Doc exports the day must match, since
    a later sync can supply a creation time for a different day.
    """
    if not meeting_ids:
        return {}
    ids = sorted(meeting_ids)
    marks = ", ".join("?" * len(ids))
    try:
        # Read-only and closed before any write in this process (Pitfall 1, D-16).
        with closing(duckdb.connect(str(path), read_only=True)) as conn:
            rows = conn.execute(
                "SELECT meeting_id, date, metadata, source_file, source_sha256, value FROM meetings"
                " LEFT JOIN store_info ON key = ? || meeting_id"
                f" WHERE meeting_id IN ({marks})",
                [DOC_DATE_PREFIX, *ids],
            ).fetchall()
    except duckdb.Error as exc:
        raise StoreError(Diagnostic("cannot read layer store {}", path.as_posix())) from exc
    dates = {}
    for meeting_id, value, header, source_file, digest, recorded in rows:
        try:
            if recorded is not None:
                dates[meeting_id] = datetime.date.fromisoformat(recorded) if recorded else None
                continue
            day = None if value is None else datetime.date.fromisoformat(value)
        except ValueError:
            raise StoreError(
                Diagnostic("cannot read layer store {}: {} has an invalid date", path.as_posix(), meeting_id)
            ) from None
        if day is not None and value == meeting_id_date(meeting_id):
            row = file_rows[meeting_id]
            # The old reader used a stored .txt name before sync learned the MIME type.
            legacy_filename = digest == row.legacy_sha256 and name_suffix(source_file) == ".txt"
            known_export = row.is_doc_export and not legacy_filename
            doc_export = known_export
            if doc_export is None:
                # A legacy row can have a different name from the stored transcript.
                doc_export = (
                    row.cache_path is not None
                    and name_suffix(row.name) != PurePosixPath(row.cache_path).suffix
                    and name_suffix(source_file) != ".txt"
                )
            found = reader_date(header, None if doc_export else source_file, None)
            # The first upgraded sync can add or remove the listing's creation time.
            legacy_doc = row.is_doc_export and digest == row.legacy_sha256
            created_time = row.legacy_created_time if legacy_doc else row.created_time
            if found is None and created_time is not None:
                try:
                    created = datetime.datetime.fromisoformat(created_time)
                except ValueError:
                    raise ManifestError(
                        Diagnostic("manifest has an invalid created time for {}: {}", meeting_id, repr(created_time))
                    ) from None
                found = reader_date((), None, created)
            if found is None or (known_export and found != day):
                day = None
        dates[meeting_id] = day
    return dates


def _stored_transcripts(path: Path, meeting_ids: set[str]) -> dict[str, Transcript]:
    """The utterance texts and times a store keeps, in source order (D-10).

    The transcripts have no date: the caller sets the stored date (`_stored_dates`). Used
    only for duplicate detection; the text never reaches an embedder (COL-003).
    """
    if not meeting_ids:
        return {}
    ids = sorted(meeting_ids)
    marks = ", ".join("?" * len(ids))
    try:
        # Read-only and closed before any write in this process (Pitfall 1, D-16).
        with closing(duckdb.connect(str(path), read_only=True)) as conn:
            # `position` is the 1-based source-order index (layers.py), not the time order.
            rows = conn.execute(
                "SELECT meeting_id, start_seconds, "
                + ("text_original" if check_mode(conn, None) == "english" else "text")
                + " FROM utterances"
                f" WHERE meeting_id IN ({marks}) ORDER BY meeting_id, position",
                ids,
            ).fetchall()
    except duckdb.Error as exc:
        raise StoreError(Diagnostic("cannot read layer store {}", path.as_posix())) from exc
    utterances: dict[str, list[Utterance]] = {}
    for meeting_id, start, text in rows:
        utterances.setdefault(meeting_id, []).append(Utterance(None, start, text))
    # A build never stores a meeting without a nonblank utterance (layers.py); an empty
    # text would link with every other empty one on the exact path, so it is an error.
    for meeting_id in ids:
        if meeting_id not in utterances:
            raise StoreError(
                Diagnostic("cannot read layer store {}: {} has no utterances", path.as_posix(), meeting_id)
            )
    return {
        meeting_id: Transcript(title=None, utterances=utterances[meeting_id]) for meeting_id in ids
    }


def _relinks(links: Links, stored_links: dict[str, str | None]) -> set[str]:
    """Stored meetings whose `duplicate_of` differs from its new target."""
    return {
        meeting_id
        for meeting_id, target in links.duplicate_of.items()
        if meeting_id in stored_links and stored_links[meeting_id] != target
    }


def _link_line(plan: _Plan, meeting_id: str) -> str | None:
    """The line of a set, changed or cleared `duplicate_of`; None when it stays the same."""
    if meeting_id not in plan.links.duplicate_of:
        return None
    target = plan.links.duplicate_of[meeting_id]
    if target == plan.stored_links.get(meeting_id):
        return None
    if target is None:
        return f"{meeting_id}: not a duplicate"
    return f"{meeting_id}: duplicate of {target}"


def _save_pairs(manifest: sqlite3.Connection, plan: _Plan) -> None:
    """D-12: the collection's review-band pairs replace its earlier ones."""
    manifest.execute("BEGIN IMMEDIATE")
    try:
        manifest.execute("DELETE FROM duplicate_pairs WHERE collection = ?", (plan.name,))
        manifest.executemany(
            "INSERT INTO duplicate_pairs (collection, meeting_a, meeting_b, similarity)"
            " VALUES (?, ?, ?, ?)",
            [(plan.name, a, b, similarity) for a, b, similarity in plan.links.review_pairs],
        )
        manifest.execute("COMMIT")
    except BaseException:
        if manifest.in_transaction:
            manifest.execute("ROLLBACK")
        raise


def _copy_darwin_acl(source: Path, target: Path) -> None:
    # Copy the complete ACL, including inherited entries. copyfile(3)
    # recomputes inheritance at the destination, inside the private directory.
    libc = ctypes.CDLL(None, use_errno=True)
    libc.acl_get_fd.argtypes = [ctypes.c_int]
    libc.acl_get_fd.restype = ctypes.c_void_p
    libc.acl_set_fd.argtypes = [ctypes.c_int, ctypes.c_void_p]
    libc.acl_free.argtypes = [ctypes.c_void_p]
    with source.open("rb") as original, target.open("rb") as staged:
        acl = libc.acl_get_fd(original.fileno())
        if not acl:
            error = ctypes.get_errno()
            # On Darwin ENOENT on an open fd means it has no extended ACL.
            # The staged file was created under an ACL-free directory.
            if error in (errno.ENOENT, errno.ENOTSUP):
                return
            raise OSError(error, os.strerror(error))
        try:
            if libc.acl_set_fd(staged.fileno(), acl):
                error = ctypes.get_errno()
                raise OSError(error, os.strerror(error))
        finally:
            libc.acl_free(acl)


def _copy_store_access(store: Path, tmp: Path) -> None:
    """Apply the live store's access policy before the atomic replacement."""
    source = store.stat()
    staged = tmp.stat()
    if (source.st_uid, source.st_gid) != (staged.st_uid, staged.st_gid):
        try:
            os.chown(tmp, source.st_uid, source.st_gid)
        except PermissionError as exc:
            raise PermissionError(exc.errno, "the store belongs to another user or group") from exc
    shutil.copymode(store, tmp)
    if sys.platform == "darwin":
        _copy_darwin_acl(store, tmp)
    elif sys.platform.startswith("linux"):
        acl = "system.posix_acl_access"
        try:
            value = os.getxattr(store, acl)
        except OSError as exc:
            if exc.errno not in (errno.ENODATA, errno.ENOTSUP):
                raise
            try:
                os.removexattr(tmp, acl)
            except OSError as exc:
                if exc.errno not in (errno.ENODATA, errno.ENOTSUP):
                    raise
        else:
            os.setxattr(tmp, acl, value)


def _cleanup_marker(staging: Path) -> Path:
    # Bind the retry marker to this directory even if its name is reused.
    info = staging.lstat()
    return staging / f".mnv-cleanup-{info.st_dev}-{info.st_ino}"


def _recover_staging(staging: Path) -> None:
    # Only recover marked directories and the files a writer put there.
    with suppress(OSError):
        if staging.is_symlink() or not staging.is_dir():
            return
        marker = _cleanup_marker(staging)
        if marker.is_symlink() or not marker.is_dir():
            return
        for suffix in (".tmp", ".tmp.wal"):
            (staging / (STORE_FILE + suffix)).unlink(missing_ok=True)
        marker.rmdir()
        try:
            staging.rmdir()
        except OSError:
            marker.mkdir(mode=0o700)


@contextmanager
def _private_staging(store: Path) -> Iterator[Path]:
    parent = store.parent
    staging = child(parent, ".layers-staging")
    _recover_staging(staging)
    for fallback in parent.glob(".layers-staging-*"):
        _recover_staging(child(parent, fallback.name))
    try:
        staging.mkdir(mode=0o700)
    except FileExistsError:
        staging = Path(tempfile.mkdtemp(prefix=".layers-staging-", dir=parent))
    try:
        if sys.platform == "darwin":
            # Mode 0700 alone does not remove inherited Darwin ACL grants.
            result = subprocess.run(["/bin/chmod", "-N", staging], check=False, capture_output=True)
            if result.returncode:
                raise StoreError(Diagnostic("cannot save {}: cannot secure staging directory", store.as_posix()))
        _cleanup_marker(staging).mkdir(mode=0o700)
        yield staging
    finally:
        try:
            shutil.rmtree(staging)
        except OSError:
            # A cleanup failure after replacement must not undo the result.
            with suppress(OSError):
                _cleanup_marker(staging).mkdir(mode=0o700)


class StoreUnchanged(Exception):
    """Raised inside `staged_store` when there is nothing to publish, so the store stays untouched."""


@contextmanager
def staged_store(store: Path, *, exists: bool = True, fresh: bool = False) -> Iterator[duckdb.DuckDBPyConnection]:
    """Publish a complete transaction by swapping a private, checkpointed store copy."""
    try:
        contained(store.parent, store)
        store.parent.mkdir(parents=True, exist_ok=True)
        # The build lock excludes other writers. Discard interrupted transactions,
        # including the adjacent temp files created by older versions.
        for suffix in (".tmp", ".tmp.wal"):
            child(store.parent, STORE_FILE + suffix).unlink(missing_ok=True)
        with _private_staging(store) as staging:
            tmp = staging / (STORE_FILE + ".tmp")
            if exists and not fresh:
                take_over_log(store)
                tmp.touch(mode=0o600, exist_ok=False)
                shutil.copyfile(store, tmp)
            with closing(duckdb.connect(str(tmp))) as conn:
                conn.begin()
                yield conn
                conn.commit()
                conn.execute("CHECKPOINT")
            if exists:
                _copy_store_access(store, tmp)
            elif sys.platform == "darwin":
                # A first publication inherits the collection's file ACL. The
                # private staging directory intentionally does not propagate it.
                with tempfile.NamedTemporaryFile(dir=store.parent) as template:
                    _copy_darwin_acl(Path(template.name), tmp)
            publish(tmp, store)
    except BaseException as exc:
        if isinstance(exc, (ProviderError, ModelLoadError)):
            raise StoreError(Diagnostic("{}", exc)) from exc
        if isinstance(exc, duckdb.Error):
            raise StoreError(Diagnostic("cannot write layer store {}", store.as_posix())) from exc
        if isinstance(exc, OSError):
            raise StoreError(Diagnostic("cannot save {}: {}", store.as_posix(), exc.strerror)) from exc
        raise


def _write_collection(
    plan: _Plan,
    files: dict[str, ManifestFile],
    embedders: _Embedders,
    config: Config,
    remote_role: RoleConfig | None,
) -> tuple[list[str], int]:
    """Copy, modify and swap one store (design D2); return its lines and truncated inputs."""
    cuts_before = embedders.cuts()
    lines = []
    with staged_store(plan.store, exists=plan.exists) as conn:
        if not plan.exists:
            # A local identity needs no model load, so an empty store loads nothing.
            identity = embedders.backend if remote_role is None else embedders.get(None)
            create_store_schema(conn, identity, remote_role, plan.mode)
        check_mode(conn, plan.mode)
        for meeting_id in plan.order:
            if meeting_id in plan.removals:
                delete_meeting(conn, meeting_id)
                lines.append(f"{meeting_id}: removed")
            elif meeting_id in plan.inserts:
                if meeting_id in plan.changed:
                    delete_meeting(conn, meeting_id)
                file = files[meeting_id]
                remember(conn, meeting_id, plan.identities[meeting_id])
                lines.append(
                    insert_meeting(
                        conn,
                        meeting_id,
                        plan.prepared[meeting_id],
                        translation_failed=meeting_id in plan.failed,
                        source_file=file.name,
                        digest=file.sha256,
                        embedder=embedders.get(plan.width),
                        settings=config.layers,
                        duplicate_of=plan.links.duplicate_of.get(meeting_id),
                    )
                )
                # An empty value records a missing reader date. Older stores lack the key.
                if file.is_doc_export and (prefix := meeting_id_date(meeting_id)):
                    day = file.transcript.date.isoformat() if file.transcript.date else ""
                    if not day or day == prefix:
                        conn.execute(
                            "INSERT INTO store_info VALUES (?, ?)",
                            [DOC_DATE_PREFIX + meeting_id, day],
                        )
            else:
                if not plan.removal_only:
                    lines.append(_kept_line(plan, meeting_id))
                if meeting_id in plan.relinks:
                    # D-13: link maintenance; text, ids and embeddings stay untouched.
                    conn.execute(
                        "UPDATE meetings SET duplicate_of = ? WHERE meeting_id = ?",
                        (plan.links.duplicate_of[meeting_id], meeting_id),
                    )
            link = None if meeting_id in plan.removals else _link_line(plan, meeting_id)
            if link is not None:
                lines.append(link)
    return lines, embedders.cuts() - cuts_before
