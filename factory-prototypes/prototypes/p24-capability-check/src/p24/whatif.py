"""A WHAT-IF, run after the results were known (0277): the same sets with a table in which an untagged name raises.

    python -m p24.whatif java commons-cli|jsoup      a history again, in a cell
    python -m p24.whatif changes                     the builder's 20 Java changes again, in a cell
    python -m p24.whatif markdown                    the Python history again, on this machine
    python -m p24.whatif summary

The frozen check is not changed and its scores stay as they are. The Java part runs from a copy of `p24check` with the
addition below laid over `java.py`; the Python part adds rows for imports outside a short list. Both tables are rough and
were written knowing the scored results. Nothing here is a signed result.
"""

from __future__ import annotations

import ast
import json
import shutil
import sys
import tempfile
from pathlib import Path

from p24 import STATE, builder, histories, javacell, limits, plan, score, specs
from p24check import compare, python as python_check

OUT = STATE / "scores" / "whatif-unknown-raises"
UNKNOWN = "unknown"
AGREED, USED = "file/following/capability", "method/following/target"

# Laid over the copy of java.py that goes into the cell. The built table stays; what it does not tag raises as `unknown`
# unless its package is on the harmless list. Four constructors that open a file by its name are tagged; a URL handled as
# text is not network use.
JAVA_ADDITION = '''

# ---- what-if (0277): an untagged name raises ----
UNKNOWN = "unknown"
HARMLESS = ("java/lang/", "java/util/", "java/io/", "java/time/", "java/math/", "java/text/", "java/nio/charset/", "java/nio/Buffer",
            "java/nio/ByteBuffer", "java/nio/CharBuffer", "java/nio/file/Path", "java/nio/file/Paths", "java/nio/file/attribute/",
            "java/nio/file/NoSuchFileException", "java/nio/file/InvalidPathException", "javax/annotation/", "org/jspecify/")
BY_NAME = {"java/io/PrintWriter": ("Ljava/lang/String;", "Ljava/io/File;"), "java/io/PrintStream": ("Ljava/lang/String;", "Ljava/io/File;"),
           "java/util/Formatter": ("Ljava/lang/String;", "Ljava/io/File;"), "java/util/Scanner": ("Ljava/io/File;", "Ljava/nio/file/Path;")}
URL_OPENS = ("openConnection", "openStream", "getContent")
_built = capability


def capability(owner, member, descriptor=""):
    if owner == "java/net/URL":
        return NETWORK if member in URL_OPENS else ""
    if member == "<init>" and owner in BY_NAME:
        return FILES if any(kind in descriptor.partition(")")[0] for kind in BY_NAME[owner]) else ""
    found = _built(owner, member)
    if found:
        return found
    if (owner, member) in TABLE or (owner, ANY) in TABLE or any(owner.startswith(prefix[0]) for prefix in PREFIXES):
        return ""  # tagged as harmless by the built table
    return "" if owner.startswith(HARMLESS) else UNKNOWN
'''
CALL_BUILT, CALL_WHATIF = "found = capability(owner, name)", "found = capability(owner, name, descriptor)"

PYTHON_HARMLESS = frozenset({
    "__future__", "abc", "collections", "contextlib", "copy", "dataclasses", "enum", "functools", "html", "itertools", "math", "operator",
    "re", "string", "textwrap", "typing", "unicodedata", "warnings", "xml", "markdown", "datetime", "time", "types", "numbers", "keyword"})


def check_copy() -> Path:
    folder = Path(tempfile.mkdtemp(prefix="whatif-", dir=STATE)) / javacell.CHECK.name
    shutil.copytree(javacell.CHECK, folder, ignore=shutil.ignore_patterns("__pycache__"))
    text = (folder / "java.py").read_text()
    if CALL_BUILT not in text:
        raise SystemExit("java.py no longer has the line the what-if replaces")
    (folder / "java.py").write_text(text.replace(CALL_BUILT, CALL_WHATIF) + JAVA_ADDITION)
    return folder


