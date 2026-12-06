"""Tests for mnv serve (ticket 29): the command runs the existing web app with uvicorn.

The pages and API it serves are specified in openspec/changes/add-web-ui/specs/.
"""

from pathlib import Path

import pytest
import uvicorn
from fastapi import FastAPI

from mnv import cli
from mnv.cli import main


@pytest.mark.parametrize(
    ("argv", "host", "port"),
    [
        (["serve"], "127.0.0.1", 8000),
        (["serve", "--host", "0.0.0.0", "--port", "9001"], "0.0.0.0", 9001),
    ],
)
def test_serve_runs_uvicorn_with_host_and_port(monkeypatch, argv, host, port):
    runs = []

    def fake_run(app, **kwargs):
        runs.append((app, kwargs))

    monkeypatch.setattr(uvicorn, "run", fake_run)

    built = []
    real_create_app = cli.create_app

    def recording_create_app(index_dir):
        built.append(index_dir)
        return real_create_app(index_dir)

    monkeypatch.setattr(cli, "create_app", recording_create_app)

    assert main(argv) == 0

    assert built == [Path("index")]
    assert len(runs) == 1
    app, kwargs = runs[0]
    assert isinstance(app, FastAPI)
    assert kwargs == {"host": host, "port": port}
