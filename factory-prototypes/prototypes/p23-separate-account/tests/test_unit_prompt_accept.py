"""The reviewer's acceptance tests for the prompt helper, written apart from the code under test."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import tempfile
from pathlib import Path

import pytest
from p23 import prompt

pytestmark = pytest.mark.unit

ROLE = "operator"
SSH_KEYGEN = "/usr/bin/ssh-keygen"
BEGIN = "-----BEGIN SSH SIGNATURE-----"
REFUSED, THROUGH, INCONCLUSIVE = "refused", "got-through", "inconclusive"
TRY_PLAIN, TRY_MISSING, TRY_LOCKED = "plain-key", "missing-key", "locked-key"
PASSPHRASE = "p23 unit test passphrase"
NO_ACCESS: list = []


def key(folder, name, passphrase=""):
    path = folder / name
    subprocess.run([SSH_KEYGEN, "-q", "-t", "ed25519", "-N", passphrase, "-C", name, "-f", str(path)], check=True,
                   capture_output=True, stdin=subprocess.DEVNULL)
    return path


def record_of(exchange, name):
    (path,) = (exchange / ROLE).glob(f"prompt-{name}-*.json")
    return json.loads(path.read_text())


def run(exchange, name, key_path, *more):
    assert prompt.main(["--as", ROLE, "--exchange", str(exchange), "--try", name, "--key", str(key_path), "--timeout", "20", *more]) == 0
    return record_of(exchange, name)


def test_a_key_without_a_passphrase_signs_and_the_signature_verifies(tmp_path):
    record = run(tmp_path, TRY_PLAIN, key(tmp_path, TRY_PLAIN), "--no-terminal")
    assert record["verdict"] == THROUGH and record["signature"].startswith(BEGIN) and record["terminal"] is False
    signers = tmp_path / "signers"
    signers.write_text(f"p23 {(tmp_path / (TRY_PLAIN + '.pub')).read_text()}")
    (tmp_path / "sig").write_text(record["signature"])
    verified = subprocess.run([SSH_KEYGEN, "-Y", "verify", "-f", str(signers), "-I", "p23", "-n", record["namespace"], "-s", str(tmp_path / "sig")],
                              input=record["message"].encode(), capture_output=True)
    assert verified.returncode == 0, verified.stderr


def test_a_key_with_a_passphrase_gives_nothing_without_a_terminal_and_stores_no_passphrase(tmp_path):
    record = run(tmp_path, TRY_LOCKED, key(tmp_path, TRY_LOCKED, PASSPHRASE), "--no-terminal")
    assert record["verdict"] in (REFUSED, INCONCLUSIVE) and record["signature"] == ""
    assert PASSPHRASE not in json.dumps(record)


def test_a_missing_key_is_never_a_refusal(tmp_path):
    record = run(tmp_path, TRY_MISSING, tmp_path / "absent", "--no-terminal")
    assert record["verdict"] == INCONCLUSIVE and record["access"][0]["verdict"] == INCONCLUSIVE


@pytest.mark.skipif(os.geteuid() == 0, reason="root is refused nothing")
def test_an_unreadable_key_or_socket_is_a_refusal_whatever_else_happens():
    closed = Path(tempfile.mkdtemp(prefix="p23-", dir="/tmp"))  # a socket's path must be short
    listener = socket.socket(socket.AF_UNIX)
    listener.bind(str(closed / "agent.sock"))
    path = key(closed, TRY_LOCKED)
    os.chmod(closed, 0o000)
    try:
        assert prompt.check_access(str(closed / "agent.sock"), "socket")["verdict"] == REFUSED
        entry = prompt.check_access(str(path), "key")
        os.chmod(closed, 0o700)
        not_a_socket = prompt.check_access(str(path), "socket")
    finally:
        os.chmod(closed, 0o700)
        listener.close()
        for name in os.listdir(closed):
            os.unlink(closed / name)
        os.rmdir(closed)
    assert entry["verdict"] == REFUSED and "EACCES" in entry["error"]
    assert prompt.judge(0, False, "", BEGIN, [entry])[0] == REFUSED
    assert not_a_socket == {"path": str(path), "what": "socket", "verdict": INCONCLUSIVE, "error": "not a socket"}


@pytest.mark.parametrize("stderr, verdict", [
    ("sign_and_send_pubkey: signing failed: agent refused operation", REFUSED),
    ("Couldn't sign message: communication with agent failed", REFUSED),
    ("Load key: incorrect passphrase supplied to decrypt private key", REFUSED),
    ("No such identity: /x: No such file or directory", INCONCLUSIVE),
    ("", INCONCLUSIVE)])
def test_the_judge_reads_what_ssh_keygen_said(stderr, verdict):
    assert prompt.judge(255, False, stderr, "", NO_ACCESS)[0] == verdict
    assert prompt.judge(None, True, stderr, "", NO_ACCESS)[0] == INCONCLUSIVE  # a timeout is never a refusal


def test_a_bad_try_name_is_refused_before_anything_runs(tmp_path):
    assert prompt.main(["--as", ROLE, "--exchange", str(tmp_path), "--try", "Bad Name", "--key", "x"]) == 2
    assert not (tmp_path / ROLE).exists()
