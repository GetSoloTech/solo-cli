import os
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """No network, no real ~/.solo: every test gets its own home and a Hub that is unreachable."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))
    monkeypatch.setenv("COLUMNS", "200")
    monkeypatch.setenv("NO_COLOR", "1")
    import requests

    def offline(*a, **k):
        raise requests.ConnectionError("tests run offline")

    monkeypatch.setattr(requests, "get", offline)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def cli():
    from solo.cli import app

    runner = CliRunner()

    def invoke(*args, input=None):
        return runner.invoke(app, list(args), input=input, catch_exceptions=False)

    return invoke


@pytest.fixture
def solo_on_path(tmp_path, monkeypatch):
    """A `solo` executable that runs this checkout, so workshop scripts call the code under test."""
    if os.name == "nt":
        pytest.skip("workshop shell scripts need bash")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    shim = bindir / "solo"
    shim.write_text(f'#!/bin/sh\nPYTHONPATH="{REPO}" exec "{sys.executable}" -m solo.cli "$@"\n')
    shim.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("PYTHONPATH", str(REPO))
    return shim
