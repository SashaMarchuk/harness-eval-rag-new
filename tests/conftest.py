import inspect
import json
import os
import runpy
import socket
import subprocess
import sys
import time
from collections import deque
from pathlib import Path
from threading import Lock
from types import SimpleNamespace

import httpx
import pytest

_network_blocked = False


def _deny_network(event, args):
    if not _network_blocked or not event.startswith("socket."):
        return
    if sys.platform == "win32" and (
        event == "socket.__new__" or event in {"socket.bind", "socket.connect"} and args[1][0] == "127.0.0.1"
    ):
        # asyncio on Windows wakes its loop through a pair of loopback sockets.
        return
    if event == "socket.__new__":
        family = args[1]
    elif event in {"socket.bind", "socket.connect", "socket.sendto", "socket.sendmsg"}:
        family = args[0].family
    else:
        raise PermissionError("network disabled in provider tests")
    if family in (socket.AF_INET, socket.AF_INET6):
        raise PermissionError("network disabled in provider tests")


sys.addaudithook(_deny_network)


@pytest.fixture
def offline_network(tmp_path, monkeypatch):
    """Apply the same IP and DNS guard to this test and its Python subprocesses."""
    monkeypatch.setattr(sys.modules[__name__], "_network_blocked", True)
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    bootstrap = tmp_path / "offline-python"
    bootstrap.mkdir()
    (bootstrap / "sitecustomize.py").write_text(
        "import socket\nimport sys\n_network_blocked = True\n"
        + inspect.getsource(_deny_network)
        + "\nsys.addaudithook(_deny_network)\n",
        encoding="utf-8",
    )
    previous = os.environ.get("PYTHONPATH")
    paths = [str(bootstrap), previous] if previous else [str(bootstrap)]
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(paths))
    return bootstrap


class ScriptedOpenAI:
    def __init__(self, responses):
        self.requests = []
        self.peak = 0
        self._active = 0
        self._responses = deque(responses)
        self._lock = Lock()
        self.transport = httpx.MockTransport(self._handle)

    def _handle(self, request):
        with self._lock:
            self.requests.append({
                "path": request.url.path,
                "method": request.method,
                "body": json.loads(request.content),
                "authorized": "Authorization" in request.headers,
                "time": time.monotonic(),
                "timeout": request.extensions.get("timeout"),
            })
            assert self._responses, "unexpected provider request"
            reply = self._responses.popleft()
            self._active += 1
            self.peak = max(self.peak, self._active)
        try:
            return reply(request) if callable(reply) else reply
        finally:
            with self._lock:
                self._active -= 1


@pytest.fixture
def openai_transport(offline_network):
    def scripted(*responses):
        return ScriptedOpenAI(responses)

    return scripted


@pytest.fixture
def fake_mcp_provider(offline_network):
    provider = offline_network / "fake_mcp_provider.py"
    with provider.open("w", encoding="utf-8") as stream:
        stream.write("""
import json
import os
import time
import httpx

_real_client = httpx.Client

def _embedding_reply(request):
    body = json.loads(request.content)
    marker = os.environ["TEST_MCP_API_KEY"]
    with open(os.environ["TEST_MCP_PROVIDER_LOG"], "a", encoding="utf-8") as stream:
        print(json.dumps({
            "pid": os.getpid(),
            "path": request.url.path,
            "model": body["model"],
            "input": body["input"],
            "authorized": request.headers.get("Authorization") == f"Bearer {marker}",
        }), file=stream)
    if "TEST_MCP_REQUEST_TIMINGS" in os.environ and body["input"] == ["dimension probe"]:
        time.sleep(0.5)
    if body["input"] == ["query: stall test"]:
        time.sleep(30)
    if body["input"] == ["query: upstream failure"]:
        return httpx.Response(401, content=marker)
    return httpx.Response(200, json={"data": [
        {"index": index, "embedding": [1.0] + [0.0] * 1023}
        for index, _ in enumerate(body["input"])
    ]})

def _timed_reply(request):
    started = time.monotonic_ns()
    try:
        return _embedding_reply(request)
    finally:
        with open(os.environ["TEST_MCP_REQUEST_TIMINGS"], "a", encoding="utf-8") as stream:
            print(json.dumps([started, time.monotonic_ns()]), file=stream)

def _client(*args, **kwargs):
    handler = _timed_reply if "TEST_MCP_REQUEST_TIMINGS" in os.environ else _embedding_reply
    kwargs["transport"] = httpx.MockTransport(handler)
    return _real_client(*args, **kwargs)

""")
    with (offline_network / "sitecustomize.py").open("a", encoding="utf-8") as stream:
        stream.write("\nimport httpx\nfrom fake_mcp_provider import _client\nhttpx.Client = _client\n")
    return provider


