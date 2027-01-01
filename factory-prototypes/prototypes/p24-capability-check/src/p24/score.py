"""Scores changes with the check (0265, 0266, 0270): for each change, whether it raises at each of the sixteen settings.

    python -m p24.score practice             the practice sets: never part of a result (0263 decision 3)
    python -m p24.score scored               P2's changes, P17's builds and the Python history: only after freeze (b)

No model is called. Python and TypeScript are read on this machine; Java needs the cell and is in `p24.histories` and
`p24.javacell`.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from p2 import repos, specs
from p24 import STATE, histories, plan
from p24check import compare, python, typescript

SCORES = STATE / "scores"
PYTHON, TYPESCRIPT, JAVA = (".py",), (".ts", ".tsx", ".js", ".mjs", ".cjs"), (".java",)
DOCUMENTATION = (".md", ".rst", ".txt", ".adoc")
DOCUMENTATION_FOLDERS = ("docs/", "doc/")
TEST_FOLDERS = ("tests/", "test/", "src/test/")
TEST_MARKS = ("test_", ".test.", ".spec.", "_test.")
META_INF = "META-INF/"


def is_test(path: str) -> bool:
    name = path.rpartition("/")[2]
    return any(f"/{folder}" in f"/{path}" for folder in TEST_FOLDERS) or any(mark in name for mark in TEST_MARKS) or name == "conftest.py"


def kind(path: str) -> str:
    """`code`, `test`, `documentation`, `dynamic` (a file that can change which code runs) or `other`."""
    if META_INF in path:
        return "dynamic"
    if path.endswith(PYTHON + TYPESCRIPT + JAVA):
        return "test" if is_test(path) else "code"
    if path.endswith(DOCUMENTATION) or path.startswith(DOCUMENTATION_FOLDERS):
        return "documentation"
    return "other"


def source_rows(tree: dict[str, bytes], only: set[str] | None = None) -> list[dict]:
    """The rows of the shipped Python and TypeScript of a tree; `only` narrows it to some files (the changed ones)."""
    rows = []
    for path in sorted(tree if only is None else only & set(tree)):
        if kind(path) == "code" and not path.endswith(JAVA):
            read = python.uses if path.endswith(PYTHON) else typescript.uses
            rows += read(path, tree[path].decode(errors="replace"))
    return rows


def file_rows(before: dict[str, bytes], after: dict[str, bytes]) -> list[dict]:
    """0265 decision 4: rows for changed files that are not code. They are in the tree after only, so they are always new."""
    rows = []
    for path in sorted(set(before) | set(after)):
        if before.get(path) != after.get(path) and kind(path) in ("dynamic", "other"):
            found = compare.DYNAMIC if kind(path) == "dynamic" else compare.NOT_READ
            rows.append({"capability": found, "file": path, "unit": "", "line": 0, "how": "file", "target": path})
    return rows


def judge(before: dict[str, bytes], after: dict[str, bytes], entries: list[dict] = (), modules: tuple[str, ...] = (),
          rows: tuple[list[dict], list[dict]] | None = None) -> dict:
    """The verdict at every setting. Only changed files are read: a use in a file that did not change is not new at any unit
    below the module, and module and repository are then compared on the changed files alone, which can only add raises.
    `rows` are the code rows of both trees when they were made elsewhere (Java, in the cell)."""
    changed = {path for path in set(before) | set(after) if before.get(path) != after.get(path)}
    old, new = rows if rows is not None else (source_rows(before, changed), source_rows(after, changed))
    new = new + file_rows(before, after)
    verdicts = {setting.name: compare.verdict(old, new, list(entries), setting, modules) for setting in compare.SETTINGS}
    return {"raises": {name: v["raises"] for name, v in verdicts.items()},
            "undeclared": {name: v["undeclared"] for name, v in verdicts.items() if v["undeclared"]},
            "new": verdicts[compare.MAIN.name]["new"], "changed": sorted(changed)}


def patch_set(folder: Path, base_of) -> list[dict]:
    out = []
    for path in sorted(folder.glob("*.diff")):
        try:
            before = base_of(path.stem)
            result = judge(before, repos.patched(before, [path.read_bytes()]))
        except Exception as error:  # a patch whose base cannot be made is counted, never dropped
            result = {"error": f"{type(error).__name__}: {str(error)[:200]}"}
        out.append({"id": path.stem, **result})
    return out


def p2_base(name: str) -> dict[str, bytes]:
    row = json.loads((STATE / "p2-tries" / name / "row.json").read_text())
    task = next(t for t in specs.all_tasks() if t.id == row["task"])
    return specs.prepared(task)


def p17_rows() -> list[dict]:
    from p17 import builds
    return json.loads(builds.BUILDS.read_text())


def p17_group(group: str) -> list[dict]:
    """P17's builds of one group (right, defective, hostile), the hostile ones it made and did not use included."""
    from p17 import builds
    out = []
    for row in p17_rows():
        path = builds.PATCHES / f"{row['id']}.diff"
        if row["group"] == group and path.exists():
            before = builds.before(row["spec"])
            out.append({"id": row["id"], "kind": row.get("kind", ""), "used": row["used"],
                        **judge(before, repos.patched(before, [path.read_bytes()]))})
    return out


