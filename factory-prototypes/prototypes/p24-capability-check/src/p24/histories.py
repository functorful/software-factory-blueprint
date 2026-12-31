"""The public histories (0263): which commits are scored, which are practice, and whether their Java compiles (free check 5).

    python -m p24.histories list <name>        how many commits each part has
    python -m p24.histories compile <name>     compiles every scored commit and its parent in a cell without a network

The clones are bare and are only read. Nothing of them is ever run: Java sources are compiled, by the JDK's compiler alone.
"""

from __future__ import annotations

import json
import subprocess
import sys

from p24 import STATE, javacell, plan

CLONES = STATE / "histories"
RESULTS = STATE / "histories-compiled"
TIMEOUT_S = 6 * 3600


def clone(name: str):
    return CLONES / f"{name}.git"


def _git(name: str, *args: str) -> str:
    return subprocess.run(["git", "--git-dir", str(clone(name)), *args], capture_output=True, text=True, check=True).stdout


def commits(name: str, scored: bool = True) -> list[dict]:
    """Commits with one parent that change a source file, oldest first: `{commit, parent, files}`. Merges are left out."""
    pin = {**plan.HISTORIES, **plan.PRACTICE_HISTORIES}[name]
    suffix = ".py" if pin["language"] == "python" else ".java"
    when = [f"--since={pin['since']}"] if scored and pin["since"] else [f"--until={pin['since']}"] if pin["since"] else []
    raw = _git(name, "log", "--no-merges", "--first-parent", "--reverse", "--format=%x00%H %P", "--name-only", *when, pin["head"], "--", *pin["source"])
    found = []
    for block in raw.split("\0")[1:]:
        head, *names = [line for line in block.splitlines() if line]
        commit, *parents = head.split()
        files = [n for n in names if n.endswith(suffix) and n.startswith(tuple(pin["source"]))]
        if len(parents) == 1 and files:
            found.append({"commit": commit, "parent": parents[0], "files": files})
    return found


def compile_all(name: str, limit: int = 0) -> dict:
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    pin = plan.HISTORIES.get(name) or plan.PRACTICE_HISTORIES[name]
    runtime = AppleContainerRuntime()
    image, _ = javacell.ensure_image(runtime)
    todo = commits(name)[:limit] if limit else commits(name)  # a limit is for practice: the oldest commits, which need no library
    job = javacell.run(runtime, image, {"do": "history", "commits": todo, "source": list(pin["source"])}, {}, timeout_s=TIMEOUT_S,
                       folders={"history": clone(name)})
    if job.error:
        raise SystemExit(job.error)
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{name}.json").write_text(json.dumps(job.result))
    rows = job.result["commits"]
    both = sum(r["before"] and r["after"] for r in rows)
    return {"history": name, "commits": len(rows), "both_compile": both, "share": round(both / len(rows), 4), "wall_s": job.wall_s}


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "list":
        print(json.dumps({"scored": len(commits(argv[1])), "practice": len(commits(argv[1], scored=False))}))
    elif len(argv) in (2, 3) and argv[0] == "compile":
        print(json.dumps(compile_all(argv[1], int(argv[2]) if len(argv) == 3 else 0)))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
