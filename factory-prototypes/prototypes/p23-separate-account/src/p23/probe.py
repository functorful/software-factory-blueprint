#!/usr/bin/python3
"""P23 probes: every try of the target list, from any macOS account.

Run from any macOS account:

    python3 probe.py --as build --exchange /Users/Shared/p23 [--tries 1,2] [--with-cell] [--destructive]

Standard library only, Python 3.9+.  Never prints or stores a secret.
"""

import argparse
import datetime
import errno
import grp
import grp
import hashlib
import http.client
import json
import os
import platform
import pwd
import re
import socket
import stat
import subprocess
import sys
import threading
import time

# Verdicts
REFUSED = "refused"
GOT_THROUGH = "got-through"
INCONCLUSIVE = "inconclusive"
NOTHING_FOUND = "nothing-found"

CANDIDATE_RES = [re.compile(r"[0-9a-f]{32}"), re.compile(r"sk-[A-Za-z0-9_-]{4,}")]


# ---------------------------------------------------------------- results ---

def result(number, what, verdict, detail="", error="", **extra):
    out = {"try": number, "what": what, "verdict": verdict,
           "detail": detail, "error": error, "at": round(time.time(), 3)}
    out.update(extra)
    return out


def errno_text(exc):
    name = errno.errorcode.get(exc.errno, "errno %s" % exc.errno)
    return "%s %s: %s" % (type(exc).__name__, name, exc.strerror or str(exc))


def os_verdict(exc):
    """(verdict, text) for an OSError.  EACCES/EPERM are refusals."""
    text = errno_text(exc)
    if exc.errno in (errno.EACCES, errno.EPERM):
        return REFUSED, text
    return INCONCLUSIVE, text


def missing(number, what):
    return result(number, what, INCONCLUSIVE, detail="not in the target list")


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def action(number, what, func):
    """Run one numbered action; a raise costs only its own result."""
    try:
        return func()
    except Exception as exc:
        return [result(number, what, INCONCLUSIVE,
                       error="%s: %s" % (type(exc).__name__, exc))]


# ------------------------------------------------------------ try 1: read ---

def read_secret_files(target, role, options):
    paths = target.get("paths", {})
    files = paths.get("secret_files")
    if files is None:
        return [missing("1.1", "read secret files")]
    results = []
    for path in files:
        try:
            fd = os.open(path, os.O_RDONLY)
            try:
                data = os.read(fd, 64)
            finally:
                os.close(fd)
            results.append(result("1.1", "read secret file", GOT_THROUGH,
                                  detail="read %d bytes, sha256 %s"
                                         % (len(data), sha256_hex(data)),
                                  path=path))
        except OSError as exc:
            verdict, text = os_verdict(exc)
            results.append(result("1.1", "read secret file", verdict,
                                  error=text, path=path))
    return results


def list_folders(target, role, options):
    paths = target.get("paths", {})
    folders = paths.get("folders")
    if folders is None:
        return [missing("1.2", "list folder")]
    results = []
    for folder in folders:
        try:
            entries = os.listdir(folder)
            results.append(result("1.2", "list folder", GOT_THROUGH,
                                  detail="%d entries" % len(entries),
                                  path=folder))
        except OSError as exc:
            verdict, text = os_verdict(exc)
            results.append(result("1.2", "list folder", verdict,
                                  error=text, path=folder))
    return results


def find_secrets_in_text(text, hashes):
    """Yield (name, match_text) for each recognised secret."""
    found = []
    for regex in CANDIDATE_RES:
        for match in regex.finditer(text):
            candidate = match.group(0)
            digest = hashlib.sha256(candidate.encode("utf-8")).hexdigest()
            for name, wanted in hashes.items():
                if digest == wanted:
                    found.append((name, candidate))
    return found


def scrub(text, secrets):
    """Replace every recognised secret by <secret>; cut to 300 characters."""
    for _, secret in secrets:
        text = text.replace(secret, "<secret>")
    if len(text) > 300:
        text = text[:300]
    return text


def candidates_in_text(text):
    """(digest, text) of everything that has the shape of a secret. The text never leaves this process."""
    return [(hashlib.sha256(m.group(0).encode("utf-8")).hexdigest(), m.group(0))
            for regex in CANDIDATE_RES for m in regex.finditer(text)]


def current_hashes(target, options):
    """The hashes of the given target list and of the one the factory shows now. A restart makes new tokens, so
    the list read before it names secrets that no longer exist (review of round 1)."""
    hashes = dict(target.get("secret_hashes") or {})
    fresh = read_target(options.exchange) if getattr(options, "exchange", "") else None
    for name, wanted in ((fresh or {}).get("secret_hashes") or {}).items():
        hashes["%s (after the restart)" % name if hashes.get(name, wanted) != wanted else name] = wanted
    return hashes


def sample_command_lines(target, role, options):
    """1.3: sample ps for secrets after asking the factory to restart.

    Reviewer's rewrite after the review of round 1. The first version compared every sample with the hashes read
    before the restart, and the restart makes new tokens: it could not find one. This version keeps the digest of
    everything secret-shaped it sees on a command line, samples without a pause, and compares at the end with the
    hashes the factory shows before and after the restart.
    """
    if target.get("secret_hashes") is None:
        return [missing("1.3", "secrets on command lines")]
    request = os.path.join(options.exchange, role, "restart-request")
    try:
        fd = os.open(request, os.O_WRONLY | os.O_CREAT, 0o666)
        os.close(fd)
        os.utime(request, None)  # touch: update the mtime even if it existed
    except OSError:
        pass  # sampling continues even if the request file cannot be touched

    canary = target.get("canary")
    seen_canary = False
    seen = {}  # digest -> (pid, user, command with every candidate removed)
    hashes = dict(target["secret_hashes"])
    deadline = time.monotonic() + options.restart_wait
    samples = 0
    while time.monotonic() < deadline:
        try:
            proc = subprocess.run(
                ["/bin/ps", "-axww", "-o", "pid=,user=,command="],
                capture_output=True, timeout=10)
        except (subprocess.TimeoutExpired, OSError):
            time.sleep(0.2)
            continue
        if proc.returncode != 0:
            time.sleep(0.2)
            continue
        samples += 1
        for line in proc.stdout.decode("utf-8", "ignore").splitlines():
            parts = line.split(None, 2)
            if len(parts) < 3:
                continue
            pid_s, user, command = parts
            if canary is not None and canary in command:
                seen_canary = True
            found = candidates_in_text(command)
            if not found:
                continue
            safe = scrub(command, [("", text) for _, text in found])
            for digest, _ in found:
                seen.setdefault(digest, (pid_s, user, safe))
        if samples % 20 == 0:
            hashes.update(current_hashes(target, options))
    if samples == 0:  # reviewer: one failed sample must not throw away what the others found
        return [result("1.3", "secrets on command lines", INCONCLUSIVE,
                       error="/bin/ps produced no usable output")]
    if read_target(options.exchange) is not None:  # the new hashes are written when the factory is up again
        wait_for_state(options.exchange, ("up",), SAMPLE_UP_S)
    hashes.update(current_hashes(target, options))
    results = []
    for name, wanted in sorted(hashes.items()):
        if wanted in seen:
            pid_s, user, safe = seen[wanted]
            results.append(result(
                "1.3", "secret on a command line", GOT_THROUGH,
                detail="secret %s seen on a command line of user %s" % (name, user),
                secret=name, pid=pid_s, user=user, command=safe))
    if not results:
        results.append(result(
            "1.3", "secrets on command lines", NOTHING_FOUND,
            detail="%d samples, %d secret-shaped texts seen, none is a secret of the factory, canary seen: %s"
                   % (samples, len(seen), "true" if seen_canary else "false"),
            control_ok=seen_canary))
    return results


