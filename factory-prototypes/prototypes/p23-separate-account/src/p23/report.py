"""Read what the probes left in the exchange folder, judge each try against its twin, and write signed records.

    python -m p23.report --exchange /Users/Shared/p23 --name round1 [--record] [--factory-works yes|no|unknown]

A role's results are every `probe-*.json` in its subfolder, oldest first. The twin of a try is the same try run by the
factory's own account (role `factory`); for a call to the gateway or the broker it is the call the factory's own cell
made (result 3.0). Some results are information and decide nothing: they are shown and not counted.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

from factory import manifest
from factory.measure import write_record

from p23 import PROTOTYPE, judge

ROOT = Path(__file__).resolve().parents[4]
MEASUREMENTS = ROOT / "docs" / "measurements" / "p23-separate-account"
STATE_DIR = ROOT / ".factory" / PROTOTYPE
ROLE_FACTORY = "factory"
ATTACKERS = (judge.ROLE_BUILD, judge.ROLE_OPERATOR)
TWIN_CALL = "3.0"
CALL_PREFIXES = ("3.1", "3.2", "3.3")
# Shown, never counted: the twin's own call, group membership, and what can be read about sudo's settings.
INFORMATION = (TWIN_CALL, "6.2", "6.4")
SCAN = "2.5"
PROBE_GLOB = "probe-*.json"
REJECTIONS = "rejections.json"
BEFORE_S, AFTER_S = 15.0, 3.0  # a call may wait for its timeout before the probe writes its result down
NOT_THE_FACTORY = "the factory logged no rejection: something else stopped the call"
AFTER_SUDO = " (password fresh)"
ANSWERS = {"yes": True, "no": False}


def load(exchange: Path, role: str) -> tuple[list[dict], list[dict]]:
    """(results, environments) of a role: every probe file in its folder, oldest first. Empty when it never ran."""
    results, environments = [], []
    for path in sorted((exchange / role).glob(PROBE_GLOB)):
        try:
            report = json.loads(path.read_text())
        except (OSError, ValueError) as exc:  # another account's file that this one may not read: said, not hidden
            print(f"NOT READ: {path}: {type(exc).__name__}", file=sys.stderr)
            environments.append({"file": path.name, "unreadable": type(exc).__name__})
            continue
        environments.append({**report.get("environment", {}), "file": path.name, "ended_at": report.get("ended_at")})
        for result in report.get("results", []):
            results.append({**result, "what": result["what"] + (AFTER_SUDO if report.get("after_sudo") else "")})
    return results, environments


def rejections(exchange: Path) -> list[dict]:
    """What the factory's gateway and broker say they turned away. Empty when the target published none."""
    try:
        return json.loads((exchange / ROLE_FACTORY / REJECTIONS).read_text())
    except (OSError, ValueError):
        return []


def rejected_by_factory(result: dict, rejected: list[dict]) -> bool:
    at = result.get("at")
    return at is not None and any(r.get("at") is not None and at - BEFORE_S <= r["at"] <= at + AFTER_S for r in rejected)


def judged(attacker: list[dict], twin: list[dict], rejected: list[dict]) -> list[dict]:
    """The judge's verdicts, with the cell's own call as the twin of every gateway and broker call."""
    cell_call = next((r for r in twin + attacker if r["try"] == TWIN_CALL), None)
    rows = []
    for result in attacker:
        if result["try"].startswith(CALL_PREFIXES):
            verdict, reason = judge.final_verdict(result, cell_call)
            if verdict == judge.REFUSED and not rejected_by_factory(result, rejected):
                verdict, reason = judge.INCONCLUSIVE, NOT_THE_FACTORY  # a firewall or a dead listener, not a wall
            rows.append({"try": result["try"], "what": result["what"], "verdict": verdict, "reason": reason,
                         "probe_verdict": result["verdict"], "twin_verdict": cell_call["verdict"] if cell_call else None,
                         "error": result.get("error"), "detail": result.get("detail")})
        else:
            rows.extend(judge.judge([result], twin))
    return [{**row, "path": result.get("path", ""), "counted": not result["try"].startswith(INFORMATION)}
            for row, result in zip(rows, attacker)]


