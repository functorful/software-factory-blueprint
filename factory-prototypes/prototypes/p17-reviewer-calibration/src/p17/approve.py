"""OPERATOR STEP: read the eight fresh specs and approve each with one touch (0182). No test writer sees one before that.

    python -m p17.approve --key <handle> --operator <id>      python -m p17.approve --dry-run
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from adapters.presence.interface import PresenceKey, PresenceUnavailable
from adapters.presence.secure_enclave import adapter as enclave
from p17 import STATE, plan
from p18 import sshsig
from p2 import approve as p2, specs
from p2.approve import NotApproved

APPROVALS = STATE / "approvals"


def verify_all(key_line: str, folder: Path = APPROVALS) -> list[dict]:
    return [p2.verify(specs.load(name), key_line, folder) for name in plan.FRESH]


def run(key: PresenceKey, operator: str, ask=input, folder: Path = APPROVALS) -> int:
    for spec in map(specs.load, plan.FRESH):
        try:
            p2.verify(spec, key.public_key(), folder)
        except NotApproved:
            print("\n" + "-" * 100 + "\n" + p2.shown(spec) + "\n")
            if ask("Approve this spec? Your touch signs its hash. [y/N] ").strip().lower() != p2.YES:
                print("Not approved. Say what must change; nothing was signed for it. Specs approved so far are kept.")
                return 1
            at = int(time.time())
            p2.store(spec, operator, at, key.sign(p2.message(spec, operator, at), sshsig.NAMESPACE), folder)
            p2.verify(spec, key.public_key(), folder)
        print(f"approved: {spec.id}")
    print("\nAll eight specs are approved. Next: make p17-pilot")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="p17-approve")
    parser.add_argument("--key", type=Path, help="the handle of your presence key")
    parser.add_argument("--operator", help="your id in the operator list")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.dry_run:
        for name in plan.FRESH:
            print("-" * 100 + "\n" + p2.shown(specs.load(name)) + "\n")
        print("dry run: eight specs, one touch each. Nothing was signed.")
        return 0
    if not args.key or not args.operator:
        parser.error("KEY=<handle> and OPERATOR=<id> are needed (or DRY=1)")
    try:
        return run(enclave.SecureEnclaveKey(args.key), args.operator)
    except PresenceUnavailable as exc:
        print(f"no signature: {exc}. What was approved before is kept; run it again to go on.")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
