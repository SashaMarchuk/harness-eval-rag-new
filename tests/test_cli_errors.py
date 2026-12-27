import pytest

from mnv import cli, demo


@pytest.mark.parametrize("arguments", [
    ["demo", "--unknown"],
    ["demo", "extra"],
    ["demo", "--d"],
])
def test_demo_usage_error(arguments, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_config", lambda _: pytest.fail("unexpected config read"))
    monkeypatch.setattr(demo, "run_demo", lambda **kwargs: pytest.fail("unexpected demo run"))
    assert cli.main(arguments) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "mnv: error: invalid demo arguments. Use mnv demo [--download].\n"
