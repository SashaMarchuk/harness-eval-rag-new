import inspect
import json
import os
import socket
import sys
import time
from collections import deque
from pathlib import Path
from threading import Lock

import httpx
import pytest


_network_blocked = False


def _deny_network(event, args):
    if not _network_blocked or not event.startswith("socket."):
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


@pytest.fixture(autouse=True)
def offline_embedder(request, monkeypatch):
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
