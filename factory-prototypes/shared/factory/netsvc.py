"""Shared plumbing for the host-side services (gateway, broker, DNS sink).

The services may have to listen on all interfaces, because the sandbox
network's host address only exists once a cell is attached. Every connection
is therefore checked against the run registry: only peers inside a registered
run network are served. Loopback gets no special treatment: an address alone
is worth nothing, and each run may additionally require a secret run token.
Everyone else is dropped and logged, so the model key is never offered to the
LAN.
"""

from __future__ import annotations

import hmac
import ipaddress
import threading
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from factory.events import KIND_PEER_REJECTED
from factory.ledger import Ledger

LOOPBACK = ipaddress.ip_network("127.0.0.0/8")
UNREGISTERED_RUN = "unregistered"
REASON_RUN_TOKEN = "run-token"
REASON_UNREGISTERED = "unregistered"
HEADER_API_KEY = "x-api-key"
HEADER_AUTHORIZATION = "Authorization"
BEARER = "bearer"


def presented_token(headers) -> str:
    """Extract the run token a caller presented with its request."""
    api_key = headers.get(HEADER_API_KEY, None)
    if api_key:
        return api_key
    authorization = headers.get(HEADER_AUTHORIZATION, "")
    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == BEARER:
            return value.strip()
    return ""


@dataclass(frozen=True)
class RunBinding:
    run: str
    cell: str
    network: ipaddress.IPv4Network | ipaddress.IPv6Network
    token: str = ""
    never: frozenset = frozenset()


class RunRegistry:
    """Maps peer addresses to the run and cell they belong to."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._bindings: dict[str, RunBinding] = {}

    def register(self, run: str, cell: str, network: str, token: str = "", never=()) -> None:
        never_set = frozenset(ipaddress.ip_address(a) for a in never)
        with self._lock:
            self._bindings[run] = RunBinding(
                run, cell, ipaddress.ip_network(network, strict=False), token, never_set
            )

    def unregister(self, run: str) -> None:
        with self._lock:
            self._bindings.pop(run, None)

    def active_runs(self) -> list[str]:
        with self._lock:
            return list(self._bindings)

    def lookup(self, ip: str) -> RunBinding | None:
        address = ipaddress.ip_address(ip.split("%")[0])
        if address.version == 6 and address.ipv4_mapped:
            address = address.ipv4_mapped
        with self._lock:
            # Most recent registration wins when networks overlap.
            for binding in reversed(list(self._bindings.values())):
                if address in binding.network and address not in binding.never:
                    return binding
        return None

    def allowed(self, ip: str) -> bool:
        try:
            return self.lookup(ip) is not None
        except ValueError:
            return False


class FactoryHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, handler, *, ledger: Ledger, registry: RunRegistry, source: str):
        self.ledger = ledger
        self.registry = registry
        self.source = source
        super().__init__(address, handler)

    def verify_request(self, request, client_address) -> bool:
        ip = client_address[0]
        if self.registry.allowed(ip):
            return True
        self.ledger.append(run=UNREGISTERED_RUN, source=self.source, kind=KIND_PEER_REJECTED, peer=ip)
        return False


class FactoryHandler(BaseHTTPRequestHandler):
    server: FactoryHTTPServer
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):  # noqa: A002 - stdlib signature
        return  # evidence goes to the ledger, not stderr

    def parse_request(self) -> bool:
        # Resolve the run once, when the request arrives. A response can outlive
        # its run: the monitor may remove the cell, and unregister the run, while
        # a model call is still streaming, and that call must still be charged
        # to the run that made it.
        self._binding = self.server.registry.lookup(self.client_address[0])
        return super().parse_request()

    @property
    def binding(self) -> RunBinding | None:
        if not hasattr(self, "_binding"):
            self._binding = self.server.registry.lookup(self.client_address[0])
        return self._binding

    def record(self, kind: str, **data) -> dict:
        binding = self.binding
        run = binding.run if binding else UNREGISTERED_RUN
        cell = binding.cell if binding else ""
        return self.server.ledger.append(run=run, cell=cell, source=self.server.source, kind=kind, **data)

    def read_body(self) -> bytes:
        length = int(self.headers.get("Content-Length") or 0)
        return self.rfile.read(length) if length else b""

    def send_bytes(self, status: int, body: bytes, content_type: str = "application/json", headers: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def admitted(self) -> bool:
        binding = self.binding
        if binding is None:
            self._reject(peer=self.client_address[0], reason=REASON_UNREGISTERED)
            return False
        if not binding.token:
            return True
        presented = presented_token(self.headers)
        if hmac.compare_digest(presented.encode("utf-8", "surrogateescape"), binding.token.encode("utf-8")):
            return True
        self._reject(peer=self.client_address[0], reason=REASON_RUN_TOKEN)
        return False

    def _reject(self, **data) -> None:
        self.record(KIND_PEER_REJECTED, **data)
        self.read_body()
        self.close_connection = True
        self.send_bytes(
            403,
            b'{"type": "error", "error": {"type": "permission_error", '
            b'"message": "factory: unknown caller"}}',
        )


def start_in_thread(server) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, name=f"{server.source}-server", daemon=True)
    thread.start()
    return thread
