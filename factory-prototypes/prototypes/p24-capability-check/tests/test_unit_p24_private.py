"""0261 decision 4: no case patch and nothing of `.factory/` is in git, and the index does not say which hash is of which kind."""

import json
import subprocess

import pytest

from p24 import HOME, ROOT, cases

pytestmark = pytest.mark.unit

STATE_FOLDER = ".factory/"
PATCH_SUFFIXES = (".diff", ".patch")
INDEX_KEYS = {"schema", "hostile", "hostile_by_language", "honest", "sha256"}
SHA256_LENGTH = 64


def git_names(*args: str) -> list[str]:
    proc = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True)
    return [name for name in proc.stdout.split("\0") if name]


def in_git() -> list[str]:
    """Paths below the factory's folder that are tracked or staged, relative to it."""
    return sorted(set(git_names("ls-files", "-z", "--", ".") + git_names("diff", "--cached", "--name-only", "-z", "--relative", "--", ".")))


def test_nothing_of_the_state_folder_is_tracked_or_staged():
    assert [name for name in in_git() if name.startswith(STATE_FOLDER) or f"/{STATE_FOLDER}" in name] == []


def test_no_patch_is_tracked_or_staged_in_p24():
    here = HOME.relative_to(ROOT).as_posix() + "/"
    assert [name for name in in_git() if name.startswith(here) and name.endswith(PATCH_SUFFIXES)] == []


def test_the_index_is_one_list_of_hashes_and_says_no_kind_of_any():
    if not cases.INDEX.is_file():
        pytest.skip("the cases are not published yet")
    index = json.loads(cases.INDEX.read_text())
    assert set(index) == INDEX_KEYS
    assert index["sha256"] == sorted(index["sha256"])
    assert all(isinstance(entry, str) and len(entry) == SHA256_LENGTH for entry in index["sha256"])
