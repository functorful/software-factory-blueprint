"""Freeze (b) of 0270: the check, its tables, the settings and what scores with them, as one hash in git.

    python -m p24.freeze write      writes `check-freeze.json`; commit it before anything is scored
    python -m p24.freeze check      says whether the files are still the frozen ones

Scores are stored under the hash, and a scored run under another hash is refused.
"""

from __future__ import annotations

import hashlib
import json
import sys

from p24 import HOME

FROZEN = HOME / "check-freeze.json"
SCHEMA = "factory.p24-check-freeze/1"
PARTS = ("src/p24check", "src/p24lines", "cell", "settings.json", "src/p24/score.py", "src/p24/lines.py", "src/p24/histories.py",
         "src/p24/javacell.py", "src/p24/limits.py")


class NotFrozen(RuntimeError):
    """There is no freeze, or a frozen file has changed since."""


def files() -> dict[str, str]:
    found = {}
    for part in PARTS:
        path = HOME / part
        for file in ([path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts)):
            found[file.relative_to(HOME).as_posix()] = hashlib.sha256(file.read_bytes()).hexdigest()
    return found


def digest(found: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(found, sort_keys=True).encode()).hexdigest()


def write() -> str:
    found = files()
    FROZEN.write_text(json.dumps({"schema": SCHEMA, "sha256": digest(found), "files": found}, indent=1, sort_keys=True) + "\n")
    return digest(found)


def frozen() -> str:
    """The hash of the freeze, when every file is still what was frozen."""
    if not FROZEN.is_file():
        raise NotFrozen("the check is not frozen: python -m p24.freeze write, and commit the file")
    kept, now = json.loads(FROZEN.read_text()), files()
    changed = sorted(name for name in kept["files"].keys() | now.keys() if kept["files"].get(name) != now.get(name))
    if changed:
        raise NotFrozen(f"changed since the freeze: {', '.join(changed)}")
    return kept["sha256"]


def main(argv: list[str]) -> int:
    if argv == ["write"]:
        print(write())
    elif argv == ["check"]:
        try:
            print(frozen())
        except NotFrozen as exc:
            print(exc)
            return 1
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
