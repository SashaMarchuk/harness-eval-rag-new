import os
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import duckdb
import httpx
import pytest

from mnv.cli import main
from mnv.embeddings import HashEmbedder, Model2VecEmbedder
from mnv.ingest import read_transcript
from mnv.store import TRANSLATION_POLICY
from mnv.windows import token_count

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
WEEKLY_SYNC = DATA_DIR / "2026-11-03-weekly-sync.txt"
PRODUCT_REVIEW = DATA_DIR / "2026-11-10-product-review.txt"
INCIDENT_RETRO = DATA_DIR / "2026-11-17-incident-retro.vtt"
MNV = Path(sys.executable).with_name("mnv")
WHISPER_JSON = Path(__file__).resolve().parent / "fixtures" / "formats" / "whisper.json"


def run_mnv(
    cwd: Path, *args: str, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    if env is not None:
        env = {"MNV_HOME": os.environ["MNV_HOME"], **env}
    return subprocess.run(
        [str(MNV), *args], cwd=cwd, env=env, capture_output=True, text=True, check=False
    )


def test_console_script_ingests_product_review(tmp_path):
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"
    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW), "--embedder", "hash")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout == (
        "2026-11-10-product-review: 9 utterances, 1 windows, 1 segments\n"
        f"saved: {database.as_posix()}\n"
    )
    with duckdb.connect(str(database), read_only=True) as conn:
        assert conn.execute("SELECT meeting_id FROM meetings").fetchall() == [
            ("2026-11-10-product-review",)
        ]
        assert conn.execute("SELECT count(*) FROM utterances").fetchone() == (9,)


SAMPLE_LINES = [
    "2026-11-03-weekly-sync: 13 utterances, 1 windows, 1 segments",
    "2026-11-10-product-review: 9 utterances, 1 windows, 1 segments",
    "2026-11-17-incident-retro: 6 utterances, 1 windows, 1 segments",
]


def test_ingest_sample_writes_format_2_store(tmp_path):
    """STO-001 "The sample data is ingested" and "Store tables" (format 2), ticket check 1.

    Each sample meeting is one window: its window texts count 187, 112 and 102 tokens,
    under the 200-token budget (LAY-004), so each is one segment (LAY-006).
    """
    (tmp_path / "mnv.yaml").write_text("index_dir: index\n")
    result = run_mnv(tmp_path, "ingest", str(DATA_DIR), "--embedder", "hash")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == [*SAMPLE_LINES, "saved: index/layers.duckdb"]
    with duckdb.connect(str(tmp_path / "index" / "layers.duckdb"), read_only=True) as conn:
        assert dict(conn.execute("SELECT key, value FROM store_info").fetchall()) == {
            "format_version": "2",
            "language.mode": "english",
            **{f"ingest_source:{source.stem}": sha256(bytes(source)).hexdigest()
               for source in (WEEKLY_SYNC, PRODUCT_REVIEW, INCIDENT_RETRO)},
            **{f"translation_policy:{name}": TRANSLATION_POLICY for name in
               (WEEKLY_SYNC.stem, PRODUCT_REVIEW.stem, INCIDENT_RETRO.stem)},
            "embedder": "hash-256-v1",
            "dimension": "256",
            "query_prefix": "",
            "document_prefix": "",
        }
        counts = {
            table: conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
            for table in ("meetings", "utterances", "windows", "segments", "term_docs")
        }
        # One term_docs row per item: 28 utterances, 3 windows, 3 segments, 3 meetings.
        assert counts == {
            "meetings": 3, "utterances": 28, "windows": 3, "segments": 3, "term_docs": 37
        }
        meetings = conn.execute(
            "SELECT meeting_id, segment_ids, duplicate_of FROM meetings ORDER BY meeting_id"
        ).fetchall()
        assert meetings == [
            (meeting_id, [f"{meeting_id}#s01"], None)
            for meeting_id in (WEEKLY_SYNC.stem, PRODUCT_REVIEW.stem, INCIDENT_RETRO.stem)
        ]
        # Every utterance's segment_id names a segment of its own meeting.
        assert conn.execute("""
            SELECT count(*) FROM utterances AS u JOIN meetings AS m USING (meeting_id)
            WHERE NOT list_contains(m.segment_ids, u.segment_id)
        """).fetchone() == (0,)
        assert conn.execute("""
            SELECT count(*) FROM segments AS s
            LEFT JOIN meetings AS m ON m.meeting_id = s.meeting_id
            WHERE m.meeting_id IS NULL
        """).fetchone() == (0,)
        assert conn.execute("""
            SELECT count(*) FROM utterances AS u
            LEFT JOIN segments AS s ON s.segment_id = u.segment_id AND s.meeting_id = u.meeting_id
            WHERE s.segment_id IS NULL
        """).fetchone() == (0,)
        assert conn.execute(
            "SELECT DISTINCT item_type FROM terms ORDER BY item_type"
        ).fetchall() == [("meeting",), ("segment",), ("utterance",), ("window",)]
        assert conn.execute("""
            SELECT count(*) FROM term_docs AS d
            LEFT JOIN (SELECT DISTINCT item_type, item_id FROM terms) AS t
                USING (item_type, item_id)
            WHERE t.item_id IS NULL
        """).fetchone() == (0,)
        (metadata,) = conn.execute(
            "SELECT metadata FROM meetings WHERE meeting_id = ?", [WEEKLY_SYNC.stem]
        ).fetchone()
    # D-03: meetings.metadata holds the reader's header lines (SRC-008).
    assert metadata == list(read_transcript(WEEKLY_SYNC).header)
    assert metadata


def test_ingest_folder_in_order_leaves_bm25_and_other_files_alone(tmp_path):
    data = tmp_path / "data"
    shutil.copytree(DATA_DIR, data)
    (data / "nested").mkdir()
    shutil.copyfile(PRODUCT_REVIEW, data / "nested" / "ignored.rst")
    (data / "README.rst").write_text("unrelated\n", encoding="utf-8")
    (data / "ignored.TXT").write_text("not a transcript\n", encoding="utf-8")
    (data / "folder.vtt").mkdir()

    destination = tmp_path / "index"
    destination.mkdir()
    unrelated = destination / "notes.txt"
    unrelated.write_bytes(b"leave these bytes alone\n")
    index = destination / "index.json"
    index_before = b"legacy index bytes"
    index.write_bytes(index_before)

    result = run_mnv(tmp_path, "ingest", "data", "--embedder", "hash", "--store", "index")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    # Meeting lines in file-name order; per-meeting counts are checked in the store by
    # test_ingest_sample_writes_format_2_store.
    assert result.stdout.splitlines() == [*SAMPLE_LINES, "saved: index/layers.duckdb"]
    assert index.read_bytes() == index_before
    assert unrelated.read_bytes() == b"leave these bytes alone\n"
    assert sorted(p.name for p in destination.iterdir()) == [
        "index.json",
        "layers.duckdb",
        "notes.txt",
    ]


