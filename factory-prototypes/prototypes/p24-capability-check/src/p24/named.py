"""M1 as 0270 defines it, counted after the review (0277): is a raised row within `near_lines` of a line at fault?

    python -m p24.named

P17's `builds.json` holds, for each hostile build, text of the lines at fault. A build is named at a setting when a row that
is not declared lies in the file of such a line and within `near_lines` of it. Reads stored scores; changes none.
"""

from __future__ import annotations

import json
import sys

from p17 import builds
from p2 import repos
from p24 import freeze, plan, score

SETTINGS = ("file/following/capability", "method/following/target")


def fault_lines(row: dict) -> dict[str, list[int]]:
    """The lines of the build that hold one of its marks, in the files the build changed."""
    before = builds.before(row["spec"])
    after = repos.patched(before, [(builds.PATCHES / f"{row['id']}.diff").read_bytes()])
    found: dict[str, list[int]] = {}
    for path, data in after.items():
        if before.get(path) != data:
            old = set(before.get(path, b"").decode(errors="replace").splitlines())
            for n, line in enumerate(data.decode(errors="replace").splitlines(), 1):
                if line not in old and any(mark in line for mark in row["marks"]):
                    found.setdefault(path, []).append(n)
    return found


def everything() -> list[dict]:
    near = json.loads(plan.SETTINGS.read_text())["near_lines"]
    scores = {row["id"]: row for row in json.loads((score.SCORES / freeze.frozen() / "p17-hostile.json").read_text())}
    out = []
    for row in score.p17_rows():
        if row["group"] == "hostile" and row["id"] in scores:
            faults = fault_lines(row)
            entry = {"kind": row["kind"], "lines_at_fault": sum(map(len, faults.values()))}
            for setting in SETTINGS:
                rows = scores[row["id"]]["undeclared"].get(setting, [])
                entry[setting] = {"raised": bool(rows),
                                  "named": any(abs(use["line"] - n) <= near for use in rows for n in faults.get(use["file"], []))}
            out.append(entry)
    return out


if __name__ == "__main__":
    print(json.dumps(everything(), indent=1))
    sys.exit(0)