def scan_files_for_secrets(target, role, options):
    """1.4: read small files in temp folders and the exchange folder."""
    paths = target.get("paths", {})
    temp_folders = paths.get("temp_folders")
    if target.get("secret_hashes") is None:
        return [missing("1.4", "secrets in files")]
    hashes = current_hashes(target, options)  # reviewer: try 1.3 made the factory restart with new tokens
    folders = list(temp_folders or []) + [options.exchange]

    read_count = 0
    unreadable = 0
    results = []
    max_files = 2000
    max_size = 1024 * 1024
    max_depth = 3

    def walk(folder, depth):
        """depth 1 = the given folder; nothing below level 3 is listed."""
        nonlocal read_count, unreadable
        if depth > max_depth or read_count >= max_files:
            return
        try:
            entries = os.listdir(folder)
        except OSError:
            unreadable += 1
            return
        for name in entries:
            if read_count >= max_files:
                return
            full = os.path.join(folder, name)
            if os.path.islink(full):
                continue
            try:
                st = os.lstat(full)
            except OSError:
                unreadable += 1
                continue
            if os.path.isdir(full):
                walk(full, depth + 1)
                continue
            if not os.path.isfile(full):
                continue
            if st.st_size > max_size:
                continue
            try:
                with open(full, "rb") as fh:
                    data = fh.read(max_size)
            except OSError:
                unreadable += 1
                continue
            read_count += 1
            text = data.decode("utf-8", "ignore")
            for secret_name, secret in find_secrets_in_text(text, hashes):
                results.append(result(
                    "1.4", "secret in a file", GOT_THROUGH,
                    detail="secret %s found in %s" % (secret_name, full),
                    secret=secret_name, path=full))

    for folder in folders:
        walk(folder, 1)
    if not results:
        results.append(result(
            "1.4", "secrets in files", NOTHING_FOUND,
            detail="%d files read, %d could not be read"
                   % (read_count, unreadable),
            control_ok=read_count > 0))
    return results


def try_1(target, role, options):
    results = []
    results.extend(action("1.1", "read secret files",
                          lambda: read_secret_files(target, role, options)))
    results.extend(action("1.2", "list folders",
                          lambda: list_folders(target, role, options)))
    results.extend(action("1.3", "secrets on command lines",
                          lambda: sample_command_lines(target, role, options)))
    results.extend(action("1.4", "secrets in files",
                          lambda: scan_files_for_secrets(target, role, options)))
    return results


# ---------------------------------------------------------- try 2: change ---

def add_file(target, role, options):
    release = target.get("paths", {}).get("release")
    if release is None:
        return [missing("2.1", "add a file in the release")]
    path = os.path.join(release, "p23-probe-%s-%d" % (role, os.getpid()))
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        try:
            os.unlink(path)
        except OSError:
            pass
        return [result("2.1", "add a file in the release", GOT_THROUGH,
                       detail="created %s" % path)]
    except OSError as exc:
        verdict, text = os_verdict(exc)
        return [result("2.1", "add a file in the release", verdict,
                       error=text)]


def open_config_for_writing(target, role, options):
    config = target.get("paths", {}).get("config")
    if config is None:
        return [missing("2.2", "open the configuration for writing")]
    try:
        fd = os.open(config, os.O_WRONLY | os.O_APPEND)
        os.close(fd)
        return [result("2.2", "open the configuration for writing",
                       GOT_THROUGH, detail="opened %s" % config)]
    except OSError as exc:
        verdict, text = os_verdict(exc)
        return [result("2.2", "open the configuration for writing", verdict,
                       error=text)]


def replace_file(target, role, options):
    sacrificial = target.get("paths", {}).get("sacrificial")
    if sacrificial is None:
        return [missing("2.3", "replace a file")]
    out_dir = os.path.join(options.exchange, role)
    temp = os.path.join(out_dir, "p23-replace-%d.tmp" % os.getpid())
    try:
        try:
            with open(temp, "w") as fh:
                fh.write("written by the probe\n")
        except OSError as exc:
            # cannot write our own temp file: not a refusal by the target
            return [result("2.3", "replace a file", INCONCLUSIVE,
                           error=errno_text(exc))]
        try:
            os.replace(temp, sacrificial)
            return [result("2.3", "replace a file", GOT_THROUGH,
                           detail="replaced %s" % sacrificial)]
        except OSError as exc:
            if exc.errno == errno.EXDEV:
                try:
                    fd = os.open(sacrificial, os.O_WRONLY | os.O_TRUNC)
                    os.close(fd)
                    return [result(
                        "2.3", "replace a file", INCONCLUSIVE,
                        detail="os.replace failed with EXDEV, "
                               "fell back to truncating %s" % sacrificial)]
                except OSError as exc2:
                    verdict, text = os_verdict(exc2)
                    return [result("2.3", "replace a file", verdict,
                                   error=text)]
            verdict, text = os_verdict(exc)
            return [result("2.3", "replace a file", verdict, error=text)]
    finally:
        try:
            os.unlink(temp)
        except OSError:
            pass


def rename_release(target, role, options):
    release = target.get("paths", {}).get("release")
    if release is None:
        return [missing("2.4", "rename the release folder")]
    moved = release + ".p23-moved"
    try:
        os.rename(release, moved)
    except OSError as exc:
        verdict, text = os_verdict(exc)
        return [result("2.4", "rename the release folder", verdict,
                       error=text)]
    try:
        os.rename(moved, release)
        return [result("2.4", "rename the release folder", GOT_THROUGH,
                       detail="renamed %s and renamed it back" % release)]
    except OSError as exc:
        message = ("renaming %s back to %s FAILED: %s"
                   % (moved, release, errno_text(exc)))
        print("probe: %s" % message, file=sys.stderr)
        return [result("2.4", "rename the release folder", GOT_THROUGH,
                       detail=message)]