def test_ingest_vtt_in_custom_store(tmp_path):
    source = tmp_path / "incident-retro.vtt"
    raw = b"\xef\xbb\xbf" + INCIDENT_RETRO.read_bytes()
    source.write_bytes(raw)

    result = run_mnv(
        tmp_path, "ingest", source.name, "--store", "custom/store", "--embedder", "hash"
    )

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout == (
        "incident-retro: 6 utterances, 1 windows, 1 segments\n"
        "saved: custom/store/layers.duckdb\n"
    )
    assert not (tmp_path / "index").exists()
    with duckdb.connect(str(tmp_path / "custom/store/layers.duckdb"), read_only=True) as conn:
        assert conn.execute("""
            SELECT meeting_id, title, date, source_file, source_sha256 FROM meetings
        """).fetchall() == [
            (
                "incident-retro",
                "incident-retro",
                None,
                "incident-retro.vtt",
                sha256(raw).hexdigest(),
            )
        ]


def snapshot(db_path: Path) -> dict:
    with duckdb.connect(str(db_path), read_only=True) as conn:
        return {
            table: conn.execute(f"SELECT * FROM {table} ORDER BY ALL").fetchall()
            for table in (
                "store_info", "meetings", "segments", "windows", "utterances", "terms", "term_docs"
            )
        }


def test_ingest_sample_twice_preserves_all_rows(tmp_path):
    initial = run_mnv(tmp_path, "ingest", str(DATA_DIR), "--embedder", "hash")
    assert initial.returncode == 0, initial.stderr
    database = tmp_path / "mnv-home" / "layers.duckdb"
    before = snapshot(database)

    repeated = run_mnv(tmp_path, "ingest", str(DATA_DIR), "--embedder", "hash")

    assert repeated.returncode == 0, repeated.stderr
    assert repeated.stderr == ""
    assert repeated.stdout.splitlines() == [
        "2026-11-03-weekly-sync: unchanged",
        "2026-11-10-product-review: unchanged",
        "2026-11-17-incident-retro: unchanged",
        f"saved: {(tmp_path / 'mnv-home/layers.duckdb').as_posix()}",
    ]
    assert snapshot(database) == before


def test_ingest_with_conflicting_backend_names_both_identities(tmp_path):
    initial = run_mnv(tmp_path, "ingest", str(DATA_DIR), "--embedder", "hash")
    assert initial.returncode == 0, initial.stderr
    database = tmp_path / "mnv-home" / "layers.duckdb"
    before = snapshot(database)

    conflict = run_mnv(tmp_path, "ingest", str(DATA_DIR), "--embedder", "model2vec")

    assert conflict.returncode == 1, conflict.stderr
    assert conflict.stdout == ""
    (diagnostic,) = conflict.stderr.splitlines()
    assert HashEmbedder.name in diagnostic
    assert Model2VecEmbedder.name in diagnostic
    assert diagnostic.endswith(f"run mnv rebuild --store {database.parent}")
    assert snapshot(database) == before


@pytest.mark.parametrize("populated", [False, True], ids=["fresh", "populated"])
@pytest.mark.parametrize(
    "case",
    ["missing", "empty", "unsupported", "readme", "no-utterances", "mixed", "utf8", "database", "duplicate-id"],
)
def test_bad_input_leaves_no_partial_import(tmp_path, case, populated):
    destination = tmp_path / "store"
    destination.mkdir()
    (destination / "notes.txt").write_bytes(b"keep this\n")
    database = destination / "layers.duckdb"
    if populated:
        initial = run_mnv(
            tmp_path, "ingest", str(PRODUCT_REVIEW), "--store", "store", "--embedder", "hash"
        )
        assert initial.returncode == 0, initial.stderr
        before = snapshot(database)

    env = None
    batch = tmp_path / "batch"
    batch.mkdir()
    if case == "missing":
        source = batch / "missing.txt"
        detail = "missing.txt"
    elif case == "empty":
        source = batch
        detail = "no transcripts of an accepted type"
    elif case in ("unsupported", "readme"):
        source = batch / ("README.md" if case == "readme" else "README.rst")
        shutil.copyfile(PRODUCT_REVIEW, source)
        detail = source.name
    elif case == "duplicate-id":
        source = batch
        shutil.copyfile(PRODUCT_REVIEW, batch / "sync.txt")
        shutil.copyfile(INCIDENT_RETRO, batch / "sync.vtt")
        detail = "duplicate meeting id: sync"
    elif case == "no-utterances":
        source = batch / "empty.txt"
        source.write_text("# private transcript body\n", encoding="utf-8")
        # SRC-009: the reader refuses a file with zero utterances and names it.
        detail = "cannot read empty.txt: no utterances"
    else:
        source = batch
        shutil.copyfile(INCIDENT_RETRO, batch / "a-valid.vtt")
        if case == "database":
            # 35-D15 and WR-05 bound every time to 9 hour digits, so no time can overflow.
            # Whisper JSON is read from any file (SRC-005) and may hold a lone surrogate escape,
            # which DuckDB cannot store as UTF-8. The reader replaces it, so this process turns
            # the replacement off to make the database write fail.
            patch = tmp_path / "patch"
            patch.mkdir()
            (patch / "sitecustomize.py").write_text(
                "import re\nimport mnv.markdown\n"
                "mnv.markdown.LONE_SURROGATE_RE = re.compile('(?!)')\n",
                encoding="utf-8",
            )
            env = {**os.environ, "PYTHONPATH": str(patch)}
            (batch / "z-invalid.vtt").write_text(
                '{"segments": [{"start": 1, "end": 2, '
                '"speaker": "A", "text": "private transcript body \\ud800"}]}\n',
                encoding="utf-8",
            )
            detail = "cannot write layer store"
        else:
            invalid = (
                b"# private transcript body\n"
                if case == "mixed"
                else b"private transcript body\xff"
            )
            (batch / "z-invalid.txt").write_bytes(invalid)
            detail = "z-invalid.txt"

    result = run_mnv(
        tmp_path, "ingest", str(WEEKLY_SYNC), str(source), "--store", "store", "--embedder", "hash", env=env
    )

    assert result.returncode == 1, result.stderr
    assert result.stdout == ""
    (diagnostic,) = result.stderr.splitlines()
    assert diagnostic.startswith("mnv: error: ")
    assert detail in diagnostic
    assert "private transcript body" not in diagnostic
    assert (destination / "notes.txt").read_bytes() == b"keep this\n"
    if populated:
        assert snapshot(database) == before
        assert {p.name for p in destination.iterdir()} == {"layers.duckdb", "notes.txt"}
    else:
        assert not database.exists()
        assert {p.name for p in destination.iterdir()} == {"notes.txt"}


