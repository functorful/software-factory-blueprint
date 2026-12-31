"""The archive of the private set: whole, the same each time, checked, and never in a checkout."""

import json
import tarfile

import pytest

from p17 import archive, labels
from p17.store import sha256

pytestmark = pytest.mark.unit
CASE, BUILD, TEXT, KEY_FILE = "c1", "b1", "the pack", "private/key"
PATCH, OTHER = b"a patch", b"another patch"
EDITS = ("planted", "practice", "defended", "builds")


def put(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else json.dumps(content).encode())


@pytest.fixture
def state(tmp_path, monkeypatch):
    """A small set with every part, and the indexes that go with it."""
    root, home = tmp_path / "state", tmp_path / "home"
    for names in archive.PARTS.values():
        for name in names:
            put(root / name if name.endswith(".json") else root / name / "row.json", {})
    put(root / "cases.json", [{"id": CASE}])
    put(root / "builds.json", [{"id": BUILD, "used": True}])
    put(root / "labels.json", {CASE: {}})
    put(root / "cases" / f"{CASE}.diff", PATCH)
    put(root / "builds" / f"{BUILD}.diff", PATCH)
    put(root / "packs" / f"{CASE}.json", {"text": TEXT})
    (root / "reviews" / "row.json").unlink()
    put(root / "reviews" / "one" / "row.json", {"subject": CASE, "pack_sha256": sha256(TEXT.encode())})
    put(root / KEY_FILE, b"secret")
    entry = {"sha256": sha256(PATCH)}
    put(home / "cases.json", {"starter": [], "private": [entry | {"id": CASE}], "edits": {n: sha256((root / "private" / f"{n}.json").read_bytes()) for n in EDITS}})
    put(home / "builds.json", {"builds": [entry | {"id": BUILD}]})
    put(home / "labels.json", {"labels_sha256": sha256((root / "labels.json").read_bytes()), "cases": 1})
    monkeypatch.setattr(archive, "CASES_INDEX", home / "cases.json")
    monkeypatch.setattr(archive, "BUILDS_INDEX", home / "builds.json")
    monkeypatch.setattr(labels, "PUBLIC", home / "labels.json")
    return root


def test_the_archive_is_whole_repeatable_and_holds_no_key(state, tmp_path):
    public = tmp_path / "public.json"
    path = archive.write(tmp_path / "out", state, public)
    archive.check(path, public)
    assert archive.write(tmp_path / "out", state, public).read_bytes() == archive.packed(state)
    with tarfile.open(path) as tar:
        names = tar.getnames()
    assert f"cases/{CASE}.diff" in names and KEY_FILE not in names
    assert CASE not in public.read_text()


@pytest.mark.parametrize("name, content", [(f"cases/{CASE}.diff", OTHER), (f"builds/{BUILD}.diff", OTHER), ("labels.json", {CASE: {"label": "x"}}), ("cases.json", []),
                                           ("builds.json", []), ("private/planted.json", [1]), (f"packs/{CASE}.json", {"text": "other"})])
def test_a_set_that_is_not_the_committed_one_is_refused(state, tmp_path, name, content):
    put(state / name, content)
    with pytest.raises(archive.ArchiveInvalid):
        archive.write(tmp_path / "out", state, tmp_path / "public.json")
    assert not (tmp_path / "out").exists()


def test_a_missing_part_a_checkout_and_another_archive_are_refused(state, tmp_path):
    public, checkout, taken = tmp_path / "public.json", tmp_path / "checkout", tmp_path / "taken"
    (checkout / ".git").mkdir(parents=True)
    put(taken / archive.NAME, OTHER)
    for folder in (checkout / "deep", taken):
        with pytest.raises(archive.ArchiveInvalid):
            archive.write(folder, state, public)
    assert (taken / archive.NAME).read_bytes() == OTHER
    (state / "questions.json").unlink()
    with pytest.raises(archive.ArchiveInvalid):
        archive.write(tmp_path / "out", state, public)


def test_an_archive_with_other_bytes_is_refused(state, tmp_path):
    public = tmp_path / "public.json"
    path = archive.write(tmp_path / "out", state, public)
    path.write_bytes(path.read_bytes() + b"x")
    with pytest.raises(archive.ArchiveInvalid):
        archive.check(path, public)
