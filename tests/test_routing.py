"""Routing conditions and the classify pre-score (COL-001 Condition forms, COL-002, D-07 to D-09).

Requirement text: openspec/changes/add-collections-and-hybrid-search/specs/collections/spec.md

Every test syncs a folder source `team`, runs `mnv build`, and reads the manifest `routing`
rows and the store meeting ids. Stores are read only inside `closing(...)` (39-RESEARCH
Pitfall 1).
"""

import sqlite3
from contextlib import closing
from pathlib import Path

import duckdb
import yaml

from mnv.cli import main
from mnv.docx_text import docx_lines
from mnv.ingest import transcript_text

FORMATS = Path(__file__).resolve().parent / "fixtures" / "formats"
COLLECTIONS = {"eng": {"description": "Engineering work."}, "finance": {}}
# About 9,000 characters of speaker lines before anything that a test looks for.
FILLER = "".join(f"Ada: Filler line number {i:03d} about the roadmap.\n" for i in range(200))


def _setup(
    tmp_path: Path,
    monkeypatch,
    rules: list[dict],
    files: dict[str, str | bytes],
    *,
    collections: dict | None = None,
    models: dict | None = None,
) -> None:
    """Write mnv.yaml and the files under meetings/ (keys are paths inside the source)."""
    monkeypatch.chdir(tmp_path)
    document = {
        "sources": {"team": {"type": "folder", "path": "meetings"}},
        "collections": COLLECTIONS if collections is None else collections,
        "routing": {"rules": rules},
    }
    if models is not None:
        document["models"] = models
    (tmp_path / "mnv.yaml").write_text(yaml.safe_dump(document), encoding="utf-8")
    for name, content in files.items():
        target = tmp_path / "meetings" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")


def _run(capsys, *args: str) -> tuple[int, list[str], list[str]]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out.splitlines(), captured.err.splitlines()


def _sync_and_build(capsys) -> tuple[int, list[str], list[str]]:
    code, _, err = _run(capsys, "sync")
    assert (code, err) == (0, [])
    return _run(capsys, "build")


def _routing(tmp_path: Path) -> dict[str, tuple]:
    """meeting id -> (decision, collection, basis, rule, reason)."""
    conn = sqlite3.connect(tmp_path / ".mnv" / "manifest.sqlite")
    try:
        rows = conn.execute(
            "SELECT meeting_id, decision, collection, basis, rule, reason FROM routing"
        ).fetchall()
    finally:
        conn.close()
    return {row[0]: row[1:] for row in rows}


def _stored(tmp_path: Path, collection: str) -> set[str]:
    path = tmp_path / "index" / collection / "layers.duckdb"
    if not path.exists():
        return set()
    with closing(duckdb.connect(str(path), read_only=True)) as conn:
        return {row[0] for row in conn.execute("SELECT meeting_id FROM meetings").fetchall()}


def test_keywords_rule_routes_on_the_first_5000_characters(tmp_path, monkeypatch, capsys):
    """COL-001 "Condition forms": keywords is a case-insensitive pattern on 5,000 characters."""
    late = FILLER + "Bo: Please send the invoice today.\n"
    assert late.index("invoice") > 5000
    _setup(
        tmp_path,
        monkeypatch,
        [{"folder": "eng/", "collection": "eng"}, {"keywords": "invoice", "collection": "finance"}],
        {
            "eng/2026-02-02 standup.txt": "Ada: The invoice service is down.\n",
            "misc/2026-02-03 a.txt": "Ada: Good morning.\nBo: The INVOICE went out late.\n",
            "misc/2026-02-04 b.txt": late,
        },
    )

    code, out, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    routing = _routing(tmp_path)
    # Rule 1 decides first, although the eng file mentions an invoice too.
    assert routing["2026-02-02-standup"] == ("collection", "eng", "rule", 1, "rule 1")
    assert routing["2026-02-03-a"] == ("collection", "finance", "rule", 2, "rule 2")
    assert routing["2026-02-04-b"] == ("hold", None, "none", None, "no rule matched")
    assert _stored(tmp_path, "finance") == {"2026-02-03-a"}
    assert out[-1] == "held: 1"


def test_participants_rule_matches_any_speaker(tmp_path, monkeypatch, capsys):
    """D-07: a participants pattern matches when any speaker matches it, ignoring case."""
    _setup(
        tmp_path,
        monkeypatch,
        [{"participants": "^dana$", "collection": "eng"}],
        {
            "misc/2026-02-05 with dana.txt": "Ada: Hello all.\nDANA: Hi Ada.\n",
            "misc/2026-02-06 without.txt": "Ada: Hello all.\nBo: Hi Ada, Dana is out.\n",
        },
    )

    code, _, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    routing = _routing(tmp_path)
    assert routing["2026-02-05-with-dana"] == ("collection", "eng", "rule", 1, "rule 1")
    # The name in the text is not a speaker, so it does not match.
    assert routing["2026-02-06-without"] == ("hold", None, "none", None, "no rule matched")
    assert _stored(tmp_path, "eng") == {"2026-02-05-with-dana"}


def test_transcript_text_follows_the_reader():
    """Resolution 2 (refines D-08): the text is what the chosen reader reads, not raw bytes."""
    lines = "Ada: Hello there.\nBo: Fine, thanks.\n"
    raw = lines.encode("utf-16")
    assert raw.startswith((b"\xff\xfe", b"\xfe\xff"))
    assert transcript_text(raw, filename="call.txt") == lines

    docx = (FORMATS / "document.docx").read_bytes()
    expected = "\n".join(docx_lines(docx))
    assert transcript_text(docx, filename="document.docx") == expected
    assert transcript_text(docx, format="docx") == expected

    whisper = transcript_text((FORMATS / "whisper.json").read_bytes(), filename="whisper.json")
    assert whisper == (
        "Good afternoon, this is the vendor review.\n"
        "We compare three offers today.\n"
        "The second offer is cheaper.\n"
        "Then we pick the second one."
    )
    assert "segments" not in whisper
    assert "{" not in whisper


def test_keywords_never_match_json_syntax(tmp_path, monkeypatch, capsys):
    """Resolution 2: a Whisper JSON file is matched on its segment texts only."""
    _setup(
        tmp_path,
        monkeypatch,
        [{"keywords": "segments", "collection": "eng"}],
        {"misc/2026-02-07 vendor review.json": (FORMATS / "whisper.json").read_bytes()},
    )

    code, _, err = _sync_and_build(capsys)

    assert (code, err) == (0, [])
    assert _routing(tmp_path) == {
        "2026-02-07-vendor-review": ("hold", None, "none", None, "no rule matched")
    }
    assert _stored(tmp_path, "eng") == set()