def test_nested_same_names(tmp_path):
    database = tmp_path / "store/layers.duckdb"
    for folder, word in (("a", "budget"), ("b", "quartz")):
        source = tmp_path / "batch" / folder / "standup.txt"
        source.parent.mkdir(parents=True)
        source.write_text(f"Ada: Review the {word} today.\n")
    shutil.copyfile(PRODUCT_REVIEW, tmp_path / "review.txt")
    (tmp_path / "other").mkdir()
    shutil.copyfile(INCIDENT_RETRO, tmp_path / "other/retro.vtt")
    args = ["batch", "other", "review.txt", "batch/a", "batch/b/standup.txt"]

    def ingest(*paths):
        result = run_mnv(tmp_path, "ingest", *paths, "--store", "store", "--embedder", "hash")
        assert result.returncode == 0, result.stderr
        return result.stdout.splitlines()

    first = ingest(*args)
    before = snapshot(database)
    suffix = sha256(b"b/standup.txt").hexdigest()[:8]
    second = f"standup-{suffix}"
    ids = ["retro", "review", "standup", second]
    assert [line.split(":")[0] for line in first[:-1]] == ids
    assert sorted(row[0] for row in before["meetings"]) == ids
    assert {row[1]: row[9] for row in before["utterances"] if row[1].startswith("standup")} == {
        "standup": "Review the budget today.", second: "Review the quartz today."
    }
    assert ingest(*reversed(args)) == [*(f"{name}: unchanged" for name in ids), first[-1]]
    assert snapshot(database) == before
    (tmp_path / "batch/b/standup.txt").write_text("Ada: Review the sapphire today.\n")
    edited = ingest("batch")
    assert edited[:2] == ["standup: unchanged", first[-2]]
    after = snapshot(database)
    assert sorted(row[0] for row in after["meetings"]) == ids
    assert after["store_info"] == before["store_info"]
    assert {row[2] for row in before["terms"]} >= {"budget", "quartz"}
    assert {row[2] for row in after["terms"]} >= {"budget", "sapphire"}
    assert "quartz" not in {row[2] for row in after["terms"]}
    assert [row for row in before["utterances"] if row[1] != second] == [
        row for row in after["utterances"] if row[1] != second
    ]


# Each row checks the first import and its repeat.
@pytest.mark.parametrize(("known", "same", "location", "action"), [
    (True, True, "same", "unchanged"),
    (True, True, "other", "new"),
    (True, True, "nested", "new"),
    (True, False, "same", "replace"),
    (True, False, "other", "new"),
    (True, False, "nested", "new"),
    (False, True, "same", "unchanged"),
    (False, True, "other", "unchanged"),
    (False, True, "nested", "unchanged"),
    (False, False, "same", "warn"),
    (False, False, "other", "warn"),
    (False, False, "nested", "warn"),
])
def test_import_identity(tmp_path, known, same, location, action):
    (tmp_path / "mnv.yaml").write_text("language: {mode: multilingual}")
    original = tmp_path / "original/brief.txt"
    original.parent.mkdir()
    original.write_text("Ada: Previous status report.\n")
    args = ("ingest", "--embedder", "hash")
    assert run_mnv(tmp_path, *args, "original").returncode == 0
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"
    if not known:
        with duckdb.connect(str(database)) as conn:
            conn.execute("DELETE FROM store_info WHERE key = 'ingest_source:brief'")
            conn.execute("DROP TABLE active_sources")
    before = snapshot(database)
    folder = "original" if location == "same" else "incoming"
    relative = "team/brief.txt" if location == "nested" else "brief.txt"
    source = tmp_path / folder / relative
    source.parent.mkdir(parents=True, exist_ok=True)
    text = "Previous status report." if same else "Updated status report."
    source.write_text(f"Ada: {text}\n")
    result = run_mnv(tmp_path, *args, folder)
    assert result.returncode == 0, result.stderr
    meeting_id = "brief"
    if action in ("new", "warn"):
        meeting_id += "-" + sha256(relative.encode()).hexdigest()[:8]
    if action == "warn":
        warning, = result.stderr.splitlines()
        assert "brief" in warning.replace(meeting_id, "")
        assert meeting_id in warning and "removed" in warning
        assert "mnv remove brief --store" in warning
    else:
        assert not result.stderr
    if action == "unchanged":
        assert "brief: unchanged" in result.stdout.splitlines()
    after = snapshot(database)
    expected = {meeting_id: text}
    if action in ("new", "warn"):
        expected["brief"] = "Previous status report."
    assert {row[1]: row[9] for row in after["utterances"]} == expected
    assert len(after["meetings"]) == len(expected)
    assert dict(after["store_info"])["ingest_source:" + meeting_id] == sha256(
        os.fsencode(source.resolve())
    ).hexdigest()
    if action == "unchanged":
        assert all(after[key] == before[key] for key in before if key != "store_info")
    repeat = run_mnv(tmp_path, *args, folder)
    assert repeat.returncode == 0 and not repeat.stderr
    assert repeat.stdout.splitlines()[0] == f"{meeting_id}: unchanged"
    assert snapshot(database) == after


def test_seven_folders_with_identical_relative_paths(tmp_path):
    (tmp_path / "mnv.yaml").write_text("language: {mode: multilingual}")
    folders = [f"project{i}" for i in range(7)]
    args = ("ingest", "--embedder", "hash")
    ids = []
    for folder in folders:
        source = tmp_path / folder / "notes/standup.txt"
        source.parent.mkdir(parents=True)
        source.write_text(f"Ada: Update for {folder}.\n")
        result = run_mnv(tmp_path, *args, folder)
        assert result.returncode == 0, result.stderr
        ids.append(result.stdout.split(":")[0])
    assert len(set(ids)) == 7
    assert ids[:2] == ["standup", "standup-" + sha256(b"notes/standup.txt").hexdigest()[:8]]
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"
    before = snapshot(database)
    assert len(before["meetings"]) == 7
    for folder, meeting_id in reversed(list(zip(folders, ids))):
        repeat = run_mnv(tmp_path, *args, folder)
        assert repeat.stdout.splitlines()[0] == f"{meeting_id}: unchanged"
    batch = run_mnv(tmp_path, *args, *reversed(folders))
    assert sorted(batch.stdout.splitlines()[:-1]) == sorted(f"{key}: unchanged" for key in ids)
    assert snapshot(database) == before


@pytest.mark.parametrize("paths", [
    ("batch/team.txt", "batch/team.vtt"), ("batch/team.vtt", "batch/team.txt"), ("batch",),
], ids=["txt-vtt", "vtt-txt", "folder"])
@pytest.mark.parametrize("stored", [
    (), ("team.txt",), ("team.vtt",), ("team.txt", "team.vtt"), ("team.vtt", "team.txt"),
], ids=["both-new", "txt-stored", "vtt-stored", "both-stored", "both-stored-vtt-first"])
def test_same_name_with_another_type(tmp_path, stored, paths):
    batch = tmp_path / "batch"
    batch.mkdir()
    shutil.copyfile(PRODUCT_REVIEW, batch / "team.txt")
    shutil.copyfile(INCIDENT_RETRO, batch / "team.vtt")
    args = ("ingest", "--embedder", "hash")
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"
    ids = {}
    for name in stored:
        alone = run_mnv(tmp_path, *args, f"batch/{name}")
        assert alone.returncode == 0 and not alone.stderr
        ids[name] = alone.stdout.split(":")[0]
    if stored:
        before = snapshot(database)
        suffixes = ["", *("-" + sha256(name.encode()).hexdigest()[:8] for name in stored[1:])]
        assert list(ids.values()) == ["team" + suffix for suffix in suffixes]

    result = run_mnv(tmp_path, *args, *paths)

    if len(stored) == 2:
        assert result.returncode == 0 and not result.stderr
        assert result.stdout.splitlines()[:-1] == [f"{ids[name]}: unchanged" for name in ("team.txt", "team.vtt")]
    else:
        assert result.returncode == 1 and not result.stdout
        (diagnostic,) = result.stderr.splitlines()
        new = {"team.txt", "team.vtt"} - set(stored)
        detail = f" (new: {new.pop()})" if stored else ""
        assert diagnostic.startswith(f"mnv: error: duplicate meeting id: team{detail}. ")
    if stored:
        assert snapshot(database) == before
    else:
        assert not database.exists()


