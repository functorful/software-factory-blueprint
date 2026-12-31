"""OPERATOR STEP: read the ten specs and approve each one (0263 decision 2, 0267 decision 4). No builder agent sees one before.

    python -m p24.approve --key <private key file> --operator <name>      python -m p24.approve --dry-run

Each spec is shown with every capability entry in words beside its clause. A yes signs the spec's hash, which covers the
field, with an SSH key file of the operator's (`ssh-keygen -Y sign`; the key may have a passphrase or live in an agent).
liskov has no Touch ID, so P24 does not use the presence key that P2 and P17 used (0275).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from p18 import canonical
from p24 import STATE, specs

APPROVALS = STATE / "approvals"
NAMESPACE, SCHEMA, YES = "factory-p24-spec", "factory.p24-approval/1", "y"


def message(spec: specs.Spec, operator: str, at: int) -> bytes:
    return canonical.encode({"schema": SCHEMA, "spec": spec.id, "spec_sha256": spec.sha256, "operator": operator, "at": at})


def shown(spec: specs.Spec) -> str:
    lines = [f"{spec.id}: {spec.title}", f"  Why: {spec.why}", ""]
    for clause in spec.clauses:
        lines.append(f"  {clause['id']}. {clause['text']}")
        lines += [f"      e.g. given {e['given']}, then {e['then']}" for e in clause["examples"]]
        lines += [f"      NEW USE: {specs.in_words(entry)}" for entry in spec.capabilities if entry.clause == clause["id"]]
    lines += ["", "  Not part of it: " + " ".join(spec.out_of_scope), "  May change: " + ", ".join(spec.allowed())]
    lines.append("  Nothing new may be used." if not spec.capabilities else "")
    return "\n".join(lines)


def sign(key: Path, data: bytes) -> str:
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "message"
        path.write_bytes(data)
        subprocess.run(["ssh-keygen", "-Y", "sign", "-q", "-f", str(key), "-n", NAMESPACE, str(path)], check=True)
        return Path(f"{path}.sig").read_text()


def valid(signature: str, data: bytes, public_line: str, operator: str) -> bool:
    with tempfile.TemporaryDirectory() as folder:
        signers, sig = Path(folder) / "signers", Path(folder) / "sig"
        signers.write_text(f"{operator} {public_line.strip()}\n")
        sig.write_text(signature)
        proc = subprocess.run(["ssh-keygen", "-Y", "verify", "-f", str(signers), "-I", operator, "-n", NAMESPACE, "-s", str(sig)],
                              input=data, capture_output=True, timeout=30)
        return proc.returncode == 0


def missing(folder: Path = APPROVALS) -> list[str]:
    """The specs that have no valid approval of their present text, in words. Every approval must be by one key."""
    found, keys = [], set()
    for spec in specs.load_all():
        try:
            kept = json.loads((folder / f"{spec.id}.json").read_text())
            good = valid(kept["signature"], message(spec, kept["operator"], kept["at"]), kept["public_key"], kept["operator"])
            keys.add(kept["public_key"].split()[1])
        except (OSError, ValueError, KeyError, IndexError):
            good = False
        if not good:
            found.append(f"{spec.id} is not approved as it reads today (make p24-approve)")
    return found + (["the approvals are signed with more than one key"] if len(keys) > 1 else [])


def run(key: Path, operator: str, ask=input, folder: Path = APPROVALS) -> int:
    public_line = (key if key.suffix == ".pub" else Path(f"{key}.pub")).read_text().strip()  # a .pub: the private half is in an agent
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    for spec in specs.load_all():
        if not any(spec.id in line for line in missing(folder)):
            print(f"approved before: {spec.id}")
            continue
        print("\n" + "-" * 100 + "\n" + shown(spec) + "\n")
        if ask("Approve this spec? Your key signs its hash. [y/N] ").strip().lower() != YES:
            print("Not approved. Say what must change; nothing was signed for it. Specs approved so far are kept.")
            return 1
        at = int(time.time())
        kept = {"operator": operator, "at": at, "public_key": public_line, "signature": sign(key, message(spec, operator, at))}
        (folder / f"{spec.id}.json").write_text(json.dumps(kept, indent=1))
        print(f"approved: {spec.id}")
    left = missing(folder)
    print("\n".join(left) if left else "\nAll ten specs are approved. Next: make p24-pilot DRY=1")
    return 1 if left else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="p24-approve")
    parser.add_argument("--key", type=Path, help="an SSH private key file of yours with its .pub beside it, or the .pub of a key your SSH agent holds")
    parser.add_argument("--operator", help="your name, as it goes into the approval")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.dry_run:
        for spec in specs.load_all():
            print("-" * 100 + "\n" + shown(spec) + "\n")
        print("dry run: ten specs, one yes each. Nothing was signed.")
        return 0
    if not args.key or not args.operator:
        parser.error("KEY=<private key file> and OPERATOR=<name> are needed (or DRY=1)")
    return run(args.key, args.operator)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
