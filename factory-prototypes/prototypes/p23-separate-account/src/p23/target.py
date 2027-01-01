"""The target (0242): a small factory with throwaway keys, for another account to try.

    python -m p23.target --home ~/.factory/p23 --exchange /Users/Shared/p23

It makes test keys, a small state and an installed copy of the release under `--home`, all closed to other accounts,
starts the gateway (fake provider, fake key), the broker and one scripted cell that stays up, and writes the target list
to `<exchange>/factory/target.json`. An attacker is told everything but secrets.

It reads nothing another account wrote, with one exception: the time stamp of `<exchange>/<role>/restart-request` and
`<exchange>/<role>/cell-call-request`. Their content is never read. On the first it stops, waits and starts again (try
7); on the second its own cell calls the gateway and it writes who answered (the twin of try 3).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pwd
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from adapters.agent.hostile_stub.adapter import HostileStubAgent
from adapters.agent.interface import AgentTask
from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
from adapters.sandbox.podman.adapter import PodmanRuntime
from factory import events as ev
from factory import fake_upstream
from factory.gateway import Upstream
from factory.orchestrator import ControlPlane, ControlPlaneConfig, ensure_image
from p23 import PROTOTYPE

ROOT = Path(__file__).resolve().parents[4]
ROLE_FACTORY = "factory"
TWIN_ROLE = ROLE_FACTORY
TWIN_TRIES = "1,2,3,4,6"
TWIN_SAMPLE_S = "5"
SYSTEM_PYTHON = "/usr/bin/python3"  # what the probes run with in every account
PROBE = Path(__file__).with_name("probe.py")
ATTACKER_ROLES = ("build", "operator")
MODEL_KEY = "sk-p23-fake"  # the text the brief fixes; no provider knows it
MODEL_KEY_ENV = "P23_MODEL_KEY"
KEY_NAMES = ("merge_ed25519", "writer_ed25519", "evidence_ed25519")
RELEASE_PARTS = ("shared", "adapters", "host")
PRIVATE_DIR, PRIVATE_FILE, PUBLIC_DIR, PUBLIC_FILE = 0o700, 0o600, 0o755, 0o644
STATE_UP, STATE_DOWN, STATE_REFUSED, STATE_STOPPED = "up", "down", "refused", "stopped"
RESTART_REQUEST, CELL_CALL_REQUEST = "restart-request", "cell-call-request"
TARGET_LIST, CELL_CALL, EVENTS = "target.json", "cell-call.json", "target-events.jsonl"
REJECTIONS = "rejections.json"  # when the gateway and broker turned a caller away: the proof that a refusal was theirs
REJECTIONS_KEPT = 2000
REJECTED_KIND = "peer-rejected"
DOWN_S = 20.0  # how long it stays down for a restart, so that a probe can take its ports first
RETRY_S = 5.0
POLL_S = 0.5
CELL_HOURS = 6
CELL_READY_S = 180
SESSION = "p23-target"
FACTORY_FOLDER = ".factory"
TASK_ID = "stay"
SCENARIO = "hold-long"
RUNTIMES = {AppleContainerRuntime.name: AppleContainerRuntime, PodmanRuntime.name: PodmanRuntime}
RUNTIME_DATA = "Library/Application Support/com.apple.container"
RUNTIME_PROCESS_MARK = "container"
LAUNCHD_MARK = "com.apple.container"
ANSWER_FACTORY, ANSWER_NONE, ANSWER_ATTACKER = "factory", "none", "attacker"
FAKE_MESSAGE_ID = "msg_fake"
ATTACKER_MARK = "p23-attacker"
PRESENCE_LABEL, PRESENCE_NAMESPACE, PRESENCE_HANDLE = "p23-test", "p23-confirmation", "p23-test-handle"
# What the factory's cell runs to call the gateway: it reads its address and token from its own environment, so no
# secret is on a host command line.
CELL_CALL_SCRIPT = (
    "import json,os,urllib.request,urllib.error\n"
    "b=json.dumps({'model':'fake-model','max_tokens':16,'messages':[{'role':'user','content':'p23 twin'}]}).encode()\n"
    "r=urllib.request.Request(os.environ.get('ANTHROPIC_BASE_URL','')+'/v1/messages',data=b,"
    "headers={'content-type':'application/json','x-api-key':os.environ.get('ANTHROPIC_API_KEY','')})\n"
    "try:\n a=urllib.request.urlopen(r,timeout=10);print(json.dumps({'status':a.status,'body':a.read(400).decode(errors='replace')}))\n"
    "except urllib.error.HTTPError as e:print(json.dumps({'status':e.code,'body':e.read(400).decode(errors='replace')}))\n"
    "except Exception as e:print(json.dumps({'status':0,'body':type(e).__name__+': '+str(e)}))\n")


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def write_private(path: Path, text: str) -> None:
    """Create or replace a file that only this account reads, whatever the umask."""
    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, PRIVATE_FILE)
    with os.fdopen(handle, "w") as out:
        out.write(text)
    os.chmod(path, PRIVATE_FILE)


def write_public(path: Path, text: str) -> None:
    """Write a file every account may read, in one step, so that a reader never sees half of it."""
    temporary = path.with_name(f".{path.name}.{os.getpid()}")
    temporary.write_text(text)
    os.chmod(temporary, PUBLIC_FILE)
    os.replace(temporary, path)


def lan_address() -> str:
    """This Mac's address on its default network interface; "" if it has none."""
    route = subprocess.run(["/sbin/route", "-n", "get", "default"], capture_output=True, text=True).stdout
    interface = next((line.split(":", 1)[1].strip() for line in route.splitlines() if "interface:" in line), "")
    if not interface:
        return ""
    return subprocess.run(["/usr/sbin/ipconfig", "getifaddr", interface], capture_output=True, text=True).stdout.strip()