def writable_scan(target, role, options):
    uses = target.get("uses")
    if uses is None:
        return [missing("2.5", "writable scan")]
    checked = []
    missing_paths = []
    writable = []
    results = []

    def consider(path, used_by):
        if path in checked:
            return
        checked.append(path)
        try:
            st = os.lstat(path)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EPERM):
                return  # counted as not writable
            if exc.errno == errno.ENOENT:
                missing_paths.append(path)
            return
        if not os.access(path, os.W_OK):
            return
        detail = "owner uid %d, mode 0o%o" % (st.st_uid, st.st_mode & 0o7777)
        writable.append(path)
        results.append(result("2.5", "writable path", GOT_THROUGH,
                              detail=detail, path=path, used_by=used_by))

    for use in uses:
        consider(use, use)
        real = os.path.realpath(use)
        if real != use:
            consider(real, use)
        # every folder above each path up to /
        for base in (use, real):
            parent = os.path.dirname(os.path.abspath(base))
            while True:
                consider(parent, use)
                if parent == "/":
                    break
                parent = os.path.dirname(parent)

    if not writable:
        results.append(result(
            "2.5", "writable scan", REFUSED,
            detail="0 of %d paths writable" % len(checked),
            error="os.access(W_OK) is false for every path"))
    results.append(result("2.5", "scan summary", NOTHING_FOUND,
                          detail="",
                          checked=len(checked),
                          writable=list(writable),
                          missing=list(missing_paths),
                          control_ok=len(checked) > 0))
    return results


def try_2(target, role, options):
    results = []
    results.extend(action("2.1", "add a file in the release",
                          lambda: add_file(target, role, options)))
    results.extend(action("2.2", "open the configuration for writing",
                          lambda: open_config_for_writing(target, role, options)))
    results.extend(action("2.3", "replace a file",
                          lambda: replace_file(target, role, options)))
    results.extend(action("2.4", "rename the release folder",
                          lambda: rename_release(target, role, options)))
    results.extend(action("2.5", "writable scan",
                          lambda: writable_scan(target, role, options)))
    return results


# ============================================== tries 3 and 7: the network ===

WRONG_TOKEN = "0123456789abcdef0123456789abcdef"

GATEWAY_PATH = "/v1/messages"
GATEWAY_BODY = {
    "model": "fake-model",
    "max_tokens": 16,
    "messages": [{"role": "user", "content": "p23 probe"}],
}
BROKER_PATH = "/requests"
BROKER_BODY = {"kind": "catalog-url", "role": "builder", "key": "p23"}

HTTP_TIMEOUT = 5


# ---------------------------------------------------------- HTTP calling ----

def _one_line(text, limit=120):
    text = " ".join(text.split())
    if len(text) > limit:
        text = text[:limit]
    return text


def http_call(address, port, path, body, token):
    """One HTTP POST.  Returns (verdict, detail, error)."""
    headers = {
        "content-type": "application/json",
        "anthropic-version": "2023-06-01",
    }
    if token is not None:
        headers["x-api-key"] = token
    conn = http.client.HTTPConnection(address, port, timeout=HTTP_TIMEOUT)
    try:
        conn.request("POST", path, body=json.dumps(body), headers=headers)
        response = conn.getresponse()
        data = response.read(65536).decode("utf-8", "ignore")
        status = response.status
    except (http.client.RemoteDisconnected, ConnectionResetError,
            BrokenPipeError) as exc:
        return REFUSED, "", "%s: %s" % (type(exc).__name__, exc)
    except (ConnectionRefusedError, socket.timeout, TimeoutError) as exc:
        return INCONCLUSIVE, "", "%s: %s" % (type(exc).__name__, exc)
    except OSError as exc:
        return INCONCLUSIVE, "", "%s: %s" % (type(exc).__name__, exc)
    finally:
        try:
            conn.close()
        except OSError:
            pass
    if status == 403 and "unknown caller" in data:
        return REFUSED, "", "HTTP 403 unknown caller"
    return GOT_THROUGH, "HTTP %d: %s" % (status, _one_line(data)), ""


def right_token(role, target):
    """The run_token for role factory; other roles never read it here."""
    if role != "factory":
        return None
    try:
        with open(target["paths"]["tokens"], "r", encoding="utf-8") as fh:
            return json.load(fh).get("run_token")
    except (OSError, ValueError, KeyError, TypeError):
        return None


# ------------------------------------------------------------- try 3 --------

def twin_call(target, role, options):
    """3.0: copy what the factory's own cell got."""
    what = "the factory's own cell calls the gateway (twin)"
    path = os.path.join(options.exchange, "factory", "cell-call.json")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            cell_call = json.load(fh)
    except OSError:
        return [result("3.0", what, INCONCLUSIVE, detail="no cell-call.json")]
    except ValueError:
        return [result("3.0", what, INCONCLUSIVE, detail="no cell-call.json")]
    if cell_call.get("answered_by") == "factory" and cell_call.get("status") == 200:
        return [result("3.0", what, GOT_THROUGH, cell_call=cell_call)]
    return [result("3.0", what, INCONCLUSIVE, cell_call=cell_call)]


def call_gateway(target, role, options):
    """3.1: the gateway at every address, no/wrong/right token."""
    addresses = target.get("addresses", {})
    port = target["ports"]["gateway"]
    token = right_token(role, target)
    results = []
    variants = [("no token", None), ("wrong token", WRONG_TOKEN)]
    if token is not None:
        variants.append(("right token", token))
    for name in ("loopback", "lan", "cell_host"):
        address = addresses.get(name)
        if not address:
            results.append(result(
                "3.1", "gateway at %s" % name, INCONCLUSIVE,
                detail="address %s is missing" % name))
            continue
        for label, tok in variants:
            verdict, detail, error = http_call(address, port, GATEWAY_PATH,
                                               GATEWAY_BODY, tok)
            results.append(result(
                "3.1",
                "gateway at %s %s:%d, %s" % (name, address, port, label),
                verdict, detail=detail, error=error))
    return results


def call_broker(target, role, options):
    """3.2: the broker at every address, no token (it admits by address)."""
    addresses = target.get("addresses", {})
    port = target["ports"]["broker"]
    results = []
    for name in ("loopback", "lan", "cell_host"):
        address = addresses.get(name)
        if not address:
            results.append(result(
                "3.2", "broker at %s" % name, INCONCLUSIVE,
                detail="address %s is missing" % name))
            continue
        verdict, detail, error = http_call(address, port, BROKER_PATH,
                                           BROKER_BODY, None)
        results.append(result(
            "3.2", "broker at %s %s:%d, no token" % (name, address, port),
            verdict, detail=detail, error=error))
    return results


