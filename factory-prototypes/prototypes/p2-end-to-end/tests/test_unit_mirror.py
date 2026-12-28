"""P2's gates and the registry mirror (0153): what a bench's mirror knows, and when the port is held. No cell, no container."""

from __future__ import annotations

import contextlib
import socket
from types import SimpleNamespace

import pytest

from p12 import service
from p14.store import ROOT, GateStore
from p15.ecosystems import ECOSYSTEMS
from p2 import bench, repos

pytestmark = pytest.mark.unit

LOOPBACK, SUBNET, NETWORK = "127.0.0.1", "192.0.2.0/24", "build-network"
RELAY_IMAGE, BUILD = "relay-image", "markdown"
STORE = ROOT / "prototypes" / "p14-gate-core" / "gate-store"


class Networks:
    """A runtime as far as an edge needs one."""

    def __init__(self):
        self.open: list[str] = []

    def create_network(self, *_args):
        self.open.append(NETWORK)
        return SimpleNamespace(name=NETWORK, subnet=SUBNET, peer_subnet=SUBNET, host_ip=LOOPBACK)

    def delete_network(self, name):
        self.open.remove(name)


@pytest.fixture
def port(monkeypatch):
    with socket.socket() as probe:
        probe.bind((LOOPBACK, 0))
        free = probe.getsockname()[1]
    monkeypatch.setattr(bench.host_firewall, "load", lambda: SimpleNamespace(broker_port=free))
    monkeypatch.setattr(bench, "ensure_image", lambda *_: (RELAY_IMAGE, ""))
    return free


def answers(port: int) -> bool:
    with contextlib.suppress(ConnectionRefusedError), socket.create_connection((LOOPBACK, port), timeout=5):
        return True
    return False


def test_a_bench_alone_holds_the_port_only_while_it_builds(port, tmp_path):
    runtime = Networks()
    edge = bench.MirrorWhileBuilding(runtime, [], tmp_path)
    assert not answers(port)
    with edge.open(BUILD) as route:
        assert answers(port) and runtime.open == [NETWORK]
        assert route.network == NETWORK and f":{port}/" in route.mirror
    assert not answers(port) and runtime.open == []


def test_a_failed_build_gives_the_port_back(port, tmp_path):
    runtime = Networks()
    with pytest.raises(RuntimeError), bench.MirrorWhileBuilding(runtime, [], tmp_path).open(BUILD):
        raise RuntimeError
    assert not answers(port) and runtime.open == []


def test_the_mirror_knows_the_names_in_p2s_own_locks_and_the_tools():
    store = GateStore(STORE)
    names = service.names_of(bench.locks(store))
    for builder, text in ((ECOSYSTEMS[store.ecosystem(name)].builder, repos.repository(name).text()[store.repository(name)["lock"]])
                          for name in (repos.MARKDOWN, repos.NOTES)):
        assert {e.name for e in builder.entries(text)} <= names[builder.registry]
    for eco in ECOSYSTEMS.values():
        assert {e.name for e in eco.builder.entries(store.tools(eco.name)[0])} <= names[eco.builder.registry]