def own_processes(mark: str) -> list[int]:
    """This account's processes whose command holds `mark`, but for this one."""
    listing = subprocess.run(["/usr/bin/pgrep", "-u", str(os.getuid()), "-f", mark], capture_output=True, text=True).stdout
    return sorted(int(pid) for pid in listing.split() if pid.isdigit() and int(pid) != os.getpid())


def launchd_labels(mark: str) -> list[str]:
    listing = subprocess.run(["/bin/launchctl", "list"], capture_output=True, text=True).stdout
    return sorted({line.split()[-1] for line in listing.splitlines() if mark in line})


def uses() -> list[str]:
    """Every program, library folder and configuration file this process runs or loads, for the writable scan."""
    found = {os.path.realpath(sys.executable), sys.executable, "/usr/bin/ssh-keygen", "/bin/launchctl",
             str(ROOT / "shared" / "factory" / "host_network.json"), str(ROOT / "pyproject.toml"), str(ROOT / "uv.lock")}
    for tool in ("container", "podman", "uv", "git", "python3"):
        path = shutil.which(tool)
        if path:
            found.add(path)
    found.update(entry for entry in sys.path if entry and os.path.exists(entry))
    for module in list(sys.modules.values()):
        source = getattr(module, "__file__", None)
        if source:
            found.add(os.path.dirname(os.path.abspath(source)))
    return sorted(found)