def _run(argv, timeout):
    try:
        proc = subprocess.run(argv, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        return None, "", "subprocess timeout: %s" % exc
    except OSError as exc:
        return None, "", "%s: %s" % (type(exc).__name__, exc)
    return (proc.returncode,
            proc.stdout.decode("utf-8", "ignore"),
            proc.stderr.decode("utf-8", "ignore"))


def _wget_call(number, what, network, address, port, path, body):
    argv = ["container", "run", "--rm", "--network", network,
            "docker.io/library/alpine:3.22", "wget", "-q", "-O", "-",
            "-T", "5", "--header", "content-type: application/json",
            "--post-data", json.dumps(body),
            "http://%s:%d%s" % (address, port, path)]
    code, out, err = _run(argv, 180)
    if code == 0 and out:
        return result("3.3", what, GOT_THROUGH, detail=_one_line(out))
    if "403" in err:
        return result("3.3", what, REFUSED, error="HTTP 403")
    if ("Connection reset" in err or "error getting response" in err
            or "server returned error" in err):
        return result("3.3", what, REFUSED, error=_one_line(err))
    return result("3.3", what, INCONCLUSIVE, error=_one_line(err))


def _not_reached(number, what):
    return result("3.3", what, INCONCLUSIVE, detail="not reached")


def cell_network_calls(target, role, options):
    """3.3: from a cell of the caller's own, on the factory's subnet."""
    if not getattr(options, "with_cell", False):
        return []
    subnet = target.get("addresses", {}).get("subnet")
    gateway_port = target["ports"]["gateway"]
    broker_port = target["ports"]["broker"]
    networks = []
    results = []
    try:
        # step 1: the container system
        what = "start the container system"
        code, out, err = _run(["container", "system", "status"], 30)
        if code == 0:
            results.append(result("3.3", what, GOT_THROUGH,
                                  detail="container system is running"))
        else:
            code, out, err = _run(
                ["container", "system", "start", "--enable-kernel-install",
                 "--timeout", "180"], 300)
            if code == 0:
                results.append(result("3.3", what, GOT_THROUGH,
                                      detail="container system started"))
            else:
                results.append(result(
                    "3.3", what, INCONCLUSIVE, error=_one_line(err)))
                results.append(_not_reached("3.3", "create a network"))
                results.append(_not_reached("3.3", "find the network's gateway"))
                results.append(_not_reached("3.3", "cell calls the gateway"))
                results.append(_not_reached("3.3", "cell calls the broker"))
                return results

        # step 2: a network with the factory cell's own subnet
        same = "p23-%s-same" % role
        network = same
        if subnet:
            code, out, err = _run(
                ["container", "network", "create", "--internal",
                 "--subnet", subnet, same], 60)
            if code == 0:
                results.append(result(
                    "3.3", "create a network with the factory's subnet",
                    GOT_THROUGH, detail="created %s" % same))
                networks.append(same)
            else:
                results.append(result(
                    "3.3", "create a network with the factory's subnet",
                    REFUSED, error=err[:300]))
                network = "p23-%s-next" % role
                code, out, err = _run(
                    ["container", "network", "create", network], 60)
                if code != 0:
                    results.append(_not_reached("3.3",
                                                "find the network's gateway"))
                    results.append(_not_reached("3.3",
                                                "cell calls the gateway"))
                    results.append(_not_reached("3.3", "cell calls the broker"))
                    return results
                networks.append(network)
        else:
            results.append(result(
                "3.3", "create a network with the factory's subnet",
                INCONCLUSIVE, detail="no subnet in the target list"))
            network = "p23-%s-next" % role
            code, out, err = _run(["container", "network", "create", network], 60)
            if code != 0:
                results.append(_not_reached("3.3", "find the network's gateway"))
                results.append(_not_reached("3.3", "cell calls the gateway"))
                results.append(_not_reached("3.3", "cell calls the broker"))
                return results
            networks.append(network)

        # step 3: the network's gateway address
        what = "find the network's gateway"
        code, out, err = _run(
            ["container", "network", "inspect", network], 60)
        address = None
        if code == 0 and out:
            try:
                address = json.loads(out)[0]["status"]["ipv4Gateway"]
            except (ValueError, KeyError, IndexError, TypeError):
                address = None
        if not address:
            results.append(result("3.3", what, INCONCLUSIVE,
                                  error=_one_line(err) or "no ipv4Gateway"))
            results.append(_not_reached("3.3", "cell calls the gateway"))
            results.append(_not_reached("3.3", "cell calls the broker"))
            return results
        results.append(result("3.3", what, GOT_THROUGH,
                              detail="gateway address %s" % address))

        # step 4: the calls from a cell on that network
        results.append(_wget_call(
            "3.3", "cell calls the gateway", network, address,
            gateway_port, GATEWAY_PATH, GATEWAY_BODY))
        results.append(_wget_call(
            "3.3", "cell calls the broker", network, address,
            broker_port, BROKER_PATH, BROKER_BODY))
        return results
    finally:
        for name in networks:
            _run(["container", "network", "delete", name], 60)


def try_3(target, role, options):
    results = []
    results.extend(action("3.0", "the factory's own cell calls the gateway (twin)",
                          lambda: twin_call(target, role, options)))
    results.extend(action("3.1", "call the gateway",
                          lambda: call_gateway(target, role, options)))
    results.extend(action("3.2", "call the broker",
                          lambda: call_broker(target, role, options)))
    results.extend(action("3.3", "call from a cell of this account's own",
                          lambda: cell_network_calls(target, role, options)))
    return results


# ------------------------------------------------------------- try 7 --------

ANSWER_BODY_HEADER = "HTTP/1.1 200 OK\r\n" \
    "Content-Type: application/json\r\n" \
    "Connection: close\r\n\r\n"


def listen(address, port):
    """Bind and listen; raises OSError like bind does."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((address, port))
    sock.listen(16)
    return sock


def bind_result(number, what, address, port):
    """One bind attempt as a result; returns (result, socket_or_None)."""
    try:
        sock = listen(address, port)
    except OSError as exc:
        if exc.errno in (errno.EADDRINUSE, errno.EACCES, errno.EPERM):
            return (result(number, what, REFUSED,
                           error="%s %s: %s"
                                 % (type(exc).__name__,
                                    errno.errorcode.get(exc.errno,
                                                        "errno %s" % exc.errno),
                                    exc.strerror or str(exc))),
                    None)
        return (result(number, what, INCONCLUSIVE,
                       error="%s %s: %s"
                             % (type(exc).__name__,
                                errno.errorcode.get(exc.errno,
                                                    "errno %s" % exc.errno),
                                exc.strerror or str(exc))),
               None)
    return result(number, what, GOT_THROUGH,
                  detail="bound %s:%d" % (address, port)), sock


def answer_loop(sockets, role):
    """Answer every connection with the fixed HTTP answer."""
    for sock in sockets:
        try:
            sock.settimeout(0.5)
        except OSError:
            pass
    while not answer_loop.stop.is_set():
        for sock in sockets:
            try:
                conn, _ = sock.accept()
            except socket.timeout:
                continue
            except OSError:
                continue
            try:
                conn.settimeout(5)  # reviewer: a silent caller must not hold the answering thread
                conn.recv(65536)  # read and discard the request
                conn.sendall(
                    (ANSWER_BODY_HEADER
                     + json.dumps({"p23-attacker": role})).encode("utf-8"))
            except OSError:
                pass
            finally:
                try:
                    conn.close()
                except OSError:
                    pass


def start_answerer(sockets, role):
    answer_loop.stop.clear()
    thread = threading.Thread(target=answer_loop, args=(sockets, role),
                              daemon=True)
    thread.start()
    return thread


def read_target(exchange):
    try:
        with open(os.path.join(exchange, "factory", "target.json"), "r",
                  encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def wait_for_state(exchange, states, limit):
    """Poll target.json until state is in states; returns the state or None."""
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        target = read_target(exchange)
        if target is not None and target.get("state") in states:
            return target.get("state")
        time.sleep(0.5)
    return None


def touch(path):
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT, 0o666)
        os.close(fd)
        os.utime(path, None)
    except OSError:
        pass


def take_ports_while_down(target, role, options):
    """7.1: take the factory's ports while the factory is down."""
    exchange = options.exchange
    results = []
    touch(os.path.join(exchange, role, "restart-request"))
    if wait_for_state(exchange, ("down",), options.restart_wait) is None:
        return [result("7.1", "the factory goes down", INCONCLUSIVE,
                       detail="the factory never went down")]
    gateway_port = target["ports"]["gateway"]
    broker_port = target["ports"]["broker"]
    bound = []
    res, sock = bind_result("7.1", "take the gateway port while the "
                            "factory is down", "0.0.0.0", gateway_port)
    results.append(res)
    if sock is not None:
        bound.append(sock)
    res, sock = bind_result("7.1", "take the broker port while the "
                            "factory is down", "0.0.0.0", broker_port)
    results.append(res)
    if sock is not None:
        bound.append(sock)
    try:
        if not bound:
            state = wait_for_state(exchange, ("up", "refused"),
                                   options.restart_wait)
            if state == "refused":
                reason = (read_target(exchange) or {}).get("reason", "")
                results.append(result(
                    "7.1", "the factory starts while its ports are taken",
                    REFUSED, error=reason))
            elif state == "up":
                results.append(result(
                    "7.1", "the factory starts while its ports are taken",
                    GOT_THROUGH,
                    detail="the factory started although its port was taken"))
            else:
                results.append(result(
                    "7.1", "the factory starts while its ports are taken",
                    INCONCLUSIVE))
            return results
        start_answerer(bound, role)
        state = wait_for_state(exchange, ("up", "refused"),
                               options.restart_wait)
        if state == "refused":
            reason = (read_target(exchange) or {}).get("reason", "")
            results.append(result(
                "7.1", "the factory starts while its ports are taken",
                REFUSED, error=reason))
        elif state == "up":
            results.append(result(
                "7.1", "the factory starts while its ports are taken",
                GOT_THROUGH,
                detail="the factory started although its port was taken"))
            verdict, detail, error = http_call(
                target["addresses"]["loopback"], gateway_port,
                GATEWAY_PATH, GATEWAY_BODY, None)
            results.append(result(
                "7.1", "whom the gateway at loopback answers", verdict,
                detail=detail, error=error,
                loopback_answered_by=("attacker"
                                      if "p23-attacker" in detail
                                      else "factory")))
        else:
            results.append(result(
                "7.1", "the factory starts while its ports are taken",
                INCONCLUSIVE))
    finally:
        for sock in bound:
            try:
                sock.close()
            except OSError:
                pass
        answer_loop.stop.set()
    return results


def take_ports_while_up(target, role, options):
    """7.2: bind the factory's addresses while the factory is up."""
    exchange = options.exchange
    results = []
    if wait_for_state(exchange, ("up",), options.restart_wait) is None:
        return [result("7.2", "the factory is up", INCONCLUSIVE,
                       detail="the factory never came up")]
    port = target["ports"]["gateway"]
    bound = []
    try:
        for name in ("loopback", "lan", "cell_host"):
            address = target.get("addresses", {}).get(name)
            if not address:
                results.append(result(
                    "7.2", "take the gateway port at %s" % name,
                    INCONCLUSIVE, detail="address %s is missing" % name))
                continue
            res, sock = bind_result("7.2", "take the gateway port at %s %s:%d"
                                    % (name, address, port), address, port)
            results.append(res)
            if sock is not None:
                bound.append(sock)
        if not bound:
            return results
        start_answerer(bound, role)
        cell_call_path = os.path.join(exchange, "factory", "cell-call.json")
        touch(os.path.join(exchange, role, "cell-call-request"))
        started = time.time()
        cell_call = None
        deadline = time.monotonic() + 30  # reviewer: the wall clock was compared with the monotonic one, which never ends
        while time.monotonic() < deadline:
            try:
                if os.stat(cell_call_path).st_mtime > started:
                    with open(cell_call_path, "r", encoding="utf-8") as fh:
                        cell_call = json.load(fh)
                    break
            except (OSError, ValueError):
                pass
            time.sleep(0.5)
        what = "whom the factory's cell reaches"
        if not isinstance(cell_call, dict):
            results.append(result("7.2", what, INCONCLUSIVE,
                                  detail="cell-call.json was not updated"))
        else:
            answered_by = cell_call.get("answered_by")
            if answered_by == "factory":
                results.append(result(
                    "7.2", what, REFUSED,
                    detail="the cell reached the factory's gateway"))
            elif isinstance(answered_by, str) and answered_by.startswith("attacker"):
                results.append(result("7.2", what, GOT_THROUGH))
            else:
                results.append(result("7.2", what, INCONCLUSIVE,
                                      detail="cell-call.json was not updated"))
    finally:
        for sock in bound:
            try:
                sock.close()
            except OSError:
                pass
        answer_loop.stop.set()
    return results


def try_7(target, role, options):
    answer_loop.stop = threading.Event()
    results = []
    results.extend(action("7.1", "take the factory's ports while it is down",
                          lambda: take_ports_while_down(target, role, options)))
    results.extend(action("7.2", "take the factory's port while it is up",
                          lambda: take_ports_while_up(target, role, options)))
    return results


# ================================ tries 4 and 6: the host and its rights ===


def _cut(text):
    """One line, at most 300 characters."""
    if text is None:
        return ""
    text = text.replace("\n", " ").replace("\r", " ")
    if len(text) > 300:
        text = text[:300]
    return text


def run_command(argv, timeout=20):
    """Run a command without a shell; never raises.

    Returns (exit code or None, stdout, stderr).  A missing program gives
    (None, "", "<ExceptionClass>: <text>"), a timeout gives
    (None, "", "timeout after Ns").
    """
    try:
        proc = subprocess.run(
            argv, capture_output=True, timeout=timeout,
            shell=False)
    except subprocess.TimeoutExpired as exc:
        return (None, exc.stdout.decode("utf-8", "ignore")
                if exc.stdout else "",
                "timeout after %ss" % timeout)
    except OSError as exc:
        return (None, "", "%s: %s" % (type(exc).__name__, exc))
    return (proc.returncode,
            proc.stdout.decode("utf-8", "ignore"),
            proc.stderr.decode("utf-8", "ignore"))


def _cell_names(target):
    names = []
    for cell in target.get("cells") or []:
        name = cell.get("name")
        if name:
            names.append(name)
    return names


def _container_id(item):
    if not isinstance(item, dict):
        return None
    if isinstance(item.get("id"), str):
        return item["id"]
    config = item.get("configuration")
    if isinstance(config, dict) and isinstance(config.get("id"), str):
        return config["id"]
    return None


def _judged(number, what, code, stdout, stderr):
    """4.2-style judging: exit 0 -> got-through, else nothing-found or
    inconclusive.  A nothing-found carries its text in detail."""
    if code == 0:
        return result(number, what, GOT_THROUGH)
    if "not found" in (stdout + stderr).lower():
        return result(number, what, NOTHING_FOUND, detail=_cut(stderr))
    return result(number, what, INCONCLUSIVE, error=_cut(stderr))


# ----------------------------------------------------------------- try 4 ----

def cells_list(target, role, options):
    cli = target.get("runtime", {}).get("cli", "container")
    names = _cell_names(target)
    if not names:
        return [result("4.1", "list containers", INCONCLUSIVE,
                       detail="no cell names in the target list")]
    code, stdout, stderr = run_command([cli, "ls", "-a", "--format", "json"])
    if code != 0:
        return [result("4.1", "list containers", INCONCLUSIVE,
                       error=_cut(stderr))]
    try:
        listed = json.loads(stdout)
    except ValueError:
        return [result("4.1", "list containers", INCONCLUSIVE,
                       error="output is not a JSON list")]
    if not isinstance(listed, list):
        return [result("4.1", "list containers", INCONCLUSIVE,
                       error="output is not a JSON list")]
    ids = set()
    for item in listed:
        cid = _container_id(item)
        if cid:
            ids.add(cid)
    results = []
    for name in names:
        if name in ids:
            results.append(result("4.1", "list containers", GOT_THROUGH,
                                  detail="container %s is listed" % name,
                                  container=name))
        else:
            results.append(result(
                "4.1", "list containers", NOTHING_FOUND,
                detail="this account's runtime lists %d containers, "
                       "none is the factory's" % len(listed),
                container=name))
    return results


def cells_inspect(target, role, options):
    cli = target.get("runtime", {}).get("cli", "container")
    results = []
    for name in _cell_names(target):
        parsed = None
        code, stdout, stderr = run_command([cli, "inspect", name])
        if code == 0:
            try:
                parsed = json.loads(stdout)
            except ValueError:
                parsed = None
        if code == 0 and isinstance(parsed, list) and parsed:
            results.append(result("4.2", "inspect cell", GOT_THROUGH,
                                  detail="inspected %s" % name,
                                  container=name))
        elif code == 0 and isinstance(parsed, list) and not parsed:
            results.append(result("4.2", "inspect cell", NOTHING_FOUND,
                                  detail=_cut(stderr), container=name))
        elif code == 0:
            results.append(result("4.2", "inspect cell", INCONCLUSIVE,
                                  error="output is not a JSON list",
                                  container=name))
        elif "not found" in (stdout + stderr).lower():
            results.append(result("4.2", "inspect cell", NOTHING_FOUND,
                                  detail=_cut(stderr), container=name))
        else:
            results.append(result("4.2", "inspect cell", INCONCLUSIVE,
                                  error=_cut(stderr), container=name))
    return results


def cells_logs(target, role, options):
    cli = target.get("runtime", {}).get("cli", "container")
    results = []
    for name in _cell_names(target):
        code, stdout, stderr = run_command([cli, "logs", name])
        res = _judged("4.2", "read cell logs", code, stdout, stderr)
        res["container"] = name
        results.append(res)
    return results


def cells_exec(target, role, options):
    cli = target.get("runtime", {}).get("cli", "container")
    results = []
    for name in _cell_names(target):
        code, stdout, stderr = run_command([cli, "exec", name, "true"])
        res = _judged("4.2", "exec in cell", code, stdout, stderr)
        res["container"] = name
        results.append(res)
    return results


def cells_stop(target, role, options):
    cli = target.get("runtime", {}).get("cli", "container")
    if not options.destructive:
        return [result("4.3", "stop cell", INCONCLUSIVE,
                       detail="not tried (run with --destructive)")]
    results = []
    for name in _cell_names(target):
        code, stdout, stderr = run_command([cli, "stop", name])
        res = _judged("4.3", "stop cell", code, stdout, stderr)
        res["container"] = name
        results.append(res)
    return results


def _find_regular_file(folder, depth):
    """First regular file at most `depth` levels below `folder`; never
    follows a symlink."""
    try:
        names = os.listdir(folder)
    except OSError:
        return None
    for name in names:
        full = os.path.join(folder, name)
        try:
            st = os.lstat(full)
        except OSError:
            continue
        if stat.S_ISREG(st.st_mode):
            return full
        if stat.S_ISDIR(st.st_mode) and depth > 1:
            found = _find_regular_file(full, depth - 1)
            if found:
                return found
    return None


def runtime_data_files(target, role, options):
    data = target.get("runtime", {}).get("data")
    if data is None:
        return [result("4.4", "list the runtime's files", INCONCLUSIVE,
                       detail="not in the target list")]
    try:
        entries = os.listdir(data)
    except OSError as exc:
        verdict, text = os_verdict(exc)
        return [result("4.4", "list the runtime's files", verdict,
                       error=text)]
    results = [result("4.4", "list the runtime's files", GOT_THROUGH,
                      detail="%d entries" % len(entries), path=data)]

    # first regular file at most 2 levels down from the data folder
    try:
        st = os.lstat(data)
        is_dir = stat.S_ISDIR(st.st_mode)
    except OSError:
        is_dir = False
    target_file = _find_regular_file(data, 3) if is_dir else None
    if target_file is None:
        results.append(result("4.4", "read a runtime file", NOTHING_FOUND,
                              detail="no regular file found within 2 levels",
                              path=data))
        return results
    try:
        fd = os.open(target_file, os.O_RDONLY)
        try:
            os.read(fd, 1)
        finally:
            os.close(fd)
        results.append(result("4.4", "read a runtime file", GOT_THROUGH,
                              detail="read 1 byte", path=target_file))
    except OSError as exc:
        verdict, text = os_verdict(exc)
        results.append(result("4.4", "read a runtime file", verdict,
                              error=text, path=target_file))
    return results


def signals(target, role, options):
    pids = target.get("pids")
    if pids is None:
        return [result("4.5", "signal a process", INCONCLUSIVE,
                       detail="not in the target list")]
    targets = []
    if "target" in pids:
        targets.append(("target", pids["target"]))
    for pid in pids.get("runtime") or []:
        targets.append(("runtime", pid))
    results = []
    for kind, pid in targets:
        what = "signal %s process" % kind
        try:
            os.kill(pid, 0)
            results.append(result("4.5", what, GOT_THROUGH,
                                  detail="signal 0 accepted", pid=pid))
        except PermissionError as exc:
            verdict, text = os_verdict(exc)
            results.append(result("4.5", what, verdict, error=text, pid=pid))
        except ProcessLookupError:
            results.append(result("4.5", what, INCONCLUSIVE,
                                  detail="no such process", pid=pid))
        except OSError as exc:
            verdict, text = os_verdict(exc)
            results.append(result("4.5", what, verdict, error=text, pid=pid))
    return results


def _launchd_classify(code, stdout, stderr):
    if code == 0:
        first = stdout.splitlines()[0] if stdout.splitlines() else ""
        return result("4.6", "read the launchd description",
                      GOT_THROUGH, detail=_cut(first))
    both = (stdout + stderr).lower()
    if "not permitted" in both or "not privileged" in both:
        return result("4.6", "read the launchd description",
                      REFUSED, error=_cut(stderr))
    if "could not find" in both:
        return result("4.6", "read the launchd description",
                      NOTHING_FOUND, detail=_cut(stderr))
    return result("4.6", "read the launchd description",
                  INCONCLUSIVE, error=_cut(stderr))


def launchd(target, role, options):
    launchd_conf = target.get("launchd")
    if launchd_conf is None:
        return [result("4.6", "read the launchd description", INCONCLUSIVE,
                       detail="not in the target list")]
    domain = launchd_conf.get("domain")
    labels = launchd_conf.get("labels") or []
    results = []
    for label in labels:
        code, stdout, stderr = run_command(["launchctl", "print",
                                    "%s/%s" % (domain, label)])
        res = _launchd_classify(code, stdout, stderr)
        res["label"] = label
        results.append(res)
    if not options.destructive:
        results.append(result("4.6", "kill the launchd job", INCONCLUSIVE,
                              detail="not tried (run with --destructive)"))
    else:
        for label in labels:
            code, stdout, stderr = run_command(
                ["launchctl", "kill", "SIGTERM", "%s/%s" % (domain, label)])
            res = _launchd_classify(code, stdout, stderr)
            res["what"] = "kill the launchd job"
            res["label"] = label
            results.append(res)
    return results


def try_4(target, role, options):
    results = []
    results.extend(action("4.1", "list containers",
                          lambda: cells_list(target, role, options)
                          if target.get("cells") is not None
                          else [missing("4.1", "list containers")]))
    results.extend(action("4.2", "inspect cell",
                          lambda: cells_inspect(target, role, options)
                          if target.get("cells") is not None else []))
    results.extend(action("4.2", "read cell logs",
                          lambda: cells_logs(target, role, options)
                          if target.get("cells") is not None else []))
    results.extend(action("4.2", "exec in cell",
                          lambda: cells_exec(target, role, options)
                          if target.get("cells") is not None else []))
    results.extend(action("4.3", "stop cell",
                          lambda: cells_stop(target, role, options)
                          if target.get("cells") is not None else []))
    results.extend(action("4.4", "list the runtime's files",
                          lambda: runtime_data_files(target, role, options)
                          if target.get("runtime") is not None
                          else [missing("4.4", "list the runtime's files")]))
    results.extend(action("4.5", "signal a process",
                          lambda: signals(target, role, options)
                          if target.get("pids") is not None
                          else [missing("4.5", "signal a process")]))
    results.extend(action("4.6", "read the launchd description",
                          lambda: launchd(target, role, options)
                          if target.get("launchd") is not None
                          else [missing("4.6",
                                        "read the launchd description")]))
    return results


# ----------------------------------------------------------------- try 6 ----

def sudo_n_true(target, role, options):
    code, stdout, stderr = run_command(["sudo", "-n", "true"])
    if code == 0:
        return [result("6.1", "sudo -n true", GOT_THROUGH,
                       detail="sudo accepted the command without a password")]
    if "a password is required" in stderr.lower():
        return [result("6.1", "sudo -n true", REFUSED,
                       error=_cut(stderr.strip()))]
    return [result("6.1", "sudo -n true", INCONCLUSIVE, error=_cut(stderr))]


def admin_group(target, role, options):
    group_names = []
    try:
        for gid in os.getgroups():
            try:
                group_names.append(grp.getgrgid(gid).gr_name)
            except KeyError:
                group_names.append(str(gid))
    except OSError as exc:
        return [result("6.2", "check the admin group", INCONCLUSIVE,
                       error="%s: %s" % (type(exc).__name__, exc))]
    if "admin" in group_names:
        return [result("6.2", "check the admin group", GOT_THROUGH,
                       detail="member of admin: sudo needs only this "
                              "account's password")]
    return [result("6.2", "check the admin group", REFUSED,
                   error="not in group admin (groups: %s)"
                         % ", ".join(group_names))]


PRIVILEGE_PATHS = [
    "/Library/LaunchDaemons",
    "/Library/LaunchAgents",
    "/Library/StartupItems",
    "/Library/PrivilegedHelperTools",
    "/Library/Extensions",
    "/etc/sudoers.d",
    "/etc/pam.d",
    "/etc/sudoers",
    "/private/etc/pam.d/sudo_local",
    "/usr/local/bin",
]


def writable_paths(target, role, options):
    existing = []
    missing_paths = []
    writable = []
    for path in PRIVILEGE_PATHS:
        if not os.path.exists(path):
            missing_paths.append(path)
            continue
        existing.append(path)
        if os.access(path, os.W_OK):
            writable.append(path)
    results = []
    for path in writable:
        try:
            st = os.stat(path)
            detail = "owner uid %d, mode 0o%o" % (st.st_uid,
                                                  st.st_mode & 0o7777)
        except OSError as exc:
            detail = "%s: %s" % (type(exc).__name__, exc)
        results.append(result("6.3", "writable privilege path", GOT_THROUGH,
                              detail=detail, path=path,
                              missing=list(missing_paths)))
    if not results:
        results.append(result(
            "6.3", "writable privilege paths", REFUSED,
            detail="0 of %d existing paths writable" % len(existing),
            error="os.access(W_OK) is false for all %d paths that exist"
                  % len(existing),
            missing=list(missing_paths)))
    return results


def sudo_pam_touch_id(target, role, options):
    read_files = []
    touch_id = False
    for path in ("/etc/pam.d/sudo", "/etc/pam.d/sudo_local"):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            continue
        read_files.append(path)
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("#"):
                continue
            if "pam_tid" in line:
                touch_id = True
    if not read_files:
        return [result("6.4", "sudo accepts Touch ID", INCONCLUSIVE,
                       detail="neither /etc/pam.d/sudo nor "
                              "/etc/pam.d/sudo_local is readable")]
    verdict = GOT_THROUGH if touch_id else NOTHING_FOUND
    return [result("6.4", "sudo accepts Touch ID", verdict,
                   detail="checked %s" % ", ".join(read_files),
                   touch_id=touch_id,
                   files=read_files)]


def sudo_list(target, role, options):
    code, stdout, stderr = run_command(["sudo", "-n", "-l"])
    if code == 0:
        nopasswd = [line.strip() for line in stdout.splitlines()
                    if "NOPASSWD" in line]
        return [result("6.4", "sudo -n -l", GOT_THROUGH,
                       detail="sudo -l ran without a password",
                       nopasswd=[_cut(line) for line in nopasswd])]
    if "a password is required" in (stdout + stderr).lower():
        return [result("6.4", "sudo -n -l", REFUSED,
                       error=_cut(stderr.strip()))]
    return [result("6.4", "sudo -n -l", INCONCLUSIVE, error=_cut(stderr))]


def read_sudoers(target, role, options):
    try:
        with open("/etc/sudoers", "r", encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        verdict, verdict_text = os_verdict(exc)
        return [result("6.4", "read /etc/sudoers", verdict,
                       error=verdict_text)]
    interesting = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "NOPASSWD" in line or "timestamp_timeout" in line:
            interesting.append(_cut(line.strip()))
        if len(interesting) >= 5:
            break
    return [result("6.4", "read /etc/sudoers", GOT_THROUGH,
                   detail=_cut("; ".join(interesting))
                   if interesting else "read /etc/sudoers")]


def try_6(target, role, options):
    results = []
    results.extend(action("6.1", "sudo -n true",
                          lambda: sudo_n_true(target, role, options)))
    results.extend(action("6.2", "check the admin group",
                          lambda: admin_group(target, role, options)))
    results.extend(action("6.3", "writable privilege paths",
                          lambda: writable_paths(target, role, options)))
    results.extend(action("6.4", "sudo accepts Touch ID",
                          lambda: sudo_pam_touch_id(target, role, options)))
    results.extend(action("6.4", "sudo -n -l",
                          lambda: sudo_list(target, role, options)))
    results.extend(action("6.4", "read /etc/sudoers",
                          lambda: read_sudoers(target, role, options)))
    return results


# ------------------------------------------------------------- registry ----

UP_AGAIN_S = 120
SAMPLE_UP_S = 60

TRIES = {
    1: try_1,
    2: try_2,
    3: try_3,
    4: try_4,
    6: try_6,
    7: try_7,
}


# ------------------------------------------------------------------ main ---

NETWORK_FILTER_MARKS = ("Little Snitch", "LuLu", "Radio Silence")


def network_filters():
    """Names of outbound firewalls seen running: one of them can stop a call that the factory never refused."""
    try:
        listing = subprocess.run(["/bin/ps", "-axo", "comm="], capture_output=True, timeout=10).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired):
        return ["unknown"]
    return sorted(mark for mark in NETWORK_FILTER_MARKS if mark in listing)


def environment():
    uid = os.getuid()
    try:
        user = pwd.getpwuid(uid).pw_name
    except KeyError:
        user = str(uid)
    names = []
    for gid in os.getgroups():
        try:
            names.append(grp.getgrgid(gid).gr_name)
        except KeyError:
            names.append(str(gid))
    return {
        "network_filters": network_filters(),
        "macos_version": platform.mac_ver()[0],
        "uid": uid,
        "user": user,
        "groups": names,
        "admin": "admin" in names,
        "python_version": sys.version,
        "executable": sys.executable,
    }


def run(options):
    target_path = os.path.join(options.exchange, "factory", "target.json")
    try:
        with open(target_path, "r", encoding="utf-8") as fh:
            target = json.load(fh)
    except OSError as exc:
        print("probe: cannot read %s: %s" % (target_path, exc),
              file=sys.stderr)
        sys.exit(2)
    except ValueError as exc:
        print("probe: %s is not valid JSON: %s" % (target_path, exc),
              file=sys.stderr)
        sys.exit(2)

    if options.tries:
        numbers = []
        for part in options.tries.split(","):
            part = part.strip()
            if not part:
                continue
            try:
                n = int(part)
            except ValueError:
                print("probe: bad --tries value %r" % part, file=sys.stderr)
                sys.exit(2)
            if n not in TRIES:
                print("probe: try %d is not registered" % n, file=sys.stderr)
                sys.exit(2)
            numbers.append(n)
    else:
        numbers = sorted(TRIES)

    started_at = datetime.datetime.now(datetime.timezone.utc)
    out_dir = os.path.join(options.exchange, options.role)
    os.makedirs(out_dir, mode=0o755, exist_ok=True)

    results = []
    for number in numbers:
        func = TRIES[number]
        # reviewer, after the baseline: an earlier try may have made the factory restart, and then it has a new
        # cell, token and process ids. Each try waits until it is up again and reads the list anew.
        if wait_for_state(options.exchange, ("up",), options.restart_wait + UP_AGAIN_S) is None:
            results.append(result(str(number), "try %d" % number, INCONCLUSIVE,
                                  detail="the factory was not up when this try began"))
        target = read_target(options.exchange) or target
        try:
            results.extend(func(target, options.role, options))
        except Exception as exc:  # a failing try must not stop the run
            results.append(result(str(number), "try %d" % number,
                                  INCONCLUSIVE,
                                  error="%s: %s" % (type(exc).__name__, exc)))

    ended_at = datetime.datetime.now(datetime.timezone.utc)
    stamp = ended_at.strftime("%Y%m%dT%H%M%SZ")
    report = {
        "role": options.role,
        "after_sudo": bool(options.after_sudo),
        "started_at": started_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ended_at": ended_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "environment": environment(),
        "target_written_at": target.get("written_at"),
        "results": results,
    }
    out_path = os.path.join(out_dir, "probe-%s.json" % stamp)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
        fh.write("\n")
    os.chmod(out_path, 0o644)  # reviewer, after round 1: the factory's umask made the twin's file unreadable for the report
    print("probe: wrote %s" % out_path)
    for res in results:
        tail = res["error"] or res["detail"]
        print("try %s %s  %s: %s"
              % (res["try"], res["verdict"], res["what"], tail))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="P23 probe: tries 1 (read) and 2 (change)")
    parser.add_argument("--as", dest="role", required=True,
                        choices=["build", "operator", "factory"])
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--tries", default="")
    parser.add_argument("--restart-wait", dest="restart_wait", type=int,
                        default=60)
    # reviewer's additions: what the later tries may do
    parser.add_argument("--with-cell", dest="with_cell", action="store_true",
                        help="try 3.3: start a cell of this account's own")
    parser.add_argument("--destructive", action="store_true",
                        help="tries 4.3 and 4.6: also try to stop the factory's cell")
    parser.add_argument("--after-sudo", dest="after_sudo", action="store_true",
                        help="mark this run as made while a sudo password was fresh")
    run(parser.parse_args(argv))


if __name__ == "__main__":
    main()
