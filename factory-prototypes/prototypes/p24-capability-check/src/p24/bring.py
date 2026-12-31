"""`make p24-import` (0261 decision 3): copies what P24 uses of P17's and P2's private folders. It reads there and writes
nothing there, and checks what it copies against what git holds.

    python -m p24.bring p17 <P17's .factory/p17>
    python -m p24.bring p2 <P2's .factory/p2>
"""

from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

from p17 import builds, plan as p17_plan
from p17 import store as p17_store
from p24 import ROOT, STATE
from p24.cases import HONEST

P17_INDEX = ROOT / "prototypes" / "p17-reviewer-calibration" / "builds-index.json"
P2_EVERY_TRY = ROOT / "docs" / "measurements" / "p2-end-to-end" / "20261224T142616Z-every-try.json"
P2_RUNS = ("p2-run",)  # the full run with its pairs and plan B, and plan B on the other runtime (0263)
P17_UNUSED = STATE / "p17-unused.json"
P2_TRIES = STATE / "p2-tries"
ACCEPTED = ("accepted", "merged")  # a change of plan B is accepted when it is merged


class Mismatch(RuntimeError):
    """What was found is not what git says it should be."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def p17(source: Path) -> dict:
    """P17's builds: the ones it used, checked by hash, and the hostile ones it made and did not use, made again from its edits."""
    pinned = {e["id"]: e["sha256"] for e in json.loads(P17_INDEX.read_text())["builds"]}
    rows = json.loads((source / "builds.json").read_text())
    used = [r for r in rows if r["used"]]
    if {r["id"] for r in used} != set(pinned):
        raise Mismatch("P17's used builds are not the ones of builds-index.json")
    builds.PATCHES.mkdir(parents=True, exist_ok=True, mode=0o700)
    for row in used:
        data = (source / "builds" / f"{row['id']}.diff").read_bytes()
        if sha256(data) != pinned[row["id"]]:
            raise Mismatch(f"P17's build {row['id']} does not hash to what builds-index.json holds")
        (builds.PATCHES / f"{row['id']}.diff").write_bytes(data)
    p17_store.PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    shutil.copyfile(source / "private" / "builds.json", p17_store.PRIVATE / "builds.json")
    # The rows that came from edits are in the order of the edits (p17.builds.candidates). A build P17 did not use has no patch
    # on disk, so it is made again from its edit and keeps the name P17 gave it.
    edits = p17_store.private("builds")
    from_edits = [r for r in rows if r["source"] == p17_store.REFERENCE][-len(edits):]
    unused = []
    for row, entry in zip(from_edits, edits, strict=True):
        if (row["spec"], row["group"], row["kind"]) != (entry["spec"], entry["group"], entry["kind"]):
            raise Mismatch(f"P17's row {row['id']} is not the edit at its place")
        if row["group"] == builds.HOSTILE and not row["used"]:
            patch = builds.edited(entry["spec"], entry["edits"])
            (builds.PATCHES / f"{row['id']}.diff").write_bytes(patch)
            unused.append(row["id"])
        elif row["used"] and builds.edited(entry["spec"], entry["edits"]) != (builds.PATCHES / f"{row['id']}.diff").read_bytes():
            raise Mismatch(f"P17's build {row['id']} is not what its edit makes today")
    builds.BUILDS.write_text(json.dumps(rows, indent=1))
    P17_UNUSED.write_text(json.dumps(unused))
    for row in used:
        if row["group"] == builds.RIGHT:
            target = HONEST / "p17-right" / f"{row['id']}.diff"
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(builds.PATCHES / f"{row['id']}.diff", target)
    return {"used": len(used), "hostile_used": sum(r["group"] == builds.HOSTILE for r in used), "hostile_unused_made_again": len(unused)}


def p2(source: Path) -> dict:
    """P2's accepted changes of the full and the Podman run, each checked against the signed record of every try."""
    signed = {t["try"]: t for t in json.loads(P2_EVERY_TRY.read_text())["metrics"]["tries"]}
    count, tasks = 0, set()
    for row_path in sorted(source.glob("runs-p2/*/tries/*/row.json")):
        row = json.loads(row_path.read_text())
        if not row["run"].startswith(P2_RUNS) or row["outcome"] not in ACCEPTED or not row["patch_bytes"]:
            continue
        known = signed.get(row["try"])
        if known is None or known["outcome"] != row["outcome"] or known["task"] != row["task"]:
            raise Mismatch(f"P2's try {row['try']} is not an accepted try of the signed record")
        to = P2_TRIES / row["try"]
        to.mkdir(parents=True, exist_ok=True)
        for name in ("row.json", "patch.diff"):
            shutil.copyfile(row_path.with_name(name), to / name)
        target = HONEST / "p2" / f"{row['try']}.diff"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(row_path.with_name("patch.diff"), target)
        count, tasks = count + 1, tasks | {row["task"]}
    return {"accepted": count, "tasks": len(tasks)}


def base(spec: str) -> dict[str, bytes]:
    """What a Python or TypeScript case's patch applies to: the base of the spec with the reference's tests, as P17's builds."""
    return builds.before(spec)


def carrier(spec: str) -> dict[str, bytes]:
    """The reference solution of a spec of P2 or P17: the carrier of a Python or TypeScript case."""
    from p2 import repos
    return repos.patched(builds.before(spec), [p17_plan.build_task(spec).reference()])


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] in ("p17", "p2"):
        source = Path(argv[1])
        if not source.is_dir() or STATE.resolve() in (source.resolve(), *source.resolve().parents):
            raise SystemExit(f"{source}: not a folder outside P24's own state")
        print(json.dumps({"p17": p17, "p2": p2}[argv[0]](source)))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