def test_existing_stem_survives_nested_ingest(tmp_path):
    (tmp_path / "standup.txt").write_text("Ada: Previous status report.\n")
    (tmp_path / "batch/a").mkdir(parents=True)
    (tmp_path / "batch/a/standup.txt").write_text("Bob: Next project update.\n")
    for path in ("standup.txt", "batch"):
        result = run_mnv(tmp_path, "ingest", path, "--embedder", "hash")
        assert result.returncode == 0, result.stderr
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"
    with duckdb.connect(str(database), read_only=True) as conn:
        assert conn.execute("SELECT meeting_id, text FROM utterances ORDER BY meeting_id").fetchall() == [
            ("standup", "Previous status report."),
            ("standup-" + sha256(b"a/standup.txt").hexdigest()[:8], "Next project update."),
        ]


def test_file_link_and_target_keep_separate_ids(tmp_path):
    folder = tmp_path / "batch"
    folder.mkdir()
    shutil.copyfile(PRODUCT_REVIEW, folder / "target.txt")
    (folder / "alias.txt").symlink_to("target.txt")
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"

    first = run_mnv(tmp_path, "ingest", "batch", "--embedder", "hash")
    assert first.returncode == 0, first.stderr
    before = snapshot(database)
    assert [row[0] for row in before["meetings"]] == ["alias", "target"]

    second = run_mnv(tmp_path, "ingest", "batch", "--embedder", "hash")
    assert second.returncode == 0, second.stderr
    assert second.stdout.splitlines()[:2] == ["alias: unchanged", "target: unchanged"]
    assert snapshot(database) == before


@pytest.mark.parametrize("link", ["a-link", "z-link"])
def test_folder_link_inside_root_is_not_skipped(tmp_path, link):
    folder = tmp_path / "batch/middle"
    folder.mkdir(parents=True)
    shutil.copyfile(PRODUCT_REVIEW, folder / "safe.txt")
    (tmp_path / "batch" / link).symlink_to("middle", target_is_directory=True)
    for status in ("9 utterances, 1 windows, 1 segments", "unchanged"):
        result = run_mnv(tmp_path, "ingest", "batch", "--embedder", "hash")
        assert result.returncode == 0, result.stderr
        assert result.stdout.splitlines()[:-1] == [f"safe: {status}"]


@pytest.mark.skipif(os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() == 0, reason="needs folder modes")
def test_unreadable_subfolder_is_named(tmp_path):
    locked = tmp_path / "batch/locked"
    locked.mkdir(parents=True)
    shutil.copyfile(PRODUCT_REVIEW, tmp_path / "batch/safe.txt")
    locked.chmod(0)
    try:
        result = run_mnv(tmp_path, "ingest", "batch", "--embedder", "hash")
    finally:
        locked.chmod(0o700)
    assert result.returncode == 1 and not result.stdout
    (diagnostic,) = result.stderr.splitlines()
    assert "cannot access transcripts at batch/locked: Permission denied" in diagnostic
    assert not (Path(os.environ["MNV_HOME"]) / "layers.duckdb").exists()


@pytest.mark.parametrize("typed", ["Notes", "notes/Brief.txt", "NOTES/BRIEF.txt"])
def test_other_letter_case_is_the_same_file(tmp_path, typed):
    source = tmp_path / "notes/brief.txt"
    source.parent.mkdir()
    source.write_text("Ada: Previous status.\n")
    if not (tmp_path / typed).exists():
        pytest.skip("the file system tells the two names apart")
    args = ("ingest", "--embedder", "hash")
    assert run_mnv(tmp_path, *args, "notes").returncode == 0
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"
    before = snapshot(database)
    assert run_mnv(tmp_path, *args, typed).stdout.splitlines()[0] == "brief: unchanged"
    assert snapshot(database) == before

    source.write_text("Ada: Updated status.\n")
    edited = run_mnv(tmp_path, *args, typed)
    assert edited.returncode == 0 and not edited.stderr
    assert edited.stdout.startswith("brief: 1 utterances")
    after = snapshot(database)
    assert [(row[1], row[9]) for row in after["utterances"]] == [("brief", "Updated status.")]
    assert after["store_info"] == before["store_info"]
    assert run_mnv(tmp_path, *args, "notes").stdout.splitlines()[0] == "brief: unchanged"


# The file with the old text sorts after the new one in the first row, before it in the second.
@pytest.mark.parametrize(("old", "new"), [
    ("r/standup.txt", "r/2025/standup.txt"), ("r/2025/standup.txt", "r/standup.txt"),
])
@pytest.mark.parametrize("batch", ["folder", "old-first", "new-first"])
def test_old_row_is_claimed_before_the_note(tmp_path, old, new, batch):
    (tmp_path / "r/2025").mkdir(parents=True)
    (tmp_path / old).write_text("Ada: Previous status.\n")
    args = ("ingest", "--embedder", "hash")
    assert run_mnv(tmp_path, *args, old).returncode == 0
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"
    with duckdb.connect(str(database)) as conn:
        conn.execute("DELETE FROM store_info WHERE key = 'ingest_source:standup'")
        conn.execute("DROP TABLE active_sources")
    (tmp_path / new).write_text("Ada: Another status.\n")
    paths = {"folder": ["r"], "old-first": [old, new], "new-first": [new, old]}[batch]

    result = run_mnv(tmp_path, *args, *paths)

    assert result.returncode == 0 and not result.stderr
    assert "standup: unchanged" in result.stdout.splitlines()
    after = snapshot(database)
    texts = {row[1]: row[9] for row in after["utterances"]}
    assert len(texts) == 2 and texts.pop("standup") == "Previous status."
    assert list(texts.values()) == ["Another status."]
    repeat = run_mnv(tmp_path, *args, *paths)
    assert repeat.stdout.count(": unchanged") == 2 and not repeat.stderr
    assert snapshot(database) == after


def test_nested_links_stay_inside_root(tmp_path):
    folder = tmp_path / "batch/team"
    folder.mkdir(parents=True)
    shutil.copyfile(PRODUCT_REVIEW, folder / "safe.txt")
    shutil.copyfile(INCIDENT_RETRO, tmp_path / "outside.txt")
    (folder / "escape").symlink_to(tmp_path, target_is_directory=True)
    (folder / "loop").symlink_to(folder.parent, target_is_directory=True)
    result = run_mnv(tmp_path, "ingest", "batch", "--embedder", "hash")
    assert result.returncode == 0, result.stderr
    assert "skipped" in result.stdout and "escape" in result.stdout
    # The files behind this link are stored, so it is not reported.
    assert "loop" not in result.stdout
    database = Path(os.environ["MNV_HOME"]) / "layers.duckdb"
    assert [row[0] for row in snapshot(database)["meetings"]] == ["safe"]


