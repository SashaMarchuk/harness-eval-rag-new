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
    ("argv", "expected"),
    [
        (["serve"], ("127.0.0.1", 8000)),
        (["serve", "--host", "0.0.0.0", "--port", "9001"], ("0.0.0.0", 9001)),
        (["serve", "--port", "0"], ("127.0.0.1", 0)),
        (["serve", "--host", ""], "--host must not be empty"),
        (["serve", "--port", "-1"], "--port must be between 0 and 65535"),
        (["serve", "--port", "65536"], "--port must be between 0 and 65535"),
    ],
)
def test_serve_validates_options_and_runs_uvicorn(monkeypatch, capsys, argv, expected):
    runs = []

    def fake_run(app, **kwargs):
        runs.append((app, kwargs))

    monkeypatch.setattr(uvicorn, "run", fake_run)

    built = []
    real_create_app = cli.create_app

    def recording_create_app(index_dir):
        app = real_create_app(index_dir)
        built.append((index_dir, app))
        return app

    monkeypatch.setattr(cli, "create_app", recording_create_app)

    if isinstance(expected, str):
        with pytest.raises(SystemExit) as exc:
            main(argv)
        assert exc.value.code == 2
        assert expected in capsys.readouterr().err
        assert built == runs == []
        return

    assert main(argv) == 0

    assert len(built) == 1
    index_dir, built_app = built[0]
    assert index_dir == Path("index")
    assert len(runs) == 1
    app, kwargs = runs[0]
    assert isinstance(app, FastAPI)
    assert app is built_app
    host, port = expected
    assert kwargs == {"host": host, "port": port, "workers": 1}