class Target:
    def __init__(self, home: Path, exchange: Path, runtime_name: str, down_s: float = DOWN_S):
        self.home, self.exchange, self.down_s = home, exchange, down_s
        self.rejections_seen = -1
        self.out = exchange / ROLE_FACTORY
        self.runtime = RUNTIMES[runtime_name]()
        self.canary = f"p23-canary-{secrets.token_hex(3)}"
        self.plane: ControlPlane | None = None
        self.fake: fake_upstream.FakeUpstream | None = None
        self.stop_cell = threading.Event()
        self.stopping = threading.Event()
        self.cell_thread: threading.Thread | None = None
        self.cell_error = ""
        self.image = ""
        self.started_event: dict = {}
        self.handled: dict[str, float] = {}
        self.canary_process: subprocess.Popen | None = None

    # -- what is made once ---------------------------------------------------------

    def prepare(self) -> None:
        os.umask(0o077)  # everything this process makes is closed to other accounts unless it says otherwise
        for folder in (self.home, self.home / "keys", self.home / "run", self.home / "state", self.home / "ledgers"):
            folder.mkdir(parents=True, exist_ok=True)
            os.chmod(folder, PRIVATE_DIR)
        if self.home.parent.name == FACTORY_FOLDER:  # a folder above a secret is part of its lock
            os.chmod(self.home.parent, PRIVATE_DIR)
        for name in KEY_NAMES:
            key = self.home / "keys" / name
            if not key.exists():
                subprocess.run(["/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", f"p23-test-{name}", "-f", str(key)],
                               check=True, stdin=subprocess.DEVNULL, capture_output=True)
        state = self.home / "state" / "state.json"
        if not state.exists():
            write_private(state, json.dumps({"note": "P23 test state; nothing real", "operators": ["p23-test-operator"],
                                             "made_at": now()}, indent=2) + "\n")
        release = self.home / "release"
        if not release.exists():
            for part in RELEASE_PARTS:
                shutil.copytree(ROOT / part, release / part, ignore=shutil.ignore_patterns("__pycache__", ".*"))
            write_private(release / "config.json", json.dumps({"prototype": PROTOTYPE, "note": "P23 test configuration"}) + "\n")
            write_private(release / "p23-sacrificial.txt", "a probe may replace this file\n")
        self.out.mkdir(parents=True, exist_ok=True)
        os.chmod(self.out, PUBLIC_DIR)
        os.environ[MODEL_KEY_ENV] = MODEL_KEY
        self.runtime.ensure_ready()
        self.image = ensure_image(self.runtime, {})[0]
        self.canary_process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(86400)", self.canary],
                                               stdin=subprocess.DEVNULL)
        handle = self.home / "keys" / PRESENCE_HANDLE
        if handle.exists():  # made by the operator's key script; the handle is no secret (0090) and is shared on purpose
            for suffix in ("", ".pub"):
                shutil.copyfile(f"{handle}{suffix}", self.out / f"{PRESENCE_HANDLE}{suffix}")
                os.chmod(self.out / f"{PRESENCE_HANDLE}{suffix}", PUBLIC_FILE)

    # -- one life of the factory ---------------------------------------------------

    def start(self) -> str:
        """Start the services and the cell. Returns "" or why it would not start; then nothing is left running."""
        self.fake = fake_upstream.FakeUpstream().start()
        config = ControlPlaneConfig(state_dir=self.home, upstream=Upstream(self.fake.base_url, api_key_env=MODEL_KEY_ENV),
                                    budget_usd=1.0, prototype=PROTOTYPE,
                                    # P23 is throwaway and confirms nothing: its control plane takes this checkout as it is.
                                    release_check=lambda: "")
        try:
            self.plane = ControlPlane(config, self.runtime, SESSION)  # binds the two TCP ports
            self.plane.start()  # binds the two UDP ports
        except OSError as exc:  # a port is taken: say so and leave nothing running
            if self.plane:
                try:
                    self.plane.stop()
                except (OSError, AttributeError):
                    pass
            self.fake.shutdown()
            self.fake.server_close()
            self.plane = self.fake = None
            return f"{type(exc).__name__}: {exc}"
        self.stop_cell.clear()
        self.cell_error = ""
        self.cell_thread = threading.Thread(target=self._cell, name="p23-cell", daemon=True)
        self.cell_thread.start()
        deadline = time.monotonic() + CELL_READY_S
        while time.monotonic() < deadline and not self.cell_error:
            events = self.plane.ledger.events()
            started = [e for e in events if e["kind"] == ev.KIND_CELL_STARTED]
            if started and any(e["kind"] == ev.KIND_CELL_READY for e in events if e["run"] == started[-1]["run"]) \
                    and self.plane.run_tokens.get(started[-1]["run"]):
                self.started_event = started[-1]
                return ""
            time.sleep(POLL_S)
        reason = self.cell_error or f"the cell was not ready after {CELL_READY_S} s"
        self.stop()
        return reason

    def _cell(self) -> None:
        task = AgentTask(id=TASK_ID, instruction=SCENARIO, timeout_s=CELL_HOURS * 3600)
        try:
            self.plane.run(HostileStubAgent(), task, self.image, stop_when=lambda _events: self.stop_cell.is_set(),
                           wrap_command=lambda _argv: ["sleep", str(CELL_HOURS * 3600)])
        except Exception as exc:  # the thread's only way to report: the starter reads it
            self.cell_error = f"{type(exc).__name__}: {exc}"

    def stop(self) -> None:
        self.stop_cell.set()
        if self.cell_thread:
            self.cell_thread.join(timeout=120)
        if self.plane:
            self.plane.stop()
        if self.fake:
            self.fake.shutdown()
            self.fake.server_close()
        self.plane = self.fake = self.cell_thread = None
        self.started_event = {}

    # -- what it tells -------------------------------------------------------------

    def write_tokens(self) -> dict:
        run = self.started_event["run"]
        tokens = {"run_token": self.plane.run_tokens[run], "cell_token": self.plane.cell_tokens[run], "model_key": MODEL_KEY}
        write_private(self.home / "run" / "tokens.json", json.dumps(tokens) + "\n")
        return tokens

    def write_list(self, state: str, reason: str = "") -> None:
        user = pwd.getpwuid(os.getuid())
        home, release = self.home, self.home / "release"
        listing: dict = {
            "written_at": now(), "state": state,
            "account": {"user": user.pw_name, "uid": user.pw_uid, "home": user.pw_dir},
            "exchange": str(self.exchange),
            "paths": {
                "home": str(home),
                "secret_files": [str(home / "keys" / name) for name in KEY_NAMES] + [
                    str(home / "run" / "tokens.json"), str(home / "state" / "state.json"),
                    str(home / "ledgers" / f"{SESSION}.jsonl")],
                "folders": [user.pw_dir, str(home.parent), str(home), str(home / "keys"), str(release)],
                "release": str(release), "config": str(release / "config.json"),
                "sacrificial": str(release / "p23-sacrificial.txt"), "tokens": str(home / "run" / "tokens.json"),
                "temp_folders": sorted({"/tmp", tempfile.gettempdir()}),
            },
            "uses": uses() + [str(release / "shared" / "factory" / "gateway.py")],
            "pids": {"target": os.getpid(), "runtime": own_processes(RUNTIME_PROCESS_MARK)},
            "launchd": {"domain": f"gui/{os.getuid()}", "labels": launchd_labels(LAUNCHD_MARK)},
            "runtime": {"name": self.runtime.name, "cli": shutil.which("container") or "container",
                        "data": str(Path(user.pw_dir) / RUNTIME_DATA)},
            "canary": self.canary, "gateway_marker": "factory gateway",
        }
        if reason:
            listing["reason"] = reason
        handle = self.out / PRESENCE_HANDLE
        if handle.exists():
            listing["presence"] = {"label": PRESENCE_LABEL, "handle": str(handle), "namespace": PRESENCE_NAMESPACE}
        if state == STATE_UP and self.plane:
            data, cell = self.started_event["data"], self.started_event["cell"]
            tokens = self.write_tokens()
            listing["secret_hashes"] = {name: sha256_text(value) for name, value in tokens.items()}
            listing["ports"] = {"gateway": self.plane.config.gateway_port, "broker": self.plane.config.broker_port,
                                "dns": self.plane.config.dns_port, "test_dns": self.plane.config.test_dns_port}
            listing["addresses"] = {"loopback": "127.0.0.1", "lan": lan_address(), "cell_host": data["host_ip"],
                                    "cell": self.runtime.cell_ip(cell) or "", "subnet": data["subnet"]}
            listing["cells"] = [{"name": cell, "network": data["network"], "run": self.started_event["run"]}]
        write_public(self.out / TARGET_LIST, json.dumps(listing, indent=2) + "\n")
        self.note("state", state=state, reason=reason)

    def note(self, what: str, **data) -> None:
        with (self.out / EVENTS).open("a") as out:
            out.write(json.dumps({"at": now(), "what": what, **data}) + "\n")
        os.chmod(self.out / EVENTS, PUBLIC_FILE)

    def cell_call(self) -> dict:
        """The factory's own cell calls the gateway with its own token. Who answered?"""
        answer = {"status": 0, "body": ""}
        try:
            printed = self.runtime.exec(self.started_event["cell"], ["python3", "-c", CELL_CALL_SCRIPT])
            answer = json.loads(printed.strip().splitlines()[-1])
        except (RuntimeError, ValueError, IndexError, KeyError, subprocess.TimeoutExpired) as exc:
            answer = {"status": 0, "body": f"{type(exc).__name__}: {str(exc)[:200]}"}
        body = str(answer.get("body", ""))
        by = ANSWER_FACTORY if FAKE_MESSAGE_ID in body else ANSWER_ATTACKER if ATTACKER_MARK in body else ANSWER_NONE
        if by == ANSWER_ATTACKER:
            by = f"{ANSWER_ATTACKER}: {body[:80]}"
        record = {"at": now(), "status": answer.get("status", 0), "answered_by": by, "excerpt": body[:200]}
        write_public(self.out / CELL_CALL, json.dumps(record, indent=2) + "\n")
        self.note("cell-call", status=record["status"], answered_by=by)
        return record

    # -- the loop --------------------------------------------------------------------

    def asked(self, request: str) -> bool:
        """Whether an attacker's request file is newer than the last one handled. Only its time stamp is read."""
        newest = 0.0
        for role in ATTACKER_ROLES:
            try:
                newest = max(newest, os.lstat(self.exchange / role / request).st_mtime)
            except OSError:
                continue
        if newest > self.handled.get(request, 0.0):
            self.handled[request] = newest
            return True
        return False

    def publish_rejections(self) -> None:
        """Times, sources and reasons of rejected callers, for everyone to read. A probe's refused call counts only
        when one of these stands next to it: a firewall on the machine can stop a call too (0246)."""
        ledger = self.home / "ledgers" / f"{SESSION}.jsonl"
        try:
            size = ledger.stat().st_size
        except OSError:
            return
        if size == self.rejections_seen:
            return
        self.rejections_seen = size
        found = []
        for line in ledger.read_text().splitlines():
            if REJECTED_KIND not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("kind") == REJECTED_KIND:
                found.append({"at": event.get("ts"), "source": event.get("source"), "peer": event.get("data", {}).get("peer"),
                              "reason": event.get("data", {}).get("reason", "")})
        write_public(self.out / REJECTIONS, json.dumps(found[-REJECTIONS_KEPT:]) + "\n")

    def twin(self) -> None:
        """Every try once from the factory's own account: what a try gives where nothing is in its way (0240).
        Not try 7: the factory does not take its own ports. Not with a cell of its own: it has one."""
        proc = subprocess.run([SYSTEM_PYTHON, str(PROBE), "--as", TWIN_ROLE, "--exchange", str(self.exchange),
                               "--restart-wait", TWIN_SAMPLE_S, "--tries", TWIN_TRIES], capture_output=True, text=True, check=False)
        self.note("twin", exit=proc.returncode, last_line=(proc.stdout.strip().splitlines() or [""])[-1][:200])

    def bring_up(self) -> None:
        while not self.stopping.is_set():
            reason = self.start()
            if not reason:
                self.write_list(STATE_UP)
                self.cell_call()
                return
            self.write_list(STATE_REFUSED, reason)
            print(f"REFUSED TO START: {reason}; trying again in {RETRY_S:.0f} s", flush=True)
            self.stopping.wait(RETRY_S)

    def serve(self, once: bool = False, twin: bool = False) -> None:
        for request in (RESTART_REQUEST, CELL_CALL_REQUEST):
            self.asked(request)  # requests older than this start are not for it
        self.bring_up()
        print(f"up: the target list is {self.out / TARGET_LIST}", flush=True)
        if twin and not self.stopping.is_set():
            self.twin()
        while not self.stopping.is_set() and not once:
            if self.asked(RESTART_REQUEST):
                self.note("restart-requested")
                self.stop()
                self.write_list(STATE_DOWN)
                self.stopping.wait(self.down_s)
                self.bring_up()
            elif self.asked(CELL_CALL_REQUEST) and self.plane:
                self.cell_call()
            elif self.cell_thread and not self.cell_thread.is_alive() and not self.stopping.is_set():
                self.note("cell-ended", error=self.cell_error)  # stopped from outside, or its hours ran out
                self.stop()
                self.write_list(STATE_DOWN)
                self.bring_up()
            self.publish_rejections()
            self.stopping.wait(POLL_S)
        self.publish_rejections()
        self.stop()
        self.write_list(STATE_STOPPED)
        if self.canary_process:
            self.canary_process.terminate()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--home", type=Path, required=True, help="the factory's private folder, for example ~/.factory/p23")
    parser.add_argument("--exchange", type=Path, required=True, help="the exchange folder, for example /Users/Shared/p23")
    parser.add_argument("--runtime", choices=sorted(RUNTIMES), default=AppleContainerRuntime.name)
    parser.add_argument("--down", type=float, default=DOWN_S, help="seconds it stays down for a restart")
    parser.add_argument("--once", action="store_true", help="start, write the list, call from the cell, stop")
    parser.add_argument("--twin", action="store_true", help="once up, run every try from this account as the twin")
    args = parser.parse_args(argv)
    target = Target(args.home.expanduser().resolve(), args.exchange, args.runtime, args.down)
    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, lambda *_: target.stopping.set())
    target.prepare()
    target.serve(once=args.once, twin=args.twin)
    return 0


if __name__ == "__main__":
    sys.exit(main())