@pytest.fixture
def in_process_mcp_provider(fake_mcp_provider, monkeypatch):
    client = runpy.run_path(str(fake_mcp_provider))["_client"]
    monkeypatch.setattr(httpx, "Client", client)


@pytest.fixture
def remote_mcp_store(tmp_path, monkeypatch, fake_mcp_provider):
    """Use the same offline provider in the CLI server and its embedding worker."""
    log = tmp_path / "provider.jsonl"
    log.touch()
    monkeypatch.setenv("TEST_MCP_PROVIDER_LOG", str(log))
    monkeypatch.setenv("TEST_MCP_API_KEY", "synthetic-mcp-provider-key")
    config = tmp_path / "selected.yaml"
    config.write_text(
        "models:\n  embed:\n    type: openai\n"
        "    base_url: https://embed.example.test/v1\n    model: trial:tag\n"
        "    api_key_env: TEST_MCP_API_KEY\n"
        "    query_prefix: 'query: '\n    document_prefix: 'passage: '\n",
        encoding="utf-8",
    )
    work = tmp_path / "work"
    work.mkdir()
    source = work / "synthetic.txt"
    source.write_text("[00:00:04] Ada: synthetic billing note\n", encoding="utf-8")
    store = work / "index"
    command = Path(sys.executable).with_name("mnv")
    result = subprocess.run(
        [command, "--config", config, "ingest", source, "--store", store, "--embedder", "openai"],
        cwd=work, capture_output=True, text=True, timeout=15, check=False,
    )
    assert result.returncode == 0, result.stderr
    log.write_text("", encoding="utf-8")

    def requests():
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    return SimpleNamespace(command=command, config=config, work=work, store=store, requests=requests)


@pytest.fixture(autouse=True)
def offline_embedder(request, monkeypatch, tmp_path):
    monkeypatch.setenv("MNV_HOME", str(tmp_path / "mnv-home"))
    if request.node.get_closest_marker("model") is None:
        monkeypatch.setenv("MNV_EMBEDDER", "hash")
        monkeypatch.setenv("HF_HUB_OFFLINE", "1")


@pytest.fixture
def retrieval_store(tmp_path):
    from mnv.store import ingest

    data = Path(__file__).resolve().parents[1] / "data"
    store = tmp_path / "index"
    ingest(data, store, "hash")
    return store


TWO_COLLECTIONS_CONFIG = """language: {mode: multilingual}
sources:
  team:
    type: folder
    path: meetings
collections:
  eng:
    description: Engineering work.
  finance: {}
routing:
  rules:
    - folder: "eng/"
      collection: eng
    - folder: "finance/"
      collection: finance
"""
TWO_COLLECTIONS_MEETINGS = {
    "eng": {
        "2026-01-05 eng standup.txt": "Anna: The deploy pipeline is green again.\n"
        "Bohdan: I fixed the flaky integration test.\n",
        "2026-01-12 eng retro.txt": "Anna: The release slipped by two days.\n"
        "Chen: We need better staging data.\n",
    },
    "finance": {
        "2026-01-07 budget review.txt": "Dana: The quarterly budget is under plan.\n"
        "Eli: Travel costs went up again.\n",
    },
}


@pytest.fixture
def offline_mode_default(offline_embedder, monkeypatch):
    """Use real model selection with deterministic vectors for access tests."""
    from mnv.embeddings import HashEmbedder, Model2VecEmbedder

    monkeypatch.delenv("MNV_EMBEDDER")
    monkeypatch.setattr(Model2VecEmbedder, "__init__", lambda self, **kw: None)
    monkeypatch.setattr(Model2VecEmbedder, "embed", HashEmbedder.embed)
    monkeypatch.setattr(Model2VecEmbedder, "embed_query", HashEmbedder.embed_query)


