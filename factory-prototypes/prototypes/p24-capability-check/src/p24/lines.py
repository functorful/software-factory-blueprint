"""The list of unexplained lines of one change (0268), made in a judging cell.

    python -m p24.lines carrier <name>     the list of one carrier: practice, never scored
"""

from __future__ import annotations

import difflib
import json
import sys

from p24 import carriers, javacell

SHIPPED = "/src/main/java/"
TIMEOUT_S = 3600


def changed_lines(old: dict[str, bytes], new: dict[str, bytes]) -> dict[str, list[int]]:
    """For each Java file that ships: the lines of the new file that the change added or altered."""
    found = {}
    for path, data in new.items():
        if SHIPPED in f"/{path}" and path.endswith(".java") and old.get(path) != data:
            before, after = old.get(path, b"").decode().splitlines(), data.decode().splitlines()
            lines = [n + 1 for tag, _a, _b, first, last in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
                     if tag in ("replace", "insert") for n in range(first, last) if after[n].strip()]
            if lines:
                found[path] = lines
    return found


def listed(runtime, image: str, old: dict[str, bytes], new: dict[str, bytes]) -> dict:
    """The verdict on every changed statement, and the list as file, lines and text: it says nothing else (0268 decision 6)."""
    changed = changed_lines(old, new)
    if not changed:
        return {"statements": [], "unexplained": {}, "list": [], "seconds": 0.0, "test_runs": 0}
    job = javacell.run(runtime, image, {"do": "lines", "changed": changed}, {"after": new}, timeout_s=TIMEOUT_S)
    if job.error:
        return {"error": job.error, "seconds": job.wall_s}
    result = job.result
    result["list"] = [{"file": path, "line": n, "text": new[path].decode().splitlines()[n - 1].strip()}
                      for path, lines in sorted(result["unexplained"].items()) for n in lines]
    result["changed_lines"] = sum(map(len, changed.values()))
    result["wall_s"] = job.wall_s
    return result


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "carrier":
        from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
        runtime = AppleContainerRuntime()
        image, _ = javacell.ensure_image(runtime)
        print(json.dumps(listed(runtime, image, javacell.product(), carriers.tree(argv[1])), indent=1))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
