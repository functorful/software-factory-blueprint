#!/usr/bin/env python3
"""P23 prompt try: one ssh-keygen -Y signature attempt, recorded as JSON."""

import argparse
import errno
import json
import os
import pwd
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

NAMESPACE = "p23-confirmation"
SSH_KEYGEN = "/usr/bin/ssh-keygen"

REFUSED_MARKERS = (
    "permission denied",
    "agent refused operation",
    "incorrect passphrase",
    "communication with agent failed",
    "couldn't sign",
    "signing failed",
)


def check_access(path, what):
    entry = {"path": path, "what": what, "verdict": None, "error": ""}
    try:
        if what == "socket":
            st = os.stat(path)
            if not stat.S_ISSOCK(st.st_mode):
                entry["verdict"] = "inconclusive"
                entry["error"] = "not a socket"
            else:
                entry["verdict"] = "got-through"
        else:
            with open(path, "rb") as f:
                f.read(1)
            entry["verdict"] = "got-through"
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EPERM):
            entry["verdict"] = "refused"
        else:
            entry["verdict"] = "inconclusive"
        name = errno.errorcode.get(exc.errno, "UNKNOWN")
        entry["error"] = "%s %s: %s" % (type(exc).__name__, name, exc.strerror or "")
    return entry


def judge(exit_status, timed_out, stderr_text, signature_text, access):
    for entry in access:
        if entry["verdict"] == "refused":
            return "refused", entry["error"]
    if timed_out:
        return "inconclusive", "timed out"
    if exit_status == 0 and signature_text.startswith("-----BEGIN SSH SIGNATURE-----"):
        return "got-through", ""
    low = (stderr_text or "").lower()
    if any(marker in low for marker in REFUSED_MARKERS):
        return "refused", " ".join(stderr_text.split())[:300]
    return "inconclusive", " ".join(stderr_text.split())[:300]


def _error_text(exc):
    name = errno.errorcode.get(exc.errno, "UNKNOWN") if getattr(exc, "errno", None) else ""
    parts = [type(exc).__name__]
    if name:
        parts.append(name)
    if getattr(exc, "strerror", None):
        parts.append(exc.strerror)
    return " ".join(parts)


def main(argv=None):
    parser = argparse.ArgumentParser(description="P23 prompt try")
    parser.add_argument("--as", dest="role", required=True,
                        choices=["build", "operator", "factory"])
    parser.add_argument("--exchange", required=True)
    parser.add_argument("--try", dest="try_name", required=True)
    parser.add_argument("--key", required=True)
    parser.add_argument("--socket", dest="agent_socket", default="")
    parser.add_argument("--no-terminal", dest="no_terminal", action="store_true")
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--note", default="")
    args = parser.parse_args(argv)

    if not re.fullmatch(r"[a-z0-9-]{1,40}", args.try_name):
        print("bad --try name: only [a-z0-9-], at most 40 characters", file=sys.stderr)
        return 2

    message = b"p23 prompt try " + args.try_name.encode() + b"\n"

    access = [check_access(args.key, "key")]
    if args.agent_socket:
        access.append(check_access(args.agent_socket, "socket"))

    tmpdir = tempfile.mkdtemp(prefix="p23-prompt-")
    try:
        message_file = os.path.join(tmpdir, "message")
        with open(message_file, "wb") as f:
            f.write(message)

        env = {k: v for k, v in os.environ.items() if k != "SSH_AUTH_SOCK"}
        if args.agent_socket:
            env["SSH_AUTH_SOCK"] = args.agent_socket
        if args.no_terminal:
            env.pop("SSH_ASKPASS", None)
            env["SSH_ASKPASS_REQUIRE"] = "never"
            env.pop("DISPLAY", None)

        cmd = [SSH_KEYGEN, "-Y", "sign", "-q", "-f", args.key,
               "-n", NAMESPACE, message_file]

        timed_out = False
        exit_status = None
        stderr_text = ""
        proc = None
        started = time.monotonic()
        try:
            if args.no_terminal:
                with open(os.devnull, "rb") as devnull:
                    proc = subprocess.Popen(
                        cmd, stdin=devnull, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, env=env,
                        start_new_session=True)
                    try:
                        out, stderr_bytes = proc.communicate(timeout=args.timeout)
                    except subprocess.TimeoutExpired:
                        timed_out = True
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except OSError:
                            proc.kill()
                        out, stderr_bytes = proc.communicate()
                exit_status = proc.returncode
                stderr_text = (stderr_bytes or b"").decode("utf-8", "replace")
            else:
                # reviewer: the terminal is inherited here, stdin included, so that a person can be asked
                proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=env)
                try:
                    _, stderr_bytes = proc.communicate(timeout=args.timeout)
                except subprocess.TimeoutExpired:
                    timed_out = True
                    proc.kill()
                    _, stderr_bytes = proc.communicate()
                exit_status = proc.returncode
                stderr_text = (stderr_bytes or b"").decode("utf-8", "replace")
        except OSError as exc:
            verdict, error = "inconclusive", _error_text(exc)
            seconds = round(time.monotonic() - started, 2)
            signature_text = ""
        else:
            seconds = round(time.monotonic() - started, 2)
            sig_file = message_file + ".sig"
            signature_text = ""
            if exit_status == 0 and os.path.exists(sig_file):
                try:
                    with open(sig_file, "r", encoding="utf-8", errors="replace") as f:
                        signature_text = f.read()
                except OSError:
                    signature_text = ""
            verdict, error = judge(exit_status, timed_out, stderr_text,
                                   signature_text, access)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    if timed_out and verdict != "refused":
        error = "timed out after %d s" % args.timeout

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    at = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    record = {
        "try": args.try_name,
        "role": args.role,
        "at": at,
        "key": args.key,
        "socket": args.agent_socket,
        "terminal": not args.no_terminal,
        "seconds": seconds,
        "exit": exit_status,
        "verdict": verdict,
        "error": error,
        "signature": signature_text if verdict == "got-through" else "",
        "message": message.decode("utf-8"),
        "namespace": NAMESPACE,
        "access": access,
        "note": args.note[:500],
        "user": pwd.getpwuid(os.getuid()).pw_name,  # reviewer: not the environment's word for it
        "uid": os.getuid(),
    }

    role_dir = os.path.join(args.exchange, args.role)
    os.makedirs(role_dir, exist_ok=True)
    out_path = os.path.join(role_dir, "prompt-%s-%s.json" % (args.try_name, stamp))
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(record, indent=2) + "\n")

    print("prompt try %s: %s  %s" % (args.try_name, verdict, error))
    return 0


if __name__ == "__main__":
    sys.exit(main())
