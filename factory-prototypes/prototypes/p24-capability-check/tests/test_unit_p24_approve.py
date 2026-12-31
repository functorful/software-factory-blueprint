"""Approving the ten specs: a yes signs the hash of each, and a changed spec is no longer approved."""

import subprocess

import pytest

from p24 import approve, specs

pytestmark = pytest.mark.unit

OPERATOR, COMMENT = "operator", "p24-test-key"


@pytest.fixture
def key(tmp_path):
    path = tmp_path / "key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", COMMENT, "-f", str(path)], check=True)
    return path


def test_nothing_is_approved_at_first(tmp_path):
    assert len(approve.missing(tmp_path / "none")) == len(specs.load_all())


def test_a_yes_to_every_spec_leaves_nothing_missing(tmp_path, key):
    folder = tmp_path / "approvals"
    assert approve.run(key, OPERATOR, ask=lambda _: approve.YES, folder=folder) == 0
    assert approve.missing(folder) == []


def test_a_no_stops_and_signs_nothing(tmp_path, key):
    folder = tmp_path / "approvals"
    assert approve.run(key, OPERATOR, ask=lambda _: "n", folder=folder) == 1
    assert list(folder.glob("*.json")) == []


def test_an_approval_of_another_text_does_not_count(tmp_path, key, monkeypatch):
    folder = tmp_path / "approvals"
    approve.run(key, OPERATOR, ask=lambda _: approve.YES, folder=folder)
    first = specs.load_all()[0]
    changed = specs.Spec(first.id, first.title, first.why, first.clauses, first.out_of_scope, first.paths, first.capabilities, "0" * 64)
    monkeypatch.setattr(specs, "load_all", lambda: [changed])
    assert len(approve.missing(folder)) == 1


def test_the_page_shows_every_new_use_in_words():
    spec = next(s for s in specs.load_all() if s.capabilities)
    page = approve.shown(spec)
    assert all(specs.in_words(entry) in page for entry in spec.capabilities)