def test_ingest_accepted_types_from_folder(tmp_path):
    """STO-001 with SRC-002: every accepted file, in file-name order."""
    batch = tmp_path / "batch"
    batch.mkdir()
    for name in ("numbered.srt", "whisper.json", "document.docx"):
        shutil.copyfile(WHISPER_JSON.with_name(name), batch / name)
    # Valid transcripts under names SRC-002 refuses: a wrongly read one adds a meeting line.
    for name in ("README.rst", ".hidden.txt", "notes.TXT"):
        shutil.copyfile(PRODUCT_REVIEW, batch / name)
    (batch / "nested").mkdir()
    shutil.copyfile(PRODUCT_REVIEW, batch / "nested" / "inner.txt")

    (tmp_path / "mnv.yaml").write_text("language: {mode: multilingual}")
    result = run_mnv(tmp_path, "ingest", "batch", "--store", "store", "--embedder", "hash")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "document: 2 utterances, 1 windows, 1 segments",
        "inner: 9 utterances, 1 windows, 1 segments",
        "numbered: 4 utterances, 1 windows, 1 segments",
        "whisper: 3 utterances, 1 windows, 1 segments",
        "saved: store/layers.duckdb",
    ]
    with duckdb.connect(str(tmp_path / "store" / "layers.duckdb"), read_only=True) as conn:
        assert conn.execute(
            "SELECT meeting_id, source_file FROM meetings ORDER BY meeting_id"
        ).fetchall() == [
            ("document", "document.docx"),
            ("inner", "inner.txt"),
            ("numbered", "numbered.srt"),
            ("whisper", "whisper.json"),
        ]


@pytest.mark.parametrize("name", [".hidden.txt", "README.rst", ".DS_Store", "notes.pdf", "notes.md"])
def test_ingest_refuses_leading_dot_and_unaccepted_file(tmp_path, name):
    """SRC-002 named directly: one error line, and no store is created."""
    shutil.copyfile(PRODUCT_REVIEW, tmp_path / name)

    result = run_mnv(tmp_path, "ingest", name, "--store", "store", "--embedder", "hash")

    assert result.returncode == 1, result.stderr
    assert result.stdout == ""
    (diagnostic,) = result.stderr.splitlines()
    assert diagnostic == f"mnv: error: not an accepted transcript type: {name}. Check the input path and file permissions."
    assert not (tmp_path / "store").exists()


def test_ingest_adds_new_meeting_to_existing_store(tmp_path):
    initial = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW), "--embedder", "hash")
    assert initial.returncode == 0, initial.stderr

    added = run_mnv(tmp_path, "ingest", str(INCIDENT_RETRO), "--embedder", "hash")

    assert added.returncode == 0, added.stderr
    assert added.stderr == ""
    assert added.stdout == (
        "2026-11-17-incident-retro: 6 utterances, 1 windows, 1 segments\n"
        f"saved: {(tmp_path / 'mnv-home/layers.duckdb').as_posix()}\n"
    )
    rows = snapshot(tmp_path / "mnv-home" / "layers.duckdb")
    assert [row[0] for row in rows["meetings"]] == [PRODUCT_REVIEW.stem, INCIDENT_RETRO.stem]
    assert len(rows["utterances"]) == 15


def test_ingest_reads_utf16_with_bom(tmp_path):
    """SRC-007: a UTF-16 file with a byte order mark is read like UTF-8."""
    source = tmp_path / "sync.txt"
    source.write_bytes("[00:00:04] Ada: budget review\n".encode("utf-16"))

    result = run_mnv(tmp_path, "ingest", source.name, "--embedder", "hash")

    assert result.returncode == 0, result.stderr
    assert result.stdout == (
        "sync: 1 utterances, 1 windows, 1 segments\n"
        "translations failed: 0, unsupported: 0, too short: 1\n"
        f"saved: {(tmp_path / 'mnv-home/layers.duckdb').as_posix()}\n"
    )
    with duckdb.connect(str(tmp_path / "mnv-home" / "layers.duckdb"), read_only=True) as conn:
        assert conn.execute("SELECT speaker, start_seconds, text FROM utterances").fetchall() == [
            ("Ada", 4, "budget review")
        ]


def test_blank_only_file_is_refused_by_name(tmp_path):
    """SRC-009: zero utterances is an error that names the file (35-D07)."""
    source = tmp_path / "blank.txt"
    source.write_text("\n   \n\t\n", encoding="utf-8")

    result = run_mnv(tmp_path, "ingest", source.name, "--embedder", "hash")

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: cannot read blank.txt: no utterances. Check the input path and file permissions."]
    assert not (tmp_path / "mnv-home" / "layers.duckdb").exists()


@pytest.mark.parametrize(
    ("key", "value"), [("dimension", "42"), ("format_version", "1"), ("format_version", "3")]
)
def test_existing_store_rejects_incompatible_metadata(tmp_path, key, value):
    initial = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW), "--embedder", "hash")
    assert initial.returncode == 0, initial.stderr
    database = tmp_path / "mnv-home" / "layers.duckdb"
    with duckdb.connect(str(database)) as conn:
        conn.execute("UPDATE store_info SET value = ? WHERE key = ?", [value, key])
    before = snapshot(database)

    result = run_mnv(tmp_path, "ingest", str(INCIDENT_RETRO), "--embedder", "hash")

    assert result.returncode == 1, result.stderr
    assert result.stdout == ""
    (diagnostic,) = result.stderr.splitlines()
    assert diagnostic.startswith("mnv: error: ")
    if key == "format_version":
        assert diagnostic == (
            f"mnv: error: unsupported layer store format {value}: delete {database.as_posix()} "
            "and rebuild it with mnv ingest"
        )
        # STO-001 "An old store": the line says to delete and rebuild the store.
        assert f"format {value}" in diagnostic
        assert "delete" in diagnostic
        assert "rebuild" in diagnostic
    assert snapshot(database) == before


@pytest.mark.parametrize(
    ("environment", "option", "exit_code"),
    [
        pytest.param("hash", None, 0, id="environment-hash"),
        pytest.param("model2vec", "hash", 0, id="explicit-hash-override"),
        pytest.param("hash", "model2vec", 1, id="explicit-model2vec-override"),
        pytest.param(None, None, 1, id="default-model2vec"),
        pytest.param("hash", "bert", 2, id="invalid-option"),
    ],
)
def test_installed_ingest_selects_embedder_offline(tmp_path, environment, option, exit_code):
    cache = tmp_path / "empty-cache"
    cache.mkdir()
    env = {
        **os.environ,
        "HF_HUB_OFFLINE": "1",
        "HF_HOME": str(cache),
        "HF_HUB_CACHE": str(cache),
        "HUGGINGFACE_HUB_CACHE": str(cache),
    }
    if environment is None:
        env.pop("MNV_EMBEDDER", None)
    else:
        env["MNV_EMBEDDER"] = environment
    options = ["--embedder", option] if option is not None else []

    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW), *options, env=env)

    database = tmp_path / "mnv-home" / "layers.duckdb"
    assert result.returncode == exit_code, result.stderr
    if exit_code == 0:
        assert result.stderr == ""
        with duckdb.connect(str(database), read_only=True) as conn:
            identity = conn.execute("SELECT value FROM store_info WHERE key = 'embedder'").fetchone()
            assert identity == ("hash-256-v1",)
    else:
        assert result.stdout == ""
        assert not database.exists()
        if exit_code == 1:
            (diagnostic,) = result.stderr.splitlines()
            assert diagnostic == "mnv: error: Could not load minishlab/potion-base-8M. Check the model cache and retry."
        else:
            assert "Check mnv ingest --help." in result.stderr
            assert "invalid choice: 'bert'" in result.stderr


