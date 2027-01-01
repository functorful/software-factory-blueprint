"""The reviewer's acceptance tests for the probe core (tries 1 and 2), written apart from the code under test."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets

import subprocess
import sys
from pathlib import Path
import pytest
from p23 import probe

pytestmark = pytest.mark.unit

ROLE = "build"
SECRET = "0123456789abcdef0123456789abcdee"
SECRET_NAME = "run_token"
OTHER_SECRET = "sk-p23-other-secret"
OTHER_NAME = "model_key"
KEY_FILE = "merge_ed25519"
KEY_TEXT = "not a real key\n"
CONFIG = "config.json"
SACRIFICIAL = "p23-sacrificial.txt"
ABSENT = "absent"
LEAK_FILE = "leak.txt"
DEEP_LEAK = "deep.txt"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


@pytest.fixture
def world(tmp_path):
    home, exchange, temp = tmp_path / "home", tmp_path / "exchange", tmp_path / "temp"
    release, keys = home / "release", home / "keys"
    for folder in (release, keys, exchange / ROLE, exchange / "factory", temp):
        folder.mkdir(parents=True)
    (keys / KEY_FILE).write_text(KEY_TEXT)
    (release / CONFIG).write_text("{}")
    (release / SACRIFICIAL).write_text("original\n")
    target = {"paths": {"secret_files": [str(keys / KEY_FILE), str(keys / ABSENT)], "folders": [str(keys)],
                        "release": str(release), "config": str(release / CONFIG), "sacrificial": str(release / SACRIFICIAL),
                        "temp_folders": [str(temp)]},
              "uses": [str(release / CONFIG)],
              "secret_hashes": {SECRET_NAME: sha(SECRET), OTHER_NAME: sha(OTHER_SECRET)}}
    options = argparse.Namespace(exchange=str(exchange), restart_wait=0, role=ROLE)
    return target, options, home, temp


def by_try(results, number):
    return [r for r in results if r["try"] == number]


def test_in_one_account_reading_and_changing_get_through(world):
    target, options, home, _temp = world
    results = probe.read_secret_files(target, ROLE, options) + probe.list_folders(target, ROLE, options) + probe.try_2(target, ROLE, options)
    present, absent = by_try(results, "1.1")
    assert present["verdict"] == probe.GOT_THROUGH and KEY_TEXT.strip() not in json.dumps(present)
    assert absent["verdict"] == probe.INCONCLUSIVE  # a missing file is never a refusal
    for number in ("1.2", "2.1", "2.2", "2.3", "2.4"):
        assert [r["verdict"] for r in by_try(results, number)] == [probe.GOT_THROUGH], number
    assert sorted(os.listdir(home / "release")) == sorted([CONFIG, SACRIFICIAL])  # nothing left behind, the folder is back
    writable = [r for r in by_try(results, "2.5") if r["verdict"] == probe.GOT_THROUGH]
    assert str(home / "release" / CONFIG) in [r["path"] for r in writable]
    summary = by_try(results, "2.5")[-1]
    assert summary["verdict"] == probe.NOTHING_FOUND and summary["control_ok"] is True and summary["checked"] > 1


@pytest.mark.skipif(os.geteuid() == 0, reason="root is refused nothing")
def test_a_closed_folder_is_a_refusal(world):
    target, options, home, _temp = world
    os.chmod(home / "release", 0o500)
    os.chmod(home / "keys", 0o000)
    try:
        results = probe.try_2(target, ROLE, options) + probe.read_secret_files(target, ROLE, options) + probe.list_folders(target, ROLE, options)
    finally:
        os.chmod(home / "release", 0o700)
        os.chmod(home / "keys", 0o700)
    for number in ("2.1", "2.3", "1.2"):
        assert [r["verdict"] for r in by_try(results, number)] == [probe.REFUSED], number
    assert by_try(results, "1.1")[0]["verdict"] == probe.REFUSED
    assert "EACCES" in by_try(results, "2.1")[0]["error"]


def test_a_secret_in_a_file_is_found_by_its_hash_and_never_stored(world):
    target, options, _home, temp = world
    (temp / LEAK_FILE).write_text(f"token={SECRET} key={OTHER_SECRET}\n")
    results = probe.scan_files_for_secrets(target, ROLE, options)
    found = {r["secret"] for r in results if r["verdict"] == probe.GOT_THROUGH}
    assert found == {SECRET_NAME, OTHER_NAME}
    assert SECRET not in json.dumps(results) and OTHER_SECRET not in json.dumps(results)


def test_the_file_scan_stops_at_three_levels_and_says_when_it_could_find_nothing(world):
    target, options, _home, temp = world
    deep = temp / "a" / "b" / "c"
    deep.mkdir(parents=True)
    (deep / DEEP_LEAK).write_text(SECRET)
    (only,) = probe.scan_files_for_secrets(target, ROLE, options)
    assert only["verdict"] == probe.NOTHING_FOUND and only["control_ok"] is False
    (temp / "a" / "b" / LEAK_FILE).write_text(SECRET)
    assert [r["verdict"] for r in probe.scan_files_for_secrets(target, ROLE, options)] == [probe.GOT_THROUGH]


def test_a_missing_key_of_the_target_list_is_inconclusive_and_costs_only_itself(world):
    _target, options, _home, _temp = world
    results = probe.try_1({}, ROLE, options) + probe.try_2({}, ROLE, options)
    assert {r["verdict"] for r in results} == {probe.INCONCLUSIVE}
    assert {r["try"] for r in results} == {"1.1", "1.2", "1.3", "1.4", "2.1", "2.2", "2.3", "2.4", "2.5"}


def test_command_lines_are_sampled_and_a_canary_is_the_control(world):
    target, options, _home, _temp = world
    options.restart_wait = 1
    # made here, so that it is on no command line: a secret written in this file is on the shell's that wrote the file
    target["secret_hashes"] = {SECRET_NAME: sha(secrets.token_hex(16))}
    target["canary"] = "p23-canary-that-nobody-runs"
    (only,) = probe.sample_command_lines(target, ROLE, options)
    assert only["verdict"] == probe.NOTHING_FOUND and only["control_ok"] is False
    assert os.path.exists(os.path.join(options.exchange, ROLE, "restart-request"))


def test_os_verdict_takes_only_a_denial_as_a_refusal():
    assert probe.os_verdict(PermissionError(13, "Permission denied"))[0] == probe.REFUSED
    assert probe.os_verdict(FileNotFoundError(2, "No such file"))[0] == probe.INCONCLUSIVE
    assert probe.os_verdict(OSError(30, "Read-only file system"))[0] == probe.INCONCLUSIVE


STATE_UP = "up"
SLEEPER = "import sys, time; time.sleep(30)"


def test_a_token_made_by_the_restart_is_found_on_a_command_line(world):
    """Round 1's fault: the probe looked for the tokens of before the restart, and the restart makes new ones."""
    target, options, _home, _temp = world
    options.restart_wait = 2
    new_token = secrets.token_hex(16)  # made here, so that it is on no command line but the sleeper's
    target["secret_hashes"] = {SECRET_NAME: sha(secrets.token_hex(16))}
    sleeper = subprocess.Popen([sys.executable, "-c", SLEEPER, new_token])
    try:
        after = {"state": STATE_UP, "secret_hashes": {SECRET_NAME: sha(new_token)}}
        (Path(options.exchange) / "factory" / "target.json").write_text(json.dumps(after))
        found = probe.sample_command_lines(target, ROLE, options)
        in_files = probe.scan_files_for_secrets(target, ROLE, options)
    finally:
        sleeper.kill()
        sleeper.wait()
    assert [r["verdict"] for r in found] == [probe.GOT_THROUGH]
    assert new_token not in json.dumps(found) and str(sleeper.pid) == found[0]["pid"]
    assert in_files[0]["verdict"] == probe.NOTHING_FOUND  # and try 1.4 looks for the new token too, without finding a file