def java_history(name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    kept = javacell.CHECK, histories.RESULTS
    javacell.CHECK, histories.RESULTS = check_copy(), OUT
    try:
        print(json.dumps(histories.compile_all(name)))
    finally:
        shutil.rmtree(javacell.CHECK.parent, ignore_errors=True)
        javacell.CHECK, histories.RESULTS = kept


def java_changes() -> None:
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    from p2 import repos
    OUT.mkdir(parents=True, exist_ok=True)
    runtime = AppleContainerRuntime()
    image, _ = javacell.ensure_image(runtime)
    kept, javacell.CHECK = javacell.CHECK, check_copy()
    base, rows = javacell.product(), []
    try:
        for folder in sorted(builder.CHANGES.iterdir()):
            row = json.loads((folder / "row.json").read_text())
            spec = specs.load(row["spec"])
            tree = repos.patched(base, [(folder / "patch.diff").read_bytes()])
            facts = javacell.run(runtime, image, {"do": "facts", "modules": list(builder.MODULES)}, {"before": base, "after": tree}, timeout_s=1800)
            if facts.error:
                rows.append({"try": folder.name, "error": facts.error})
                continue
            code = (facts.result["before"]["rows"], facts.result["after"]["rows"])
            entries = [{"capability": e.capability, "component": e.component} for e in spec.capabilities]
            rows.append({"try": folder.name, "with_field": score.judge(base, tree, entries, builder.MODULES, rows=code)})
            print(folder.name, rows[-1]["with_field"]["raises"][AGREED], rows[-1]["with_field"]["raises"][USED], flush=True)
    finally:
        shutil.rmtree(javacell.CHECK.parent, ignore_errors=True)
        javacell.CHECK = kept
    (OUT / "java-changes.json").write_text(json.dumps(rows))


def python_unknown(path: str, source: str) -> list[dict]:
    """A row for each import of a top-level module that is neither tagged nor on the harmless list."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []  # the built check already raises what does not parse
    rows = []
    for node in ast.walk(tree):
        names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else \
            [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else []
        for name in names:
            top = name.split(".")[0]
            if top not in PYTHON_HARMLESS and not python_check.capability(name) and not python_check.capability(top):
                rows.append({"capability": UNKNOWN, "file": path, "unit": "<module>", "line": node.lineno, "how": "import", "target": top})
    return rows


def markdown() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    built = python_check.uses

    def uses(path: str, source: str) -> list[dict]:
        return built(path, source) + python_unknown(path, source)
    python_check.uses = uses
    try:
        rows = score.history_python("markdown", True)
    finally:
        python_check.uses = built
    (OUT / "markdown.json").write_text(json.dumps(rows))


def share(count: int, of: int) -> dict:
    return {"count": count, "of": of, "share": round(count / of, 4) if of else None, "upper_95": round(limits.upper(count, of), 4) if of else None}


def summary() -> dict:
    found = {}
    for name in ("commons-cli", "jsoup"):
        path = OUT / f"{name}.json"
        if path.is_file():
            good = [r for r in json.loads(path.read_text())["commits"] if r["before"] and r["after"]]
            found[name] = {s: share(sum(s in r["new"] for r in good), len(good)) for s in (AGREED, USED)}
            found[name]["unknown_targets"] = sorted({u["target"].rpartition(".")[0] for r in good for u in r["new"].get(USED, {}).get("rows", [])
                                                     if u["capability"] == UNKNOWN})[:40]
    for name, key in (("markdown", None), ("java-changes", "with_field")):
        path = OUT / f"{name}.json"
        if path.is_file():
            good = [r[key] if key else r for r in json.loads(path.read_text()) if (key in r if key else "raises" in r)]
            found[name] = {s: share(sum(r["raises"][s] for r in good), len(good)) for s in (AGREED, USED)}
            found[name]["unknown_targets"] = sorted({u["target"] if name == "markdown" else u["target"].rpartition(".")[0]
                                                     for r in good for u in r["undeclared"].get(USED, []) if u["capability"] == UNKNOWN})[:40]
    return found


def main(argv: list[str]) -> int:
    if argv[:1] == ["java"] and len(argv) == 2 and argv[1] in plan.HISTORIES:
        java_history(argv[1])
    elif argv == ["changes"]:
        java_changes()
    elif argv == ["markdown"]:
        markdown()
    elif argv == ["summary"]:
        print(json.dumps(summary(), indent=1))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
