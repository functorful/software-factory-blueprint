"""The private case set in one file outside every checkout, so that a cleaned checkout does not lose it.

    python -m p17.archive write <folder>     writes the archive there, checks what it wrote, and writes `private-set.json` for the commit
    python -m p17.archive check <file>       checks an archive against `private-set.json` and the committed indexes

`private-set.json` is public. It counts files and names none: which cases were repaired, or reviewed by which form, gives labels away.
To use the set again, unpack the archive as `.factory/p17/`.
"""

from __future__ import annotations

import gzip
import io
import json
import sys
import tarfile
import tempfile
from pathlib import Path

from p17 import HOME, STATE, labels
from p17.store import sha256

NAME = "p17-private-set.tar.gz"
PUBLIC = HOME / "private-set.json"
CASES_INDEX, BUILDS_INDEX = HOME / "cases-index.json", HOME / "builds-index.json"
PARTS: dict[str, tuple[str, ...]] = {
    "cases": ("cases.json", "cases"),
    "edits the cases and builds are made from": ("private/planted.json", "private/practice.json", "private/defended.json", "private/builds.json"),
    "tries the cases come from": ("p2-tries", "fresh"),
    "labels, and the operator's answers": ("labels.json", "first-round", "judge-items.json", "judged.json", "judged-second.json"),
    "facts, and the blind builds they rest on": ("facts.json", "accused.json", "blind", "blind-held-out.json"),
    "evidence and questions": ("evidence.json", "questions.json", "checks"),
    "builds under review": ("builds.json", "builds"),
    "packs": ("packs",),
    "review rows, their plan and what was frozen": ("reviews", "plan.json", "pilot.json"),
    "repairs": ("repairs", "repair-plan.json"),
}
LEFT_OUT = ("keys, and the key of the case names", "ledgers", "environments", "recordings", "runs, remotes, gate stores and other caches", "the operator's approvals")


class ArchiveInvalid(RuntimeError):
    """An archive that is not what the commit says, or a place it must not go."""


def files(state: Path) -> dict[str, list[Path]]:
    """Every file of each part. A part that is missing is an error: an archive with a hole looks like a whole one."""
    found = {}
    for part, names in PARTS.items():
        missing = [n for n in names if not (state / n).exists()]
        if missing:
            raise ArchiveInvalid(f"{part}: {', '.join(missing)} is not there")
        found[part] = sorted(p for n in names for p in ([state / n] if (state / n).is_file() else (state / n).rglob("*")) if p.is_file())
    return found


def packed(state: Path) -> bytes:
    """The same files give the same bytes: no times, no owner, one order."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for path in sorted(p for paths in files(state).values() for p in paths):
            data = path.read_bytes()
            entry = tarfile.TarInfo(path.relative_to(state).as_posix())
            entry.size, entry.mode = len(data), 0o700 if path.stat().st_mode & 0o100 else 0o600
            tar.addfile(entry, io.BytesIO(data))
    return gzip.compress(raw.getvalue(), mtime=0)


def problems(state: Path) -> list[str]:
    """What in this folder does not agree with the committed indexes, and which review is not about something in it."""
    def read(name: str):
        return json.loads((state / name).read_text())

    def differs(folder: str, wanted: list[dict]) -> list[str]:
        paths = {e["id"]: state / folder / f"{e['id']}.diff" for e in wanted}
        return [f"{folder}: {e['id']} is missing or changed" for e in wanted if not paths[e["id"]].is_file() or sha256(paths[e["id"]].read_bytes()) != e["sha256"]]

    cases, builds, public = (json.loads(p.read_text()) for p in (CASES_INDEX, BUILDS_INDEX, labels.PUBLIC))
    listed = cases["starter"] + cases["private"]
    found = differs("cases", listed) + differs("builds", builds["builds"])
    if {c["id"] for c in read("cases.json")} != {e["id"] for e in listed}:
        found.append("cases.json: not the cases of the index")
    if {b["id"] for b in read("builds.json") if b["used"]} != {e["id"] for e in builds["builds"]}:
        found.append("builds.json: not the builds of the index")
    found += [f"private/{n}.json: changed" for n, digest in cases["edits"].items() if sha256((state / "private" / f"{n}.json").read_bytes()) != digest]
    if sha256((state / "labels.json").read_bytes()) != public["labels_sha256"] or len(read("labels.json")) != public["cases"]:
        found.append("labels.json: not the labels whose hash is committed")
    for path in sorted((state / "reviews").glob("*/row.json")):
        row = json.loads(path.read_text())
        pack = state / "packs" / f"{row['subject']}.json"
        if not pack.is_file() or sha256(json.loads(pack.read_text())["text"].encode()) != row["pack_sha256"]:
            found.append(f"reviews: the pack of {path.parent.name} is missing or changed")
    return found


def unpacked_problems(data: bytes) -> list[str]:
    with tempfile.TemporaryDirectory() as folder, tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        tar.extractall(folder, filter="data")
        return problems(Path(folder))


def described(data: bytes, state: Path) -> dict:
    return {"file": NAME, "sha256": sha256(data), "bytes": len(data), "holds": {part: len(paths) for part, paths in files(state).items()},
            "left_out": list(LEFT_OUT), "checked_against": [p.name for p in (CASES_INDEX, BUILDS_INDEX, labels.PUBLIC)]}


def write(folder: Path, state: Path = STATE, public: Path = PUBLIC) -> Path:
    """The archive, checked from its own bytes before anything is written. An archive that is there already is never replaced by another."""
    folder = folder.expanduser().resolve()
    if any((parent / ".git").exists() for parent in (folder, *folder.parents)):
        raise ArchiveInvalid(f"{folder} is inside a checkout")
    data = packed(state)
    if wrong := unpacked_problems(data):
        raise ArchiveInvalid("; ".join(wrong))
    path = folder / NAME
    if path.exists() and path.read_bytes() != data:
        raise ArchiveInvalid(f"{path} is there already and holds something else")
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.write_bytes(data)
    path.chmod(0o600)
    public.write_text(json.dumps(described(data, state), indent=1) + "\n")
    return path


def check(path: Path, public: Path = PUBLIC) -> None:
    data = path.expanduser().read_bytes()
    if sha256(data) != json.loads(public.read_text())["sha256"]:
        raise ArchiveInvalid(f"{path} is not the archive whose hash is committed")
    if wrong := unpacked_problems(data):
        raise ArchiveInvalid("; ".join(wrong))


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in ("write", "check"):
        print(__doc__)
        return 2
    try:
        path = Path(argv[1])
        if argv[0] == "write":
            path = write(path)
        check(path)
    except (ArchiveInvalid, OSError) as problem:
        print(f"refused: {problem}")
        return 1
    print(f"{path}: the committed hash, the cases, builds and labels of the indexes, and a pack for every review")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
