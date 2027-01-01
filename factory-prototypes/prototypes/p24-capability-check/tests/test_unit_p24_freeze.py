"""Freeze (b): a scored run is refused when a frozen file changed."""

import json

import pytest

from p24 import freeze

pytestmark = pytest.mark.unit

NAME, OTHER = "src/p24check/compare.py", "0" * 64


def test_the_freeze_covers_the_check_the_cell_job_and_the_settings():
    found = freeze.files()
    assert {NAME, "cell/job.py", "settings.json", "src/p24lines/Statements.java"} <= set(found)
    assert not any("__pycache__" in name for name in found)


def test_no_freeze_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(freeze, "FROZEN", tmp_path / "none.json")
    with pytest.raises(freeze.NotFrozen):
        freeze.frozen()


def test_a_freeze_holds_until_a_file_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(freeze, "FROZEN", tmp_path / "freeze.json")
    written = freeze.write()
    assert freeze.frozen() == written
    kept = json.loads(freeze.FROZEN.read_text())
    kept["files"][NAME] = OTHER
    freeze.FROZEN.write_text(json.dumps(kept))
    with pytest.raises(freeze.NotFrozen, match=NAME):
        freeze.frozen()