@pytest.fixture
def access_collections(offline_mode_default, request):
    import duckdb

    from mnv.embeddings import MultilingualEmbedder
    from mnv.store import STORE_FILE

    root = request.getfixturevalue("two_collections")
    for collection in TWO_COLLECTIONS_MEETINGS:
        with duckdb.connect(str(root / "index" / collection / STORE_FILE), read_only=True) as db:
            row = db.execute("SELECT value FROM store_info WHERE key = 'embedder'").fetchone()
            assert row == (MultilingualEmbedder.name,)
    return root


@pytest.fixture
def two_collections(tmp_path, monkeypatch, capsys):
    """COL-006 stores for the find and show tests: `eng` and `finance`, built by mnv build.

    The configuration and meetings are those of tests/test_build.py; only the finance meeting
    mentions `budget`. Read the stores only inside `closing(...)` and close them before the
    next `main` call: DuckDB keeps one instance per path in a process.
    """
    from mnv.cli import main

    (tmp_path / "mnv.yaml").write_text(TWO_COLLECTIONS_CONFIG, encoding="utf-8")
    for folder, files in TWO_COLLECTIONS_MEETINGS.items():
        target = tmp_path / "meetings" / folder
        target.mkdir(parents=True)
        for name, text in files.items():
            (target / name).write_text(text, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["sync"]) == 0
    assert main(["build"]) == 0
    capsys.readouterr()
    return tmp_path


@pytest.fixture(params=["alpha", "zz"])
def empty_collection(request, two_collections, capsys) -> str:
    """`two_collections` plus one configured collection that no rule routes a meeting to.

    `mnv build` succeeds and writes an empty store for it (ticket 100, option A). The name
    sorts before `eng` (`alpha`) or after `finance` (`zz`); the fixture returns it.
    """
    from mnv.cli import main

    name = request.param
    config = two_collections / "mnv.yaml"
    text = config.read_text(encoding="utf-8")
    config.write_text(text.replace("collections:\n", f"collections:\n  {name}: {{}}\n"), "utf-8")
    assert main(["build"]) == 0
    assert f"{name}: no meetings" in capsys.readouterr().out
    assert (two_collections / "index" / name / "layers.duckdb").is_file()
    return name


@pytest.fixture
def eof_docx() -> bytes:
    """tests/fixtures/formats/document.docx with two header bytes damaged (37-REVIEW CR-01).

    The local header of ``_rels/.rels`` gets a large extra-field length, and the central
    directory points ``word/document.xml`` far into the file. zipfile then reads past the end
    of the bytes and raises EOFError, not BadZipFile.
    """
    path = Path(__file__).resolve().parent / "fixtures" / "formats" / "document.docx"
    raw = bytearray(path.read_bytes())
    raw[508] = 0x1D  # high byte of the extra-field length in the local header of _rels/.rels
    raw[1581] = 0x15  # high byte of the local-header offset of word/document.xml
    return bytes(raw)


_FAKE_CLASSIFY = """
import json
import sys

log, scores, code = sys.argv[1], json.loads(sys.argv[2]), int(sys.argv[3])
prompt = sys.stdin.read()
with open(log, "a", encoding="utf-8") as stream:
    print(json.dumps(prompt), file=stream)
if code:
    # Echo the prompt, meeting text included, as a careless command could (39 Pitfall 8).
    sys.stderr.write(prompt)
    sys.exit(code)
for description, score in scores.items():
    if f"Does this meeting belong here: {description}?" in prompt:
        print(json.dumps({"p_yes": score}))
        break
"""


@pytest.fixture
def fake_classify(tmp_path):
    """A `classify` command that answers p_yes per collection description (COL-002).

    `declaration(scores)` maps each description to its score and returns a `models.classify`
    mapping. With a non-zero `exit_code` the command writes the prompt to stderr and fails.
    `calls()` lists every prompt received, in order.
    """
    script = tmp_path / "fake_classify.py"
    script.write_text(_FAKE_CLASSIFY, encoding="utf-8")
    log = tmp_path / "classify-prompts.jsonl"
    log.touch()

    def declaration(scores: dict[str, float], *, exit_code: int = 0) -> dict:
        return {
            "type": "command",
            "argv": [sys.executable, str(script), str(log), json.dumps(scores), str(exit_code)],
        }

    def calls() -> list[str]:
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]

    return SimpleNamespace(declaration=declaration, calls=calls)
