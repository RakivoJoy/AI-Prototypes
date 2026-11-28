"""Check that the command saves validated output without contacting LM Studio."""

import json
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from src import cli


@pytest.fixture
def scratch_path():
    # Give each run its own directory so IDE and shell runs can use different identities.
    with TemporaryDirectory(prefix="structured-prompt-test-") as directory:
        yield Path(directory)


def test_cli_saves_timestamped_json(scratch_path, monkeypatch, capsys):
    seed = scratch_path / "seed.json"
    seed.write_text("{}", encoding="utf-8")
    output = {"concepts": [{"title": "Example"}]}
    monkeypatch.setattr(cli, "ARTIFACTS_DIR", scratch_path / "artifacts")
    monkeypatch.setattr(cli, "generate", lambda *args, **kwargs: output)
    monkeypatch.setattr(
        sys, "argv", ["generator", "concepts", str(seed), "--model", "fake"]
    )

    assert cli.main() == 0

    [saved] = (scratch_path / "artifacts").glob("*.json")
    assert re.fullmatch(r"concepts-\d{8}T\d{12}Z\.json", saved.name)
    assert json.loads(saved.read_text(encoding="utf-8")) == output
    captured = capsys.readouterr()
    assert json.loads(captured.out) == output
    assert str(saved) in captured.err