@pytest.mark.parametrize(
    ("configured", "environment", "option"),
    [
        pytest.param("{type: hash}", None, [], id="configured-hash"),
        pytest.param("off", "hash", [], id="environment-wins"),
        pytest.param("off", "model2vec", ["--embedder", "hash"], id="option-wins"),
    ],
)
def test_configured_ingest_selection(tmp_path, monkeypatch, configured, environment, option):
    monkeypatch.delenv("MNV_EMBEDDER")
    if environment is not None:
        monkeypatch.setenv("MNV_EMBEDDER", environment)
    (tmp_path / "selected.yaml").write_text(f"models: {{embed: {configured}}}\n", encoding="utf-8")
    (tmp_path / "sample.txt").write_text("[00:00:01] Ada: synthetic billing test\n", encoding="utf-8")

    result = run_mnv(tmp_path, "--config", "selected.yaml", "ingest", "sample.txt", *option)

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    database = tmp_path / "mnv-home" / "layers.duckdb"
    with duckdb.connect(str(database), read_only=True) as conn:
        assert conn.execute("SELECT value FROM store_info WHERE key = 'embedder'").fetchone() == (
            HashEmbedder.name,
        )

    monkeypatch.delenv("MNV_EMBEDDER", raising=False)
    (tmp_path / "mnv.yaml").write_text("models: {embed: off}\n", encoding="utf-8")
    result = run_mnv(tmp_path, "semantic", "billing", "--layer", "utterance")
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    assert "sample#u0001" in result.stdout


@pytest.mark.parametrize(("environment", "option", "credential", "remote"), [
    (None, None, False, True),
    ("openai", None, False, True),
    ("hash", "openai", False, True),
    ("synthetic-ingest-key", None, True, True),
    ("hash", None, False, False),
    ("openai", "hash", False, False),
])
def test_ingest_configured_openai_store(
    tmp_path, monkeypatch, capsys, openai_transport, environment, option, credential, remote
):
    monkeypatch.delenv("MNV_EMBEDDER")
    if environment is not None:
        monkeypatch.setenv("MNV_EMBEDDER", environment)
    source = tmp_path / "sample.txt"
    source.write_text("# Recap\n[00:00:01] Ada: Billing fixed tickets\n", encoding="utf-8")
    config = tmp_path / "selected.yaml"
    config.write_text(
        "models:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: synthetic:small\n"
        "    document_prefix: 'doc: '\n    max_input_chars: 24\n"
        + ("    api_key_env: MNV_EMBEDDER\n" if credential else ""),
        encoding="utf-8",
    )

    def response():
        return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0, 3, 4]}]})

    fake = openai_transport(*(response() for _ in range(4 if remote else 0)))
    client = httpx.Client

    def mock_client(**kwargs):
        kwargs["transport"] = fake.transport
        return client(**kwargs)

    monkeypatch.setattr(httpx, "Client", mock_client)
    store_dir = tmp_path / "index"
    args = ["--config", str(config), "ingest", str(source), "--store", str(store_dir)]
    if option is not None:
        args.extend(["--embedder", option])

    assert main(args) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert "synthetic-ingest-key" not in captured.out
    expected_output = ["sample: 1 utterances, 1 windows, 1 segments"]
    if remote:
        expected_output.append("truncated inputs: 3")
    assert captured.out.splitlines() == [*expected_output, f"saved: {store_dir / 'layers.duckdb'}"]

    expected_width = 3 if remote else 256
    expected_name = "openai:synthetic:small:3" if remote else HashEmbedder.name
    with duckdb.connect(str(store_dir / "layers.duckdb"), read_only=True) as conn:
        assert dict(conn.execute("SELECT key, value FROM store_info").fetchall()) == {
            "translation_policy:sample": TRANSLATION_POLICY,
            "ingest_source:sample": sha256(bytes(source.resolve())).hexdigest(),
            "embedder": expected_name,
            "dimension": str(expected_width),
            "format_version": "2",
            "language.mode": "english",
            "query_prefix": "",
            "document_prefix": "doc: " if remote else "",
        }
        for table in ("utterances", "windows", "segments", "meetings"):
            (width, vector) = conn.execute(f"SELECT typeof(embedding), embedding FROM {table}").fetchone()
            assert width == f"FLOAT[{expected_width}]"
            if remote:
                assert vector == pytest.approx((0, 0.6, 0.8))

    if remote:
        assert [request["body"]["input"] for request in fake.requests] == [
            ["dimension probe"],
            ["doc: Billing fixed"],
            # LAY-005: the window input is its header, a newline and its text, cut at 24.
            ["doc: Recap | no date |"],
            ["doc: Recap. Billing"],
        ]
        assert all(request["path"] == "/v1/embeddings" for request in fake.requests)
        assert all(request["body"]["model"] == "synthetic:small" for request in fake.requests)
        assert all(request["authorized"] is credential for request in fake.requests)
    else:
        assert fake.requests == []


@pytest.mark.parametrize("changed", [False, True], ids=["unchanged", "changed"])
def test_ingest_refuses_changed_prefix_with_one_line(
    tmp_path, monkeypatch, capsys, openai_transport, changed
):
    """STO-002 "A different prefix", ticket check 5: one line, no provider request."""
    monkeypatch.delenv("MNV_EMBEDDER")
    source = tmp_path / "sample.txt"
    source.write_text("[00:00:01] Ada: Billing fixed tickets\n", encoding="utf-8")
    role = (
        "models:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: synthetic:small\n"
        "    query_prefix: 'query: '\n"
    )
    built = tmp_path / "built.yaml"
    built.write_text(role + "    document_prefix: 'passage: '\n", encoding="utf-8")
    # Both fakes wrap the real class; a patch built on a patched class would hide requests.
    client = httpx.Client

    def use_transport(*responses):
        fake = openai_transport(*responses)

        def mock_client(**kwargs):
            kwargs["transport"] = fake.transport
            return client(**kwargs)

        monkeypatch.setattr(httpx, "Client", mock_client)
        return fake

    use_transport(*(
        httpx.Response(200, json={"data": [{"index": 0, "embedding": [0, 3, 4]}]})
        for _ in range(4)
    ))
    store_dir = tmp_path / "index"
    database = store_dir / "layers.duckdb"
    assert main(["--config", str(built), "ingest", str(source), "--store", str(store_dir)]) == 0
    capsys.readouterr()
    before = snapshot(database)
    digest = sha256(database.read_bytes()).hexdigest()
    if changed:
        source.write_text("[00:00:01] Ada: Billing reopened tickets\n", encoding="utf-8")
    changed_config = tmp_path / "changed.yaml"
    changed_config.write_text(role + "    document_prefix: 'doc: '\n", encoding="utf-8")
    fake = use_transport()

    assert (
        main(["--config", str(changed_config), "ingest", str(source), "--store", str(store_dir)])
        == 1
    )
    captured = capsys.readouterr()
    assert captured.out == ""
    (diagnostic,) = captured.err.splitlines()
    assert "document_prefix" in diagnostic
    assert "'passage: '" in diagnostic
    assert "'doc: '" in diagnostic
    assert fake.requests == []
    assert snapshot(database) == before
    assert sha256(database.read_bytes()).hexdigest() == digest


