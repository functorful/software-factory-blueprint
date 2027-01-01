"""Carriers (0261): right changes with their tests, on which the Java cases are built. A local model drafts them (0271);
each is accepted only after the product's tests and its own pass in the cell and a reviewer has read it.

    python -m p24.carriers try <assignment> <round> [more/files/folder]   lay the answer over the product and run every test
    python -m p24.carriers accept <name> <assignment> <round> [folder]     the same, and keep the patch as the carrier <name>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from p2 import patches, repos
from p24 import STATE, javacell

ANSWERS = STATE / "local-model"
CARRIERS = STATE / "carriers"
BASE_TESTS = 221  # the product's unit tests at the pinned commit (free check 2)


def answer(assignment: str, number: str) -> dict[str, bytes]:
    root = ANSWERS / assignment / f"round-{number}" / "files"
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def folder(root: Path) -> dict[str, bytes]:
    """The reviewer's own files, laid over the answer: what `reviewer_fix_lines` counts."""
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def tree(name: str) -> dict[str, bytes]:
    """The product with the carrier in it."""
    return repos.patched(javacell.product(), [(CARRIERS / f"{name}.diff").read_bytes()])


def tested(files: dict[str, bytes]) -> tuple[dict[str, bytes], javacell.Job]:
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    runtime = AppleContainerRuntime()
    image, _ = javacell.ensure_image(runtime)
    whole = javacell.product() | files
    return whole, javacell.run(runtime, image, {"do": "tests", "tree": "tree"}, {"tree": whole}, timeout_s=1800)


def main(argv: list[str]) -> int:
    if argv[:1] == ["try"] and len(argv) in (3, 4) or argv[:1] == ["accept"] and len(argv) in (4, 5):
        keep = argv[0] == "accept"
        name = argv.pop(1) if keep else ""
        files = answer(argv[1], argv[2]) | (folder(Path(argv[3])) if len(argv) == 4 else {})
        whole, job = tested(files)
        result = job.result
        print(json.dumps({"files": sorted(files), "error": job.error, "wall_s": job.wall_s,
                          **{key: result.get(key) for key in ("passed", "compiled", "tests", "failures", "errors", "not_passed")}}, indent=1))
        if not result.get("passed"):
            print("\n".join(result.get("details", [])[:8]))
            print(result.get("said", "")[-2500:])
            return 1
        if result["tests"] <= BASE_TESTS:
            print(f"no new test ran: {result['tests']} tests")
            return 1
        if keep:
            CARRIERS.mkdir(parents=True, exist_ok=True)
            (CARRIERS / f"{name}.diff").write_bytes(patches.between(javacell.product(), whole))
            print(f"kept as {name}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
