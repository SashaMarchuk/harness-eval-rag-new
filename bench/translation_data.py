"""Verify pinned public inputs before parsing them or loading local weights."""

import hashlib
import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "bench/translation_inputs.json"
CASES = ROOT / "tests/eval/translation/cases.json"
LANGUAGES = ("es", "fr", "de", "uk")
COLUMNS = {
    "es": "spa_Latn",
    "fr": "fra_Latn",
    "de": "deu_Latn",
    "uk": "ukr_Cyrl",
    "en": "eng_Latn",
}
WEIGHTS = {"model.safetensors", "pytorch_model.bin"}


def validate_rows(rows):
    if set(rows) != {*LANGUAGES, "en"}:
        raise ValueError("incomplete language set")
    count = len(rows["en"])
    for lines in rows.values():
        if not count or len(lines) != count or any(not line.strip() for line in lines):
            raise ValueError("empty or misaligned input")


def validate_flores(rows):
    validate_rows(rows)
    if len(rows["en"]) != 1012:
        raise ValueError("expected 1012 devtest sentences per language")


def safe_path(root, name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name):
        raise ValueError("unsafe filename")
    path = root / name
    if path.is_symlink():
        raise ValueError("unsafe filename")
    return path


def validate_files(entry):
    revision = entry["revision"]
    if not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("invalid revision")
    for name, file in entry["files"].items():
        if (
            not re.fullmatch("[0-9a-f]{64}", file["sha256"])
            or type(file["bytes"]) is not int
            or file["bytes"] <= 0
        ):
            raise ValueError("invalid file metadata")
        if (
            not file["url"].startswith("https://huggingface.co/")
            or f"/resolve/{revision}/" not in file["url"]
        ):
            raise ValueError("unverified file URL")
        if not file["url"].endswith("/" + name):
            raise ValueError("wrong file URL")


def validate_manifest(manifest):
    dataset = manifest["dataset"]
    validate_files(dataset)
    if dataset["columns"] != COLUMNS or set(dataset["files"]) != {"devtest.parquet"}:
        raise ValueError("invalid devtest manifest")
    if dataset["license"].lower() != "cc-by-sa-4.0":
        raise ValueError("unverified dataset license")
    candidates = manifest["candidates"]
    if len(candidates) < 3:
        raise ValueError("expected at least three candidates")
    ids, models, hashes = set(), set(), set()
    for candidate in candidates:
        validate_files(candidate)
        if candidate["license"].lower() not in {"apache-2.0", "mit", "cc-by-4.0"}:
            raise ValueError("unverified model license")
        if candidate["format"] != "marian" or set(candidate["routes"]) != set(LANGUAGES):
            raise ValueError("invalid CPU format or language routes")
        files = candidate["files"]
        weights = WEIGHTS.intersection(files)
        if len(weights) != 1:
            raise ValueError("expected one set of weights")
        digest = files[weights.pop()]["sha256"]
        if candidate["id"] in ids or candidate["model"] in models or digest in hashes:
            raise ValueError("duplicate candidate or weights")
        ids.add(candidate["id"])
        models.add(candidate["model"])
        hashes.add(digest)


def verify_file(path, file):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != file["sha256"] or path.stat().st_size != file["bytes"]:
        raise ValueError(f"checksum or length mismatch for {path.name}")


def fetch_files(root, name, entry):
    folder = safe_path(root, name)
    folder.mkdir(parents=True, exist_ok=True)
    files = entry["files"]
    if {path.name for path in folder.iterdir()} - files.keys():
        raise ValueError("unexpected cached files")
    for filename, file in files.items():
        path = safe_path(folder, filename)
        if path.exists():
            verify_file(path, file)
            continue
        with NamedTemporaryFile(dir=root, delete=False) as temp:
            temporary = Path(temp.name)
            try:
                with urlopen(file["url"], timeout=120) as source:
                    while chunk := source.read(1024 * 1024):
                        temp.write(chunk)
                temp.flush()
                verify_file(temporary, file)
                temporary.replace(path)
            finally:
                temporary.unlink(missing_ok=True)
    return folder


def read_flores(path):
    import pyarrow.parquet as parquet

    table = parquet.read_table(path, columns=list(COLUMNS.values()))
    rows = {lang: table[column].to_pylist() for lang, column in COLUMNS.items()}
    validate_flores(rows)
    return rows


def load_inputs(cache, manifest, candidate):
    dataset = manifest["dataset"]
    corpus = fetch_files(cache, "flores", dataset)
    rows = read_flores(corpus / "devtest.parquet")
    model = fetch_files(cache, candidate["id"], candidate)
    raw_cases = CASES.read_bytes()
    hashes = {
        "dataset": {key: value["sha256"] for key, value in dataset["files"].items()},
        "model": {key: value["sha256"] for key, value in candidate["files"].items()},
        "cases": hashlib.sha256(raw_cases).hexdigest(),
    }
    return model, rows, json.loads(raw_cases), hashes