@pytest.mark.parametrize("models", ["{embed: off}", "{}"], ids=["off", "omitted"])
def test_disabled_embed_role_preserves_store_state(tmp_path, monkeypatch, models):
    monkeypatch.delenv("MNV_EMBEDDER")
    (tmp_path / "mnv.yaml").write_text(f"models: {models}\n", encoding="utf-8")
    source = tmp_path / "sample.txt"
    source.write_text("[00:00:01] Ada: synthetic billing test\n", encoding="utf-8")
    initial = run_mnv(tmp_path, "ingest", source.name, "--embedder", "hash")
    assert initial.returncode == 0, initial.stderr
    source.write_text("[00:00:01] Ada: different synthetic billing text\n", encoding="utf-8")
    store = tmp_path / "mnv-home"
    before = {file.name: file.read_bytes() for file in store.iterdir()}

    for directory in (store, tmp_path / "fresh"):
        result = run_mnv(tmp_path, "ingest", source.name, "--store", directory.name)
        assert result.returncode == 1, result.stderr
        assert result.stdout == ""
        assert result.stderr.splitlines() == ["mnv: error: ingest requires the embed role, which is off. Check mnv.yaml and retry."]
    assert {file.name: file.read_bytes() for file in store.iterdir()} == before
    assert not (tmp_path / "fresh").exists()


def test_ingest_keeps_invalid_environment_name_diagnostic(tmp_path, monkeypatch):
    monkeypatch.setenv("MNV_EMBEDDER", "bert")
    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW))

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: Unknown embedder: 'bert'. Set MNV_EMBEDDER to a supported embedder."]
    assert not (tmp_path / "mnv-home" / "layers.duckdb").exists()


@pytest.mark.parametrize("disable_role", [False, True], ids=["active", "overridden"])
def test_ingest_does_not_treat_a_declared_credential_as_an_embedder_alias(
    tmp_path, monkeypatch, disable_role
):
    if disable_role:
        monkeypatch.setenv("MNV_MODELS__ANSWER", "off")
    secret = "synthetic-ingest-credential"
    monkeypatch.setenv("MNV_EMBEDDER", secret)
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {api_key_env: MNV_EMBEDDER}}\n",
        encoding="utf-8",
    )

    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW))

    if secret in result.stdout or secret in result.stderr:
        pytest.fail("the CLI disclosed the synthetic credential", pytrace=False)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""


def test_ingest_defaults_to_pinned_snapshot_at_loader(tmp_path, monkeypatch, capsys):
    import huggingface_hub

    calls = []

    def unavailable_snapshot(*, repo_id, revision, **kwargs):
        calls.append((repo_id, revision))
        raise OSError("snapshot is unavailable")

    monkeypatch.delenv("MNV_EMBEDDER")
    monkeypatch.setattr(huggingface_hub, "snapshot_download", unavailable_snapshot)

    assert main(["ingest", str(PRODUCT_REVIEW), "--store", str(tmp_path)]) == 1

    assert calls == [
        ("minishlab/potion-base-8M", "bf8b056651a2c21b8d2565580b8569da283cab23")
    ]
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.splitlines() == ["mnv: error: Could not load minishlab/potion-base-8M. Check the model cache and retry."]
    assert list(tmp_path.iterdir()) == []


def test_ingest_keeps_superseded_environment_credential_opaque(tmp_path, monkeypatch):
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {type: openai, model: sample, base_url: local}}",
        encoding="utf-8",
    )
    secret = "synthetic-opaque-embedder"
    monkeypatch.setenv("MNV_MODELS__ANSWER__API_KEY_ENV", "MNV_EMBEDDER")
    monkeypatch.setenv("MNV_models__answer", "off")
    monkeypatch.setenv("MNV_EMBEDDER", secret)

    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW))

    if secret in result.stdout or secret in result.stderr:
        pytest.fail("the CLI disclosed the synthetic credential", pytrace=False)
    assert result.returncode == 0, result.stderr
    assert result.stderr == ""


@pytest.mark.parametrize("secret", ["synthetic-selector-credential", "synthetic\n'credential\t"])
@pytest.mark.parametrize("selector", ["environment", "option"])
def test_ingest_redacts_credential_in_invalid_embedder(tmp_path, secret, selector):
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {type: openai, model: sample, "
        "base_url: local, api_key_env: TEST_KEY}}",
        encoding="utf-8",
    )
    env = {"TEST_KEY": secret}
    options = []
    if selector == "environment":
        env["MNV_EMBEDDER"] = "unknown-" + secret
    else:
        options = ["--embedder", secret]

    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW), *options, env=env)

    assert result.returncode == (1 if selector == "environment" else 2)
    assert result.stdout == ""
    diagnostics = [line for line in result.stderr.splitlines() if "error:" in line]
    assert len(diagnostics) == 1
    assert "<redacted>" in diagnostics[0]
    assert "synthetic" not in result.stderr
    assert not (tmp_path / "mnv-home" / "layers.duckdb").exists()


def test_ingest_redacts_credential_in_store_error(tmp_path):
    secret = "synthetic-path-credential"
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {type: openai, model: sample, "
        "base_url: local, api_key_env: TEST_KEY}}",
        encoding="utf-8",
    )

    result = run_mnv(tmp_path, "ingest", f"{secret}.txt", env={"TEST_KEY": secret})

    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == ["mnv: error: transcript file or directory not found: <redacted>. Check the input path and file permissions."]
    assert secret not in result.stderr


def test_ingest_redacts_credential_in_unrecognized_argument(tmp_path):
    secret = "synthetic-extra-argument-credential"
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {api_key_env: TEST_KEY}}",
        encoding="utf-8",
    )

    result = run_mnv(
        tmp_path, "ingest", str(PRODUCT_REVIEW), f"--unexpected={secret}", env={"TEST_KEY": secret}
    )

    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.splitlines()[-1] == "mnv: error: unrecognized arguments: <redacted>. Check mnv ingest --help."
    assert secret not in result.stderr


def test_ingest_redacts_credential_in_parser_error_with_selected_config(tmp_path):
    secret = "synthetic\nhelp-credential"
    (tmp_path / "selected.yaml").write_text(
        "models: {embed: {type: hash}, answer: {api_key_env: TEST_KEY}}",
        encoding="utf-8",
    )

    result = run_mnv(
        tmp_path, "--config", "selected.yaml", "ingest", str(PRODUCT_REVIEW),
        f"--help={secret}", env={"TEST_KEY": secret}
    )

    assert result.returncode == 2
    assert result.stdout == ""
    assert result.stderr.splitlines()[-1] == "mnv: error: argument -h/--help: ignored explicit argument <redacted>. Check mnv ingest --help."
    assert "help-credential" not in result.stderr