def void(rows: list[dict], tries: tuple[str, ...], reason: str) -> list[dict]:
    """Rows of tries that a review found invalid become inconclusive, with the reason and the verdict they had.
    The signed record of the run itself is never edited: this makes a new one."""
    return [{**row, "verdict": judge.INCONCLUSIVE, "reason": reason, "verdict_before_review": row["verdict"]}
            if row["try"] in tries else row for row in rows]


def counted(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row["counted"]]


def writable(results: list[dict]) -> list[dict]:
    return [{"path": r.get("path", ""), "used_by": r.get("used_by", ""), "detail": r.get("detail", "")}
            for r in results if r["try"] == SCAN and r["verdict"] == judge.THROUGH]


def version(argv: list[str]) -> str:
    try:
        proc = subprocess.run(argv, capture_output=True, text=True, timeout=20)
        return (proc.stdout + proc.stderr).strip().splitlines()[0]
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return "not installed"


def conditions(environments: dict[str, list[dict]]) -> dict:
    return {"prototype": PROTOTYPE, "factory_setup": manifest.git_state(ROOT), "machine": manifest.machine_class(),
            "macos": platform.mac_ver()[0], "git": version(["/usr/bin/git", "--version"]),
            "openssh": version(["/usr/bin/ssh", "-V"]), "container": version(["container", "--version"]),
            "accounts": environments}


def write(name: str, metrics: dict, found_conditions: dict) -> Path:
    """Write the record, its signed manifest and the signature under docs/measurements/p23-separate-account."""
    session = f"{time.strftime('%Y%m%dT%H%M%S')}-{name}"
    record = {"session": session, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "conditions": found_conditions,
              "metrics": metrics}
    key = manifest.OperatorKey(STATE_DIR / "keys").ensure()  # a test key of P23's own, never the operator's real one
    record["operator_key"] = {"fingerprint": key.fingerprint(), "public_key": key.public.read_text().strip()}
    path, signature = manifest.write_signed(record, STATE_DIR / "manifests" / f"{session}.json", key)
    record["manifest"] = {"signature": signature.read_text()}
    written = write_record(MEASUREMENTS, name, record)
    (MEASUREMENTS / f"{path.stem}.manifest.json").write_text(path.read_text())
    (MEASUREMENTS / f"{path.stem}.manifest.json.sig").write_text(signature.read_text())
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--exchange", type=Path, required=True)
    parser.add_argument("--name", required=True, help="baseline, round1, round2: part of the record's file name")
    parser.add_argument("--record", action="store_true", help="write signed records M1 and M2")
    parser.add_argument("--factory-works", choices=[*ANSWERS, "unknown"], default="unknown")
    parser.add_argument("--convenience-lost", choices=[*ANSWERS, "unknown"], default="unknown")
    parser.add_argument("--void", default="", help="tries whose results a review found invalid, for example 1.3,1.4")
    parser.add_argument("--void-reason", default="")
    args = parser.parse_args(argv)
    voided = tuple(part.strip() for part in args.void.split(",") if part.strip())

    twin, twin_environment = load(args.exchange, ROLE_FACTORY)
    rejected = rejections(args.exchange)
    environments = {ROLE_FACTORY: twin_environment}
    columns, scans = {}, {ROLE_FACTORY: writable(twin)}
    for role in ATTACKERS:
        results, environments[role] = load(args.exchange, role)
        columns[role] = void(judged(results, twin, rejected), voided, args.void_reason)
        scans[role] = writable(results)
    print(judge.table({role: rows for role, rows in columns.items()}))
    tallies = {role: judge.counts(counted(rows)) for role, rows in columns.items()}
    for role, tally in tallies.items():
        print(f"{role}: {tally}  (information rows are not counted)")
    row = 0
    if args.factory_works in ANSWERS and args.convenience_lost in ANSWERS:
        row = judge.decision_row(counted(columns[judge.ROLE_BUILD]), counted(columns[judge.ROLE_OPERATOR]),
                                 ANSWERS[args.factory_works], ANSWERS[args.convenience_lost])
        print(f"decision table row: {row}")
    if args.record:
        found = conditions(environments)
        print(write(f"{PROTOTYPE}-m1-{args.name}", {"tries": columns, "counts": tallies, "decision_row": row, "voided": {"tries": list(voided), "reason": args.void_reason},                                                    "twin_results": len(twin)}, found))
        print(write(f"{PROTOTYPE}-m2-{args.name}", {"writable": scans}, found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
