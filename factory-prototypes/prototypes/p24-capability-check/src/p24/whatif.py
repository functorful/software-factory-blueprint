"""WHAT-IFS AND RECOUNTS, run after the results were known (0277). A signed what-if, and not a result of P24.

    python -m p24.whatif java commons-cli|jsoup      a history again in a cell, with a table in which an untagged name raises
    python -m p24.whatif changes                     the builder's 20 Java changes again: every origin kept, with and without that table
    python -m p24.whatif markdown                    the Python history again, on this machine
    python -m p24.whatif full jsoup                  the commits the frozen check raised, again with every use kept (no cut at 20)
    python -m p24.whatif summary

The frozen check is not changed and its scores stay as they are. The Java part runs from a copy of `p24check` with the
additions below laid over `java.py`; the Python part adds rows for imports outside a short list. The tables are rough and
were written knowing the scored results.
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
            "java/nio/file/NoSuchFileException", "java/nio/file/InvalidPathException", "java/nio/file/StandardOpenOption",
            "java/nio/file/LinkOption", "java/nio/file/StandardCopyOption", "java/nio/file/OpenOption", "java/nio/file/CopyOption", "javax/annotation/", "org/jspecify/")
BY_NAME = {"java/io/PrintWriter": ("Ljava/lang/String;", "Ljava/io/File;"), "java/io/PrintStream": ("Ljava/lang/String;", "Ljava/io/File;"),
           "java/util/Formatter": ("Ljava/lang/String;", "Ljava/io/File;"), "java/util/Scanner": ("Ljava/io/File;", "Ljava/nio/file/Path;")}
URL_OPENS = ("openConnection", "openStream", "getContent")
_built = capability


def capability(owner, member, descriptor=""):
    if not owner or owner.startswith("["):
        return ""  # an array type, or a reference the parser gave no owner for: not a name that can be tagged
    if owner == "java/net/URL":
        return NETWORK if member in URL_OPENS else ""
    if member == "<init>" and owner in BY_NAME:
        return FILES if any(kind in descriptor.partition(")")[0] for kind in BY_NAME[owner]) else ""
    found = _built(owner, member)
    if found:
        return found
    if (owner, member) in TABLE or (owner, ANY) in TABLE or any(owner.startswith(prefix[0]) for prefix in PREFIXES):
        return ""  # tagged as harmless by the built table
    if owner.startswith(HARMLESS):
        return ""
    return FILES if owner.startswith("java/nio/file/") else UNKNOWN  # the rest of the package reads or walks the disk
'''
CALL_BUILT, CALL_WHATIF = "found = capability(owner, name)", "found = capability(owner, name, descriptor)"

PYTHON_HARMLESS = frozenset({
    "__future__", "abc", "collections", "contextlib", "copy", "dataclasses", "enum", "functools", "html", "itertools", "math", "operator",
    "re", "string", "textwrap", "typing", "unicodedata", "warnings", "xml", "markdown", "datetime", "time", "types", "numbers", "keyword"})


# The frozen check keeps one origin for a followed use, whichever comes first out of a set, so a verdict with the spec's field
# can differ between runs. The copy keeps every origin (`from_all`).
ONE_ORIGIN = 'reached.setdefault((row["capability"], row["target"]), (line, row["file"]))'
ALL_ORIGINS = 'reached.setdefault((row["capability"], row["target"]), (line, set()))[1].add(row["file"])'
ONE_FROM = '"followed": True, "from": origin}'
ALL_FROM = '"followed": True, "from": sorted(origin)[0], "from_all": sorted(origin)}'


def check_copy(unknown: bool = True) -> Path:
    """A copy of the check that keeps every origin, and with `unknown` also raises untagged names."""
    folder = Path(tempfile.mkdtemp(prefix="whatif-", dir=STATE)) / javacell.CHECK.name
    shutil.copytree(javacell.CHECK, folder, ignore=shutil.ignore_patterns("__pycache__"))
    text = (folder / "java.py").read_text()
    if any(old not in text for old in (CALL_BUILT, ONE_ORIGIN, ONE_FROM)):
        raise SystemExit("java.py no longer has the lines the what-if replaces")
    text = text.replace(ONE_ORIGIN, ALL_ORIGINS).replace(ONE_FROM, ALL_FROM)
    (folder / "java.py").write_text(text.replace(CALL_BUILT, CALL_WHATIF) + JAVA_ADDITION if unknown else text)
    return folder


def declared_all(row: dict, entries: list[dict]) -> bool:
    """As `compare.declared`, but a followed use needs every place it reaches declared, not one of them."""
    if row["capability"] in (compare.NOT_READ, UNKNOWN):
        return False

    def covered(place: str) -> bool:
        return any(e["capability"] == row["capability"] and (place == e["component"].rstrip("/") or place.startswith(e["component"].rstrip("/") + "/"))
                   for e in entries)
    return covered(row["file"]) or bool(row.get("from_all")) and all(covered(place) for place in row["from_all"])


def verdicts(before: dict, after: dict, entries: list[dict], code: tuple[list[dict], list[dict]]) -> dict:
    new = code[1] + score.file_rows(before, after)
    out = {}
    for setting in compare.SETTINGS:
        rows = compare.new_uses(code[0], new, setting, builder.MODULES)
        out[setting.name] = [row for row in rows if not declared_all(row, entries)]
    return {"raises": {name: bool(rows) for name, rows in out.items()}, "undeclared": {name: rows[:40] for name, rows in out.items() if rows}}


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
    """The 20 changes with the field: every origin kept (`origins`), and with untagged names raising as well (`unknown`)."""
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    from p2 import repos
    OUT.mkdir(parents=True, exist_ok=True)
    runtime = AppleContainerRuntime()
    image, _ = javacell.ensure_image(runtime)
    kept, base, rows = javacell.CHECK, javacell.product(), []
    copies = {"origins": check_copy(unknown=False), "unknown": check_copy(unknown=True)}
    try:
        for folder in sorted(builder.CHANGES.iterdir()):
            row = json.loads((folder / "row.json").read_text())
            spec = specs.load(row["spec"])
            tree = repos.patched(base, [(folder / "patch.diff").read_bytes()])
            entries = [{"capability": e.capability, "component": e.component} for e in spec.capabilities]
            out = {"try": folder.name}
            for variant, copy in copies.items():
                javacell.CHECK = copy
                facts = javacell.run(runtime, image, {"do": "facts", "modules": list(builder.MODULES)}, {"before": base, "after": tree}, timeout_s=1800)
                out[variant] = {"error": facts.error} if facts.error else \
                    verdicts(base, tree, entries, (facts.result["before"]["rows"], facts.result["after"]["rows"]))
            rows.append(out)
            print(folder.name, {v: (out[v].get("raises", {}).get(AGREED), out[v].get("raises", {}).get(USED)) for v in copies}, flush=True)
    finally:
        javacell.CHECK = kept
        for copy in copies.values():
            shutil.rmtree(copy.parent, ignore_errors=True)
    (OUT / "java-changes.json").write_text(json.dumps(rows))


URL_OPENS = ("openConnection", "openStream", "getContent")


def full_lists(name: str) -> None:
    """The commits the frozen check raised, judged again by the frozen check with every new use kept."""
    raised = {r["commit"] for r in json.loads((histories.RESULTS / f"{name}.json").read_text())["commits"]
              if r["before"] and r["after"] and r["new"]}
    cell = Path(tempfile.mkdtemp(prefix="whatif-", dir=STATE)) / javacell.CELL.name
    shutil.copytree(javacell.CELL, cell)
    text = (cell / "job.py").read_text()
    if "ROWS_KEPT = 20" not in text:
        raise SystemExit("job.py no longer has the line the recount replaces")
    (cell / "job.py").write_text(text.replace("ROWS_KEPT = 20", "ROWS_KEPT = 100000"))
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    image = javacell.ensure_image(AppleContainerRuntime())  # the image of the frozen cell folder, before the folder is swapped
    kept = javacell.CELL, histories.RESULTS, histories.commits, javacell.ensure_image
    (OUT / "full").mkdir(parents=True, exist_ok=True)
    javacell.CELL, histories.RESULTS, javacell.ensure_image = cell, OUT / "full", lambda runtime: image
    histories.commits = lambda history, scored=True: [c for c in kept[2](history, scored) if c["commit"] in raised]
    try:
        print(json.dumps(histories.compile_all(name)))
    finally:
        shutil.rmtree(cell.parent, ignore_errors=True)
        javacell.CELL, histories.RESULTS, histories.commits, javacell.ensure_image = kept


def url_as_text(name: str) -> dict:
    """Over the full lists: raised commits in which every new use only handles a java.net.URL as text."""
    def text_only(use: dict) -> bool:
        return use["target"].startswith("java.net.URL.") and not any(word in use["target"] for word in URL_OPENS)
    rows = json.loads((OUT / "full" / f"{name}.json").read_text())["commits"]
    found = {}
    for setting in (AGREED, USED):
        raised = [r["new"][setting] for r in rows if r["before"] and r["after"] and setting in r.get("new", {})]
        found[setting] = {"raised": len(raised), "only_an_address_as_text": sum(all(map(text_only, new["rows"])) for new in raised),
                          "lists_cut": sum(new["count"] > len(new["rows"]) for new in raised)}
    return found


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
    path = OUT / "markdown.json"
    if path.is_file():
        good = [r for r in json.loads(path.read_text()) if "raises" in r]
        found["markdown"] = {s: share(sum(r["raises"][s] for r in good), len(good)) for s in (AGREED, USED)}
        found["markdown"]["unknown_targets"] = sorted({u["target"] for r in good for u in r["undeclared"].get(USED, []) if u["capability"] == UNKNOWN})
    path = OUT / "java-changes.json"
    if path.is_file():
        rows = json.loads(path.read_text())
        for variant in ("origins", "unknown"):
            good = [r[variant] for r in rows if "raises" in r.get(variant, {})]
            found[f"java-changes-with-field-{variant}"] = {s: share(sum(r["raises"][s] for r in good), len(good)) for s in (AGREED, USED)}
            found[f"java-changes-with-field-{variant}"]["raised"] = {
                r["try"]: sorted({f"{u['capability']}: {u['target'].rpartition('.')[0] if u['capability'] == UNKNOWN else u['target']}"
                                  for u in r[variant]["undeclared"].get(USED, [])})[:8]
                for r in rows if r.get(variant, {}).get("raises", {}).get(USED)}
    if (OUT / "full" / "jsoup.json").is_file():
        found["jsoup-full-lists-frozen-check"] = url_as_text("jsoup")
    return found


def main(argv: list[str]) -> int:
    if argv[:1] == ["java"] and len(argv) == 2 and argv[1] in plan.HISTORIES:
        java_history(argv[1])
    elif argv[:1] == ["full"] and len(argv) == 2 and argv[1] in plan.HISTORIES:
        full_lists(argv[1])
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