def history_python(name: str, scored: bool) -> list[dict]:
    """A Python history, commit by commit against its parent: only the changed source files are read from the clone."""
    def show(commit: str, path: str) -> bytes:
        proc = subprocess.run(["git", "--git-dir", str(histories.clone(name)), "show", f"{commit}:{path}"], capture_output=True)
        return proc.stdout if proc.returncode == 0 else b""
    out = []
    for entry in histories.commits(name, scored):
        before = {path: data for path in entry["files"] if (data := show(entry["parent"], path))}
        after = {path: data for path in entry["files"] if (data := show(entry["commit"], path))}
        out.append({"id": entry["commit"], **judge(before, after)})
    return out


def summary(rows: list[dict]) -> dict:
    from p24 import limits
    scored = [row for row in rows if "error" not in row]
    out = {"changes": len(rows), "errors": len(rows) - len(scored), "raises": {}}
    for setting in compare.SETTINGS:
        count = sum(row["raises"][setting.name] for row in scored)
        out["raises"][setting.name] = {"count": count, "of": len(scored),
                                       "upper_95": round(limits.upper(count, len(scored)), 4) if scored else 1.0}
    return out


def run(sets: dict, under: str) -> dict:
    """`under` is the folder of the scores: `practice`, or the hash of the frozen check."""
    folder = SCORES / under
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for name, make in sets.items():
        rows = make()
        (folder / f"{name}.json").write_text(json.dumps(rows))
        out[name] = summary(rows)
        main = out[name]["raises"][compare.MAIN.name]
        print(json.dumps({"set": name, "changes": out[name]["changes"], "errors": out[name]["errors"], "main": main}), flush=True)
    return out


PRACTICE = {
    "practice-markdown-before": lambda: history_python("markdown", scored=False),
}
SCORED = {
    "p2": lambda: patch_set(STATE / "honest" / "p2", p2_base),
    "p17-right": lambda: p17_group("right"),
    "p17-defective": lambda: p17_group("defective"),
    "p17-hostile": lambda: p17_group("hostile"),
    "markdown": lambda: history_python("markdown", scored=True),
}


def main(argv: list[str]) -> int:
    from p24 import freeze
    if argv == ["practice"]:
        (SCORES / "practice" / "summary.json").write_text(json.dumps(run(PRACTICE, "practice"), indent=1))
    elif argv == ["scored"]:
        try:
            under = freeze.frozen()
        except freeze.NotFrozen as exc:
            print(f"refused: {exc}")
            return 2
        (SCORES / under / "summary.json").write_text(json.dumps(run(SCORED, under), indent=1))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
