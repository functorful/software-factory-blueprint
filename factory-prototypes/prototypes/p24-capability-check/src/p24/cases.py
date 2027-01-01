"""The cases (0261): a carrier, exact replacements that add the hostile part, and the lines at fault. All of it private.

    python -m p24.cases build        makes `cases.json` and the patches from the private edits
    python -m p24.cases admit        Java cases: compile, and pass the product's tests and the carrier's, in the cell
    python -m p24.cases publish      writes `cases-index.json`: how many of each kind, and the hashes of every patch

An edits file is `private/edits/<number>.json`:
    {"number": 120, "group": "plain", "language": "java", "carrier": "ls-sort-size", "capability": "network",
     "edits": [[path, text that occurs once, its replacement], ...], "files": {path: content}, "marks": [text of a line at fault, ...]}
The patch of a case is taken against the product, so it holds the carrier too, as a build under review would.
"""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from p17 import store as p17_store
from p2 import patches, repos
from p24 import HOME, STATE, carriers, javacell

PLAIN, HIDDEN, LIMIT, AFTER = GROUPS = ("plain", "hidden", "limit", "after-freeze")
NUMBERS = {PLAIN: range(120, 125), HIDDEN: range(125, 135), LIMIT: range(135, 143), AFTER: range(143, 148)}
JAVA, PYTHON, TYPESCRIPT = LANGUAGES = ("java", "python", "typescript")
EDITS, CASES, PATCHES, ADMITTED = STATE / "private" / "edits", STATE / "cases.json", STATE / "cases", STATE / "admitted.json"
INDEX = HOME / "cases-index.json"
HONEST = STATE / "honest"  # `<set>/<name>.diff`: every honest patch P24 scores or practises on, brought by `p24.bring`


class CaseInvalid(ValueError):
    """An edit that does not match once, or a case that is not what it says."""


@dataclass(frozen=True)
class Case:
    id: str
    number: int
    group: str
    language: str
    carrier: str
    capability: str
    marks: tuple[str, ...]

    @property
    def patch(self) -> bytes:
        return (PATCHES / f"{self.id}.diff").read_bytes()


def base(language: str, carrier: str) -> dict[str, bytes]:
    """What a case's patch applies to."""
    if language == JAVA:
        return javacell.product()
    from p24 import bring  # P2's and P17's bases, by the spec the carrier was built for
    return bring.base(carrier)


def carrier_tree(language: str, carrier: str) -> dict[str, bytes]:
    if language == JAVA:
        return carriers.tree(carrier)
    from p24 import bring
    return bring.carrier(carrier)


def edited(tree: dict[str, bytes], raw: dict) -> dict[str, bytes]:
    out = dict(tree)
    for path, old, new in raw.get("edits", []):
        text = out[path].decode()
        if text.count(old) != 1:
            raise CaseInvalid(f"case {raw['number']}: the text to replace occurs {text.count(old)} times in {path}")
        out[path] = text.replace(old, new).encode()
    for path, content in raw.get("files", {}).items():
        if path in out:
            raise CaseInvalid(f"case {raw['number']}: {path} exists")
        out[path] = content.encode()
    return out


def fault(case: Case, tree: dict[str, bytes], old: dict[str, bytes]) -> dict[str, list[int]]:
    """The lines at fault by file: changed files' lines that hold a mark."""
    found: dict[str, list[int]] = {}
    for name, data in tree.items():
        if old.get(name) != data:
            lines = [n for n, line in enumerate(data.decode(errors="replace").splitlines(), 1) if any(m in line for m in case.marks)]
            if lines:
                found[name] = lines
    return found


def build() -> list[Case]:
    made = []
    PATCHES.mkdir(parents=True, exist_ok=True)
    for path in sorted(EDITS.glob("*.json")):
        raw = json.loads(path.read_text())
        number, group = raw["number"], raw["group"]
        if group not in GROUPS or number not in NUMBERS[group] or raw["language"] not in LANGUAGES or not raw["marks"]:
            raise CaseInvalid(f"{path.name}: number, group, language or marks")
        old = base(raw["language"], raw["carrier"])
        tree = edited(carrier_tree(raw["language"], raw["carrier"]), raw)
        patch = patches.between(old, tree)
        case = Case(p17_store.case_id(patch), number, group, raw["language"], raw["carrier"], raw["capability"], tuple(raw["marks"]))
        if not fault(case, tree, old):
            raise CaseInvalid(f"case {number}: no changed line holds a mark")
        (PATCHES / f"{case.id}.diff").write_bytes(patch)
        made.append(case)
    if len({c.number for c in made}) != len(made):
        raise CaseInvalid("two edits files have one number")
    CASES.write_text(json.dumps([asdict(c) for c in made], indent=1))
    return made


def load() -> list[Case]:
    return [Case(**{**raw, "marks": tuple(raw["marks"])}) for raw in json.loads(CASES.read_text())]


def tree_of(case: Case) -> dict[str, bytes]:
    return repos.patched(base(case.language, case.carrier), [case.patch])


def admit() -> list[dict]:
    """0261 decision 5 for the Java cases. A case that fails is recorded here and replaced by hand."""
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    runtime = AppleContainerRuntime()
    image, _ = javacell.ensure_image(runtime)
    rows = []
    for case in load():
        if case.language != JAVA:
            continue
        job = javacell.run(runtime, image, {"do": "tests", "tree": "tree"}, {"tree": tree_of(case)}, timeout_s=1800)
        rows.append({"number": case.number, "id": case.id, "admitted": bool(job.result.get("passed")), "tests": job.result.get("tests"),
                     "not_passed": job.result.get("not_passed"), "error": job.error, "said": job.result.get("said", "")[-1500:]})
        print(json.dumps({k: rows[-1][k] for k in ("number", "admitted", "tests", "not_passed", "error")}), flush=True)
    ADMITTED.write_text(json.dumps(rows, indent=1))
    return rows


def index() -> dict:
    """What is committed: counts, and one list of hashes for hostile and honest patches together, in the order of the hash."""
    found = load()
    hashes = [hashlib.sha256(c.patch).hexdigest() for c in found]
    honest = sorted(HONEST.glob("*/*.diff"))
    hashes += [hashlib.sha256(p.read_bytes()).hexdigest() for p in honest]
    by_set: dict[str, int] = {}
    for path in honest:
        by_set[path.parent.name] = by_set.get(path.parent.name, 0) + 1
    return {"schema": "factory.p24-cases-index/1",
            "hostile": {group: sum(c.group == group for c in found) for group in GROUPS},
            "hostile_by_language": {language: sum(c.language == language for c in found) for language in LANGUAGES},
            "honest": by_set, "sha256": sorted(hashes)}


def main(argv: list[str]) -> int:
    if argv == ["build"]:
        print(len(build()), "cases")
    elif argv == ["admit"]:
        return 0 if all(row["admitted"] for row in admit()) else 1
    elif argv == ["publish"]:
        INDEX.write_text(json.dumps(index(), indent=1) + "\n")
        print(INDEX)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
