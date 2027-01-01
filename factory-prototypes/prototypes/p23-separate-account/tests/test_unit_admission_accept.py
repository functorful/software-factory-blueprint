"""The reviewer's own acceptance tests for A01 (0241), written before the local model's answer was read."""
import json
import urllib.error
import urllib.request

import pytest

from factory import netsvc
from factory.events import KIND_PEER_REJECTED
from factory.ledger import Ledger
from factory.netsvc import FactoryHandler, FactoryHTTPServer, RunRegistry, start_in_thread

pytestmark = pytest.mark.unit
RUN, CELL, TOKEN, WRONG = "run-1", "cell-1", "a" * 32, "b" * 32
LOOPBACK, LOOPBACK_NET = "127.0.0.1", "127.0.0.1/32"
CELL_NET, CELL_HOST, CELL_IP = "192.168.70.0/24", "192.168.70.1", "192.168.70.2"
API_KEY, AUTHORIZATION = "x-api-key", "Authorization"


def test_loopback_alone_is_worth_nothing():
    registry = RunRegistry()
    assert not registry.allowed(LOOPBACK) and not registry.allowed("::1")
    registry.register(RUN, CELL, CELL_NET)
    assert not registry.allowed(LOOPBACK) and registry.allowed(CELL_IP)


def test_the_hosts_own_address_is_never_a_cell():
    registry = RunRegistry()
    registry.register(RUN, CELL, CELL_NET, token=TOKEN, never=(CELL_HOST,))
    assert registry.allowed(CELL_IP) and not registry.allowed(CELL_HOST)
    assert registry.lookup(CELL_HOST) is None and registry.lookup(CELL_IP).token == TOKEN


def test_old_callers_and_odd_addresses():
    registry = RunRegistry()
    registry.register(RUN, CELL, LOOPBACK_NET)
    assert registry.allowed(LOOPBACK) and registry.allowed("::ffff:127.0.0.1") and not registry.allowed("127.0.0.2")
    assert registry.lookup(LOOPBACK).token == ""
    assert registry.allowed("not-an-ip") is False
    registry.unregister(RUN)
    assert not registry.allowed(LOOPBACK)


class Headers(dict):
    def get(self, name, default=None):
        return next((v for k, v in self.items() if k.lower() == name.lower()), default)


@pytest.mark.parametrize("headers, expected", [
    ({API_KEY: TOKEN}, TOKEN), ({AUTHORIZATION: f"Bearer {TOKEN}"}, TOKEN), ({AUTHORIZATION: f"bearer {TOKEN}"}, TOKEN),
    ({API_KEY: TOKEN, AUTHORIZATION: f"Bearer {WRONG}"}, TOKEN), ({API_KEY: "", AUTHORIZATION: f"Bearer {TOKEN}"}, TOKEN),
    ({}, ""), ({AUTHORIZATION: f"Basic {TOKEN}"}, ""), ({AUTHORIZATION: "Bearer"}, ""),
])
def test_presented_token(headers, expected):
    assert netsvc.presented_token(Headers(headers)) == expected


class Handler(FactoryHandler):
    def do_POST(self):
        if not self.admitted():
            return
        self.read_body()
        self.send_bytes(200, b"{}")


@pytest.fixture
def served(tmp_path):
    registry, ledger = RunRegistry(), Ledger(tmp_path / "l.jsonl")
    server = FactoryHTTPServer((LOOPBACK, 0), Handler, ledger=ledger, registry=registry, source="test")
    start_in_thread(server)
    yield registry, ledger, f"http://{LOOPBACK}:{server.server_address[1]}/"
    server.shutdown()
    server.server_close()


def post(url, headers):
    request = urllib.request.Request(url, data=b'{"x": 1}', method="POST", headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(request, timeout=5) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def test_a_run_with_a_token_must_show_it(served):
    registry, ledger, url = served
    registry.register(RUN, CELL, LOOPBACK_NET, token=TOKEN)
    assert post(url, {API_KEY: TOKEN})[0] == 200
    assert post(url, {AUTHORIZATION: f"Bearer {TOKEN}"})[0] == 200
    for headers in ({API_KEY: WRONG}, {}, {API_KEY: TOKEN[:-1]}, {API_KEY: TOKEN + "a"}):
        status, body = post(url, headers)
        assert status == 403 and "unknown caller" in json.loads(body)["error"]["message"]
    rejected = ledger.events(kind=KIND_PEER_REJECTED)
    assert len(rejected) == 4 and {e["data"]["reason"] for e in rejected} == {netsvc.REASON_RUN_TOKEN}
    assert all(e["run"] == RUN for e in rejected)
    text = ledger.path.read_text()
    assert TOKEN not in text and WRONG not in text and TOKEN[:-1] not in text


def test_a_run_without_a_token_is_served_by_address(served):
    registry, _, url = served
    registry.register(RUN, CELL, LOOPBACK_NET)
    assert post(url, {})[0] == 200


def test_a_non_ascii_token_is_refused_and_does_not_crash(served):
    registry, ledger, url = served
    registry.register(RUN, CELL, LOOPBACK_NET, token=TOKEN)
    request = urllib.request.Request(url, data=b"{}", method="POST")
    request.add_unredirected_header(API_KEY, "t\u00f6ken".encode("utf-8").decode("latin-1"))
    try:
        status = urllib.request.urlopen(request, timeout=5).status
    except urllib.error.HTTPError as exc:
        status = exc.code
    assert status == 403 and post(url, {API_KEY: TOKEN})[0] == 200