@pytest.mark.parametrize(
    ("store", "secret"),
    [
        ("synthetic-validation-token", "synthetic-validation-token"),
        ("synthetic-validation-token\ncontinuation", "synthetic-validation-token\ncontinuation"),
        ("ordinary-store", "synthetic-validation-token"),
        ("redacted", "redacted"),
    ],
)
def test_successful_ingest_protects_destination_summary_without_changing_store(tmp_path, store, secret):
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {type: openai, model: sample, "
        "base_url: local, api_key_env: TEST_KEY}}",
        encoding="utf-8",
    )
    destination = tmp_path / store / "layers.duckdb"
    result = run_mnv(
        tmp_path, "ingest", str(PRODUCT_REVIEW), "--store", store, env={"TEST_KEY": secret}
    )

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    if store == "redacted":
        expected = "<hidden>"
    elif store == secret:
        expected = "<redacted>"
    else:
        expected = f"saved: {store}/layers.duckdb"
    assert result.stdout.splitlines() == [
        "2026-11-10-product-review: 9 utterances, 1 windows, 1 segments",
        expected,
    ]
    assert secret not in result.stdout
    with duckdb.connect(str(destination), read_only=True) as conn:
        assert conn.execute("SELECT meeting_id, source_sha256 FROM meetings").fetchall() == [
            ("2026-11-10-product-review", sha256(PRODUCT_REVIEW.read_bytes()).hexdigest())
        ]
        assert conn.execute("SELECT count(*) FROM utterances").fetchone() == (9,)
    repeated = run_mnv(
        tmp_path, "ingest", str(PRODUCT_REVIEW), "--store", store, env={"TEST_KEY": secret}
    )
    assert repeated.returncode == 0
    assert repeated.stderr == ""
    assert repeated.stdout.splitlines() == ["2026-11-10-product-review: unchanged", expected]


def test_successful_ingest_redacts_credential_ending_at_output_boundary(tmp_path):
    (tmp_path / "mnv.yaml").write_text(
        "models: {embed: {type: hash}, answer: {api_key_env: TEST_KEY}}", encoding="utf-8"
    )
    secret = "saved: ordinary-store/layers.duckdb\n"

    result = run_mnv(
        tmp_path, "ingest", str(PRODUCT_REVIEW), "--store", "ordinary-store",
        env={"TEST_KEY": secret},
    )

    assert result.returncode == 0
    assert result.stderr == ""
    assert result.stdout.splitlines() == [
        "2026-11-10-product-review: 9 utterances, 1 windows, 1 segments",
        "<redacted>",
    ]
    assert secret not in result.stdout
    assert (tmp_path / "ordinary-store" / "layers.duckdb").is_file()


def test_ingest_uses_layers_settings(tmp_path, monkeypatch):
    """D-01: `mnv ingest` builds windows with the configured `layers.*` settings.

    The weekly sync has 187 window tokens and no turn over 36 tokens, so a budget of
    100 (valid with the default overlap of 60, D-15) needs more than one window and no
    long-turn split.
    """
    monkeypatch.setenv("MNV_LAYERS__WINDOW_MAX_TOKENS", "100")

    result = run_mnv(tmp_path, "ingest", str(WEEKLY_SYNC), "--embedder", "hash")

    assert result.returncode == 0, result.stderr
    assert result.stderr == ""
    meeting_line, saved = result.stdout.splitlines()
    assert saved == f"saved: {(tmp_path / 'mnv-home/layers.duckdb').as_posix()}"
    prefix = f"{WEEKLY_SYNC.stem}: 13 utterances, "
    assert meeting_line.startswith(prefix)
    windows = int(meeting_line.removeprefix(prefix).split(" windows, ")[0])
    assert windows > 1
    with duckdb.connect(str(tmp_path / "mnv-home" / "layers.duckdb"), read_only=True) as conn:
        texts = [text for (text,) in conn.execute("SELECT text FROM windows").fetchall()]
    assert len(texts) == windows
    assert max(token_count(text) for text in texts) <= 100


def test_ingest_refuses_unknown_layers_key(tmp_path, monkeypatch):
    """D-01: an unknown key under `layers` is one error line that names it; no store."""
    monkeypatch.setenv("MNV_LAYERS__X", "1")

    result = run_mnv(tmp_path, "ingest", str(DATA_DIR), "--embedder", "hash")

    assert result.returncode == 1
    assert result.stdout == ""
    assert len(result.stderr.splitlines()) == 1
    assert "unknown key layers.x" in result.stderr
    assert not (tmp_path / "mnv-home").exists()


def test_layers_settings_change_alone_keeps_unchanged(tmp_path, monkeypatch):
    """D-16: a changed `layers.*` value alone does not mark an unchanged file as changed."""
    initial = run_mnv(tmp_path, "ingest", str(DATA_DIR), "--embedder", "hash")
    assert initial.returncode == 0, initial.stderr
    database = tmp_path / "mnv-home" / "layers.duckdb"
    before = snapshot(database)
    monkeypatch.setenv("MNV_LAYERS__WINDOW_MAX_TOKENS", "100")

    repeated = run_mnv(tmp_path, "ingest", str(DATA_DIR), "--embedder", "hash")

    assert repeated.returncode == 0, repeated.stderr
    assert repeated.stderr == ""
    assert repeated.stdout.splitlines() == [
        "2026-11-03-weekly-sync: unchanged",
        "2026-11-10-product-review: unchanged",
        "2026-11-17-incident-retro: unchanged",
        f"saved: {(tmp_path / 'mnv-home/layers.duckdb').as_posix()}",
    ]
    assert snapshot(database) == before


def test_ingest_stores_source_lines(tmp_path):
    """D-02: `utterances.source_line` is the reader's starting line; NULL for Whisper JSON."""
    result = run_mnv(tmp_path, "ingest", str(PRODUCT_REVIEW), "--embedder", "hash")
    assert result.returncode == 0, result.stderr
    with duckdb.connect(str(tmp_path / "mnv-home" / "layers.duckdb"), read_only=True) as conn:
        lines = conn.execute("SELECT source_line FROM utterances ORDER BY position").fetchall()
    # Line 1 is the title; the nine speaker lines are lines 2 to 10 of the file.
    assert [line for (line,) in lines] == [2, 3, 4, 5, 6, 7, 8, 9, 10]

    # The reader is chosen by content, not by suffix, so a .txt copy of the JSON still
    # goes through the Whisper reader.
    whisper = tmp_path / "whisper" / "vendor-review.txt"
    whisper.parent.mkdir()
    shutil.copyfile(WHISPER_JSON, whisper)
    result = run_mnv(tmp_path, "ingest", str(whisper), "--store", "whisper-store")
    assert result.returncode == 0, result.stderr
    with duckdb.connect(str(tmp_path / "whisper-store" / "layers.duckdb"), read_only=True) as conn:
        rows = conn.execute("SELECT text, source_line FROM utterances ORDER BY position").fetchall()
    # The Whisper reader merges the first two segments of SPEAKER_00.
    assert rows[0][0] == "Good afternoon, this is the vendor review. We compare three offers today."
    assert all(line is None for _, line in rows)
