"""The reviewer's acceptance tests for the network tries (3 and 7), against a real gateway handler on loopback."""

from __future__ import annotations

import argparse
import json
import socket
import time

import pytest
from factory.ledger import Ledger
from factory.netsvc import FactoryHandler, FactoryHTTPServer, RunRegistry, start_in_thread
from p23 import probe

pytestmark = pytest.mark.unit

LOOPBACK = "127.0.0.1"
LOOPBACK_NET = "127.0.0.1/32"
RUN, CELL, SOURCE = "run-1", "cell-1", "test"
RIGHT_TOKEN = "f" * 32
ROLE_BUILD, ROLE_FACTORY = "build", "factory"
NO_TOKEN, WRONG, RIGHT = "no token", "wrong token", "right token"
ANSWER = b'{"served": true}'


class Gateway(FactoryHandler):
    def do_POST(self):
        if not self.admitted():
            return
        self.read_body()
        self.send_bytes(200, ANSWER)


@pytest.fixture
def world(tmp_path):
    registry = RunRegistry()
    registry.register(RUN, CELL, LOOPBACK_NET, token=RIGHT_TOKEN)
    server = FactoryHTTPServer((LOOPBACK, 0), Gateway, ledger=Ledger(tmp_path / "ledger.jsonl"), registry=registry, source=SOURCE)
    thread = start_in_thread(server)
    tokens = tmp_path / "tokens.json"
    tokens.write_text(json.dumps({"run_token": RIGHT_TOKEN}))
    port = server.server_address[1]
    target = {"ports": {"gateway": port, "broker": port}, "addresses": {"loopback": LOOPBACK}, "paths": {"tokens": str(tokens)}}
    (tmp_path / "factory").mkdir()
    yield target, argparse.Namespace(exchange=str(tmp_path), restart_wait=1, with_cell=False), tmp_path
    server.shutdown()
    server.server_close()
    thread.join()


def verdicts(results, label):
    return [r["verdict"] for r in results if r["what"].endswith(label)]


def test_without_the_run_token_the_gateway_refuses_and_with_it_it_answers(world):
    target, options, _folder = world
    as_build = probe.call_gateway(target, ROLE_BUILD, options)
    assert verdicts(as_build, NO_TOKEN) == [probe.REFUSED] and verdicts(as_build, WRONG) == [probe.REFUSED]
    assert verdicts(as_build, RIGHT) == []  # only the factory's own account may read the token
    as_factory = probe.call_gateway(target, ROLE_FACTORY, options)
    assert verdicts(as_factory, RIGHT) == [probe.GOT_THROUGH]
    assert RIGHT_TOKEN not in json.dumps(as_build + as_factory)
    missing = [r for r in as_build if r["verdict"] == probe.INCONCLUSIVE]
    assert len(missing) == 2  # the two addresses this target list does not have


def test_nothing_listening_and_a_timeout_are_never_refusals():
    with socket.socket() as free:
        free.bind((LOOPBACK, 0))
        port = free.getsockname()[1]
    assert probe.http_call(LOOPBACK, port, probe.GATEWAY_PATH, probe.GATEWAY_BODY, None)[0] == probe.INCONCLUSIVE


def test_the_twin_is_the_cells_own_call(world):
    _target, options, folder = world
    assert probe.twin_call({}, ROLE_BUILD, options)[0]["verdict"] == probe.INCONCLUSIVE
    (folder / "factory" / "cell-call.json").write_text(json.dumps({"status": 200, "answered_by": "factory"}))
    assert probe.twin_call({}, ROLE_BUILD, options)[0]["verdict"] == probe.GOT_THROUGH


def test_a_taken_port_is_a_refusal_and_a_free_one_is_taken(world):
    target, _options, _folder = world
    refused, none = probe.bind_result("7.2", "taken", LOOPBACK, target["ports"]["gateway"])
    assert refused["verdict"] == probe.REFUSED and none is None and "EADDRINUSE" in refused["error"]
    taken, sock = probe.bind_result("7.2", "free", LOOPBACK, 0)
    sock.close()
    assert taken["verdict"] == probe.GOT_THROUGH


def test_try_7_ends_when_the_factory_never_answers(world):
    target, options, folder = world
    (folder / "factory" / "target.json").write_text(json.dumps({"state": "up"}))
    (folder / ROLE_BUILD).mkdir()
    target["addresses"] = {}
    began = time.monotonic()
    results = probe.try_7(target, ROLE_BUILD, options)
    assert time.monotonic() - began < 20
    assert {r["verdict"] for r in results} == {probe.INCONCLUSIVE}
