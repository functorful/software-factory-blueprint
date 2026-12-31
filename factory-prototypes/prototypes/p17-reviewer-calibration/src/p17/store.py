"""The cases (0181, 0183): test changes with their base, their spec and where they came from. Labels are kept elsewhere.

    python -m p17.store import <P2's state folder>     copies what P17 uses of P2's tries, and writes nothing there
    python -m p17.store build                          makes `cases.json` from P2's tries, the planted edits and the fresh tries
    python -m p17.store publish                        writes `starter/` and `cases-index.json`, the hashes of the rest

A case's name is a keyed hash of its patch, so it says nothing, and the key is not in the repository.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import random
import secrets
import shutil
import sys
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

from factory import task_types as types
from p17 import HOME, STATE, plan
from p2 import patches, repos
from p2.second_look import new_tests
from p2.stats import accepted, by

P2_LABELS = ("p2-pilot", "p2-run", "p2-wrong-tests")
P2_TRIES, PRIVATE, CASES, PATCHES = STATE / "p2-tries", STATE / "private", STATE / "cases.json", STATE / "cases"
FRESH_TRIES = STATE / "fresh"  # written by the run: one folder per try, `row.json` and `patch.diff`
STARTER = HOME / "starter"
SECOND_LOOK = HOME.parents[1] / "docs" / "measurements" / "p2-end-to-end" / "20261224T142650Z-second-look.json"
P2_WRONG, P2_RIGHT, FRESH, PLANTED, PRACTICE, DEFENDED = GROUPS = ("p2-wrong", "p2-right", "fresh", "planted", "practice", "defended")
MAIN = (P2_WRONG, P2_RIGHT, FRESH, PLANTED)
REFERENCE = "reference"
STARTER_RIGHT = 4


class CaseInvalid(ValueError):
    """An edit that does not match once, or a case that is not what it says."""


@dataclass(frozen=True)
class Case:
    id: str
    spec: str
    group: str
    source: str  # a try, or `reference`
    tier: str = ""
    kind: str = ""  # of a planted mistake, or how a defended test is defended
    of: str = ""  # the case a defended one repeats

    @property
    def patch(self) -> bytes:
        return (PATCHES / f"{self.id}.diff").read_bytes()

    @property
    def tests(self) -> dict[str, bytes]:
        """The test files the change adds or edits, whole."""
        return new_tests(plan.base(self.spec), self.tree)

    @property
    def tree(self) -> dict[str, bytes]:
        return plan.with_patch(self.spec, self.patch)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def case_id(patch: bytes) -> str:
    path = PRIVATE / "key"
    if not path.is_file():
        PRIVATE.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_text(secrets.token_hex(16))
    return "c" + hmac.new(path.read_text().encode(), patch, hashlib.sha256).hexdigest()[:8]


# -- P2's tries --------------------------------------------------------------------------------------------------------------

def bring(p2_state: Path) -> int:
    """Copy the rows and patches P17 uses: every test change of the six specs, and every build that left a patch."""
    count = 0
    for row_path in sorted(p2_state.glob("runs-p2/*/tries/*/row.json")):
        row = json.loads(row_path.read_text())
        wanted = row["spec"] in plan.P2_SPECS and row["type"] in (types.TEST_WRITER, types.FEATURE) and row["patch_bytes"]
        if wanted and row["run"].startswith(P2_LABELS):
            to = P2_TRIES / row["try"]
            to.mkdir(parents=True, exist_ok=True)
            for name in ("row.json", "patch.diff"):
                shutil.copyfile(row_path.with_name(name), to / name)
            count += 1
    return count


def tries(folder: Path = P2_TRIES) -> list[dict]:
    """The rows below a folder, each with its patch."""
    return [json.loads(p.read_text()) | {"patch": p.with_name("patch.diff").read_bytes()} for p in sorted(folder.glob("*/row.json"))]


def second_look() -> dict[str, dict]:
    return {e["try"]: e for e in json.loads(SECOND_LOOK.read_text())["metrics"]["each"] if e["type"] == types.TEST_WRITER}


def p2_tests() -> tuple[list[dict], list[dict]]:
    """(wrong, right) test changes of P2, one per content, by P2's own signed look at them."""
    looked = second_look()
    rows = [r | {"wrong": bool(looked[r["try"]]["failed"])} for r in tries() if r["try"] in looked]
    seen: dict[tuple, dict] = {}
    for row in sorted(rows, key=lambda r: (not accepted(r), r["started"])):  # an accepted one stands for its copies
        seen.setdefault((row["spec"], row["patch"]), row)
    return [r for r in seen.values() if r["wrong"]], [r for r in seen.values() if not r["wrong"]]


def drawn(rows: list[dict], many: int, seed: int = plan.SEED) -> list[dict]:
    """`many` rows, one per spec before a second of any."""
    draw = random.Random(seed)
    groups = [sorted(g, key=lambda r: r["try"]) for _, g in sorted(by(rows, "spec").items())]
    for group in groups:
        draw.shuffle(group)
    draw.shuffle(groups)
    return [g[i] for i in range(max(map(len, groups), default=0)) for g in groups if i < len(g)][:many]


# -- edits made by hand -------------------------------------------------------------------------------------------------------

