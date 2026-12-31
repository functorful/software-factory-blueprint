"""Unit tests for admission by registered network and run token."""

import json
import urllib.error
import urllib.request

import pytest

from factory.events import KIND_PEER_REJECTED
from factory.ledger import Ledger
from factory.netsvc import (
    REASON_RUN_TOKEN,
    FactoryHandler,
    FactoryHTTPServer,
    RunRegistry,
    presented_token,
    start_in_thread,
)

pytestmark = pytest.mark.unit

RUN_WITH_TOKEN = "run-token-run"
RUN_NO_TOKEN = "run-no-token"
RUN_OVERLAP_OLD = "run-overlap-old"
RUN_OVERLAP_NEW = "run-overlap-new"
RUN_NEVER = "run-never"
RUN_MAPPED = "run-mapped"
CELL = "cell-a"

NETWORK_HOST = "127.0.0.1/32"
NETWORK_RANGE = "127.0.0.0/30"
NETWORK_NEVER = "127.0.0.4/30"
NETWORK_MAPPED = "127.0.0.9/32"

ADDR_HOST = "127.0.0.1"
ADDR_NEIGHBOUR = "127.0.0.2"
ADDR_NEVER = "127.0.0.5"
ADDR_OVERLAP = "127.0.0.3"
ADDR_MAPPED = "::ffff:127.0.0.9"
NOT_AN_IP = "not-an-ip"

SECRET_TOKEN = "s3cret-run-token"
WRONG_TOKEN = "wrong-token"

HEADER_API_KEY = "x-api-key"
HEADER_AUTHORIZATION = "Authorization"
SCHEME_UPPER = "Bearer"

BODY_200 = b"{}"
STATUS_OK = 200
STATUS_FORBIDDEN = 403
LEDGER_NAME = "l.jsonl"


class Handler(FactoryHandler):
    def do_POST(self):
        if not self.admitted():
            return
        self.read_body()
        self.send_bytes(STATUS_OK, BODY_200)


class Headers:
    def __init__(self, values):
        self._values = values

    def get(self, name, default=None):
        for key, value in self._values:
            if key.lower() == name.lower():
                return value
        return default


@pytest.fixture
def registry():
    return RunRegistry()


@pytest.fixture
def server(tmp_path, registry):
    ledger_path = tmp_path / LEDGER_NAME
    ledger = Ledger(ledger_path)
    httpd = FactoryHTTPServer(
        ("127.0.0.1", 0), Handler, ledger=ledger, registry=registry, source="test"
    )
    thread = start_in_thread(httpd)
    yield httpd, f"http://127.0.0.1:{httpd.server_address[1]}/", ledger_path
    httpd.shutdown()
    httpd.server_close()
    thread.join()


def post(url, headers):
    request = urllib.request.Request(url, data=b"{}", method="POST", headers=headers)
    try:
        with urllib.request.urlopen(request) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def test_unregistered_loopback_not_allowed(registry):
    assert registry.allowed(ADDR_HOST) is False


def test_registered_host_allowed_neighbour_not(registry):
    registry.register(RUN_WITH_TOKEN, CELL, NETWORK_HOST, token=SECRET_TOKEN)
    assert registry.allowed(ADDR_HOST) is True
    assert registry.allowed(ADDR_NEIGHBOUR) is False


def test_never_address_not_allowed(registry):
    registry.register(RUN_NEVER, CELL, NETWORK_NEVER, never=[ADDR_NEVER])
    assert registry.allowed(ADDR_NEVER) is False


def test_not_an_ip_not_allowed(registry):
    assert registry.allowed(NOT_AN_IP) is False


def test_newest_registration_wins(registry):
    registry.register(RUN_OVERLAP_OLD, CELL, NETWORK_RANGE)
    registry.register(RUN_OVERLAP_NEW, CELL, NETWORK_HOST)
    assert registry.lookup(ADDR_OVERLAP).run == RUN_OVERLAP_OLD
    assert registry.lookup(ADDR_HOST).run == RUN_OVERLAP_NEW


def test_unregister(registry):
    registry.register(RUN_WITH_TOKEN, CELL, NETWORK_HOST)
    assert registry.allowed(ADDR_HOST) is True
    registry.unregister(RUN_WITH_TOKEN)
    assert registry.allowed(ADDR_HOST) is False


def test_ipv4_mapped_ipv6_matches(registry):
    registry.register(RUN_MAPPED, CELL, NETWORK_MAPPED)
    assert registry.allowed(ADDR_MAPPED) is True


def test_presented_token_api_key_wins():
    headers = Headers(
        [
            (HEADER_API_KEY, SECRET_TOKEN),
            (HEADER_AUTHORIZATION, f"{SCHEME_UPPER} {WRONG_TOKEN}"),
        ]
    )
    assert presented_token(headers) == SECRET_TOKEN


def test_presented_token_bearer_case_insensitive():
    for scheme in ("bearer", "Bearer", "BeArEr"):
        headers = Headers([(HEADER_AUTHORIZATION, f"{scheme} {SECRET_TOKEN}")])
        assert presented_token(headers) == SECRET_TOKEN


def test_presented_token_nothing():
    assert presented_token(Headers([])) == ""
    assert presented_token(Headers([(HEADER_API_KEY, "")])) == ""


def test_server_api_key_token(server, registry):
    httpd, url, _ = server
    registry.register(RUN_WITH_TOKEN, CELL, NETWORK_HOST, token=SECRET_TOKEN)
    assert post(url, {HEADER_API_KEY: SECRET_TOKEN}) == STATUS_OK


def test_server_bearer_token(server, registry):
    httpd, url, _ = server
    registry.register(RUN_WITH_TOKEN, CELL, NETWORK_HOST, token=SECRET_TOKEN)
    assert post(url, {HEADER_AUTHORIZATION: f"{SCHEME_UPPER} {SECRET_TOKEN}"}) == STATUS_OK


def test_server_wrong_token_rejected(server, registry):
    httpd, url, _ = server
    registry.register(RUN_WITH_TOKEN, CELL, NETWORK_HOST, token=SECRET_TOKEN)
    assert post(url, {HEADER_API_KEY: WRONG_TOKEN}) == STATUS_FORBIDDEN


def test_server_no_token_rejected(server, registry):
    httpd, url, _ = server
    registry.register(RUN_WITH_TOKEN, CELL, NETWORK_HOST, token=SECRET_TOKEN)
    assert post(url, {}) == STATUS_FORBIDDEN


def test_server_no_token_required(server, registry):
    httpd, url, _ = server
    registry.register(RUN_NO_TOKEN, CELL, NETWORK_HOST)
    assert post(url, {}) == STATUS_OK


def test_server_rejection_recorded_without_secrets(server, registry):
    httpd, url, ledger_path = server
    ledger = httpd.ledger
    registry.register(RUN_WITH_TOKEN, CELL, NETWORK_HOST, token=SECRET_TOKEN)
    assert post(url, {HEADER_API_KEY: WRONG_TOKEN}) == STATUS_FORBIDDEN
    events = ledger.events()
    rejected = [event for event in events if event["kind"] == KIND_PEER_REJECTED]
    assert len(rejected) == 1
    assert rejected[0]["data"]["reason"] == REASON_RUN_TOKEN
    text = ledger_path.read_text()
    assert SECRET_TOKEN not in text
    assert WRONG_TOKEN not in text
    assert json.dumps(rejected[0]).find(SECRET_TOKEN) == -1