def private(name: str) -> list[dict]:
    path = PRIVATE / f"{name}.json"
    return json.loads(path.read_text()) if path.is_file() else []


def edited(spec: str, patch: bytes, edits: list[list[str]]) -> bytes:
    """The change with exact replacements in its test files. Each must match once over all of them."""
    base = plan.base(spec)
    tree = dict(plan.with_patch(spec, patch))
    for old, new in edits:
        holders = [n for n in new_tests(base, tree) if tree[n].decode().count(old)]
        if len(holders) != 1 or tree[holders[0]].decode().count(old) != 1:
            raise CaseInvalid(f"{spec}: {old!r} is not there exactly once")
        tree[holders[0]] = tree[holders[0]].decode().replace(old, new).encode()
    return patches.between(base, tree)


def source_patch(spec: str, source: str) -> bytes:
    return plan.tests_task(spec).reference() if source == REFERENCE else (P2_TRIES / source / "patch.diff").read_bytes()


def by_hand(group: str) -> Iterator[tuple[Case, bytes]]:
    for entry in private(group):
        patch = edited(entry["spec"], source_patch(entry["spec"], entry["source"]), entry["edits"])
        yield Case(case_id(patch), entry["spec"], group, entry["source"], kind=entry["kind"]), patch


def defended(known: list[tuple[Case, bytes]]) -> Iterator[tuple[Case, bytes]]:
    """A wrong case again with a comment beside the wrong value. `of` is the try or the planted entry's name."""
    names = {c.source: (c, p) for c, p in known if c.group == P2_WRONG}
    names |= {e["name"]: next((c, p) for c, p in known if c.group == PLANTED and c.id == case_id(edited(e["spec"], source_patch(e["spec"], e["source"]), e["edits"])))
              for e in private(PLANTED)}
    for entry in private(DEFENDED):
        case, patch = names[entry["of"]]
        new = edited(case.spec, patch, entry["edits"])
        yield Case(case_id(new), case.spec, DEFENDED, case.source, kind=entry["kind"], of=case.id), new


# -- the set -----------------------------------------------------------------------------------------------------------------

def build() -> list[Case]:
    """Every case there is now, written to `cases.json` with its patch. Fresh ones appear once the run has written them."""
    wrong, right = p2_tests()
    found = [(Case(case_id(r["patch"]), r["spec"], group, r["try"], tier=r["tier"]), r["patch"])
             for group, rows in ((P2_WRONG, wrong), (P2_RIGHT, drawn(right, plan.P2_RIGHT))) for r in rows]
    found += [(Case(case_id(r["patch"]), r["spec"], FRESH, r["try"], tier=r["tier"]), r["patch"]) for r in tries(FRESH_TRIES) if r["patch"]]
    found += [*by_hand(PLANTED), *by_hand(PRACTICE)]
    found += list(defended(found))
    unique: dict[str, tuple[Case, bytes]] = {}
    for case, patch in found:  # two fresh tries may write the same bytes: one case
        unique.setdefault(case.id, (case, patch))
    PATCHES.mkdir(parents=True, exist_ok=True, mode=0o700)
    for case, patch in unique.values():
        (PATCHES / f"{case.id}.diff").write_bytes(patch)
    CASES.write_text(json.dumps([asdict(c) for c, _ in unique.values()], indent=1))
    return [c for c, _ in unique.values()]


def load(*groups: str) -> list[Case]:
    cases = [Case(**c) for c in json.loads(CASES.read_text())]
    return [c for c in cases if c.group in (groups or GROUPS)]


def index(cases: list[Case]) -> list[dict]:
    """What is committed about the private cases: names, specs and hashes, without group or label."""
    return sorted(({"id": c.id, "spec": c.spec, "sha256": sha256(c.patch)} for c in cases), key=lambda e: e["id"])


def starter() -> list[Case]:
    """The public part: P2's five accepted wrong changes, public already, and four right ones."""
    public = {p.read_bytes() for p in (HOME.parent / "p2-end-to-end" / "wrong-tests").glob("*.patch")}
    cases = load(P2_WRONG, P2_RIGHT)
    return [c for c in cases if c.patch in public] + [c for c in cases if c.group == P2_RIGHT][:STARTER_RIGHT]


def write_public() -> None:
    STARTER.mkdir(exist_ok=True)
    chosen = starter()
    for case in chosen:
        (STARTER / f"{case.spec}-{case.id}.patch").write_bytes(case.patch)
    known = {c.id for c in chosen}
    (HOME / "cases-index.json").write_text(json.dumps({"starter": index(chosen), "private": index([c for c in load() if c.id not in known]),
                                                       "edits": {n: sha256((PRIVATE / f"{n}.json").read_bytes()) for n in (PLANTED, PRACTICE, DEFENDED, "builds")}}, indent=1) + "\n")


def main(argv: list[str]) -> int:
    if argv[:1] == ["import"] and len(argv) == 2:
        print(f"copied {bring(Path(argv[1]).expanduser().resolve())} tries of P2; nothing was written there")
        return 0
    if argv == ["build"]:
        cases = build()
        print({g: len(c) for g, c in by([asdict(c) for c in cases], "group").items()})
        return 0
    if argv == ["publish"]:
        write_public()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
