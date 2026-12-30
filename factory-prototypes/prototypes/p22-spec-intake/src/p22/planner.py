"""Plans for P2's eight specs: a planner's against the fixed patterns' (record 0210). Nothing is built."""

from __future__ import annotations

import json
from functools import cache

from p18 import canonical
from p22 import schema
from p22.broken import p2_specs
from p22.calls import T3, Meter, Models
from p22.state import ROOT

PLAN = "plan"
PRICES = ROOT / "docs" / "measurements" / "p2-end-to-end" / "20261224T142616Z-m3.json"
STARTING_MODEL = "T2"
# Component -> where its tests, its code and its page are. What the script's own plan may touch has to be inside.
MAPS = {
    "markdown": {
        "abbr": ["markdown/extensions/abbr.py", "tests/**"], "tables": ["markdown/extensions/**", "tests/**"], "toc": ["markdown/extensions/toc.py", "tests/**"],
        "attr-list": ["markdown/extensions/attr_list.py", "tests/**"], "options": ["markdown/**", "tests/**"], "preview": ["markdown/preview.py", "tests/**"],
        "guide": ["docs/**"]},
    "notes": {"front-matter": ["src/front.ts", "tests/**"], "slugs": ["src/**", "tests/**"], "guide": ["docs/**"]},
}
TESTS_TYPES, BUILD_TYPES = ("test-writer", "characterisation"), ("feature", "refactor")
WRONG_SPEC, WRONG_BASE, NO_TESTS, NO_BUILD, LOOP, UNKNOWN_NEED = "wrong-spec", "wrong-base", "clause-without-test-task", "clause-without-build-task", "loop", "unknown-need"
OUTSIDE, BUILD_TOUCHES_TESTS, UNKNOWN_COMPONENT, REQUEST, FORM = "path-outside-component", "build-may-touch-tests", "unknown-component", "unknown-request", "form"
BUILD_BEFORE_TESTS, UNKNOWN_CLAUSE = "build-does-not-wait-for-tests", "unknown-clause"
SYSTEM = """You plan the work for an approved specification. Agents do the tasks one by one, each in a fresh workspace, and each sees only the specification and its own task.

Task types: interface (declares names and arguments that tests need, no behaviour), test-writer (tests for clauses, before the code), characterisation (tests that hold today's behaviour, before a refactor), feature (code that makes the tests pass), refactor (same behaviour, other structure), docs (pages for users).

Rules:
- Every clause is in one task that writes tests and one that builds. At most three clauses in a task. A refactor without clauses gets a characterisation, then a refactor.
- A task that builds names the task its tests come from in `tests_from`, and needs it. It may not touch tests.
- `allowed` holds the narrowest paths that do the job, inside the paths of the task's component. A new file is named in full.
- As few tasks as the work needs. A page for users only if users see the change and a page exists or belongs there.
- `needs` has no loop. `later` is empty unless a part cannot be planned yet. Leave `requests` out."""


def files_of(product: str) -> list[str]:
    from p2 import repos

    names = sorted(repos.repository(repos.MARKDOWN if product == "markdown" else repos.NOTES).files)
    return [n for n in names if not n.startswith(("docs/reference/", "docs/change_log/", "Markdown.egg-info/", "tests/basic/", "tests/misc/", "tests/extensions/"))]


def base_of(product: str) -> str:
    from p2 import repos

    return repos.repository(repos.MARKDOWN if product == "markdown" else repos.NOTES).sha256


def _wanted() -> dict:
    """The schema of a plan for the provider: it takes no patterns, lengths or counts."""
    def simple(node: object) -> object:
        if isinstance(node, dict):
            kept = {k: simple(v) for k, v in node.items() if k in ("type", "properties", "required", "additionalProperties", "items", "enum")}
            if "const" in node:
                kept |= {"type": "string", "enum": [node["const"]]}
            if "enum" in node:
                kept["type"] = "string"
            return kept
        return [simple(v) for v in node] if isinstance(node, list) else node

    whole = schema.load(schema.PLAN)
    found = simple(whole)
    found["properties"] = {name: simple(part) for name, part in whole["properties"].items()}
    found["properties"]["tasks"]["items"]["properties"] = {n: simple(p) for n, p in whole["properties"]["tasks"]["items"]["properties"].items()}
    return found


def plan(models: Models, meter: Meter, name: str) -> dict:
    spec = p2_specs()[name]["spec"]
    product = spec["product"]
    content = (f"The specification (sha256 {canonical.digest(spec)}):\n{json.dumps(spec, ensure_ascii=False)}\n\nBase: {base_of(product)}\n\n"
               f"Components and their paths:\n{json.dumps(MAPS[product], indent=1)}\n\nFiles:\n" + "\n".join(files_of(product)))
    return models.ask(meter, step=PLAN, unit=f"{PLAN}/{name}", model=T3, system=SYSTEM, content=content, schema=_wanted(), max_tokens=8000)


def by_pattern(name: str) -> dict:
    """The plan P2's fixed patterns made for the same spec, in the same form."""
    from p2 import specs as p2

    spec = p2_specs()[name]["spec"]
    ids = {f"C{n}": c["id"] for n, c in enumerate(spec["clauses"], 1)}
    components = [c for c in spec["components"]["touches"] if c != "guide"]
    tasks = [{"id": t.id, "type": t.type, "component": "guide" if t.type == "docs" else components[0], "allowed": list(t.allowed),
              "clauses": [ids[c] for c in t.clauses if c in ids and t.type != "docs" and t.type != "interface"], "needs": [n for n in t.needs if n.startswith(name)],
              "size": "S", "note": t.step, **({"tests_from": t.tests_from} if t.tests_from else {})} for t in p2.plan(p2.load(name))]
    return {"schema": "plan/1", "spec": {"id": name, "sha256": canonical.digest(spec)}, "version": 1, "base": base_of(spec["product"]), "tasks": tasks, "later": []}


def inside(path: str, patterns: list[str]) -> bool:
    return any(path == p or (p.endswith("/**") and (path.startswith(p[:-2]))) for p in patterns)


def check(found: dict, name: str) -> list[str]:
    """The design's checks on a plan. Codes with the task they are about."""
    spec = p2_specs()[name]["spec"]
    components, clauses = MAPS[spec["product"]], {c["id"] for c in spec["clauses"]}
    wrong = [f"{FORM}: {line}" for line in schema.errors(found, schema.load(schema.PLAN))]
    if wrong:
        return wrong
    if found["spec"] != {"id": name, "sha256": canonical.digest(spec)}:
        wrong.append(WRONG_SPEC)
    if found["base"] != base_of(spec["product"]):
        wrong.append(WRONG_BASE)
    tasks = {t["id"]: t for t in found["tasks"]}
    later = {c for m in found["later"] for c in m["clauses"]}
    for kinds, code in ((TESTS_TYPES, NO_TESTS), (BUILD_TYPES, NO_BUILD)):
        covered = {c for t in tasks.values() if t["type"] in kinds for c in t["clauses"]}
        wrong += [f"{code}: {c}" for c in sorted(clauses - covered - later)]
    for task in tasks.values():
        where = task["id"]
        wrong += [f"{UNKNOWN_CLAUSE}: {where}" for c in task["clauses"] if c not in clauses]
        wrong += [f"{UNKNOWN_NEED}: {where}" for n in task["needs"] if n not in tasks]
        wrong += [f"{REQUEST}: {where}"] if task.get("requests") else []
        if task["component"] not in components:
            wrong.append(f"{UNKNOWN_COMPONENT}: {where}")
        else:
            wrong += [f"{OUTSIDE}: {where} {p}" for p in task["allowed"] if not inside(p, components[task["component"]])]
        if task["type"] in BUILD_TYPES:
            wrong += [f"{BUILD_TOUCHES_TESTS}: {where}" for p in task["allowed"] if p == "**" or p.startswith("tests")]
            tests = {n for n, t in tasks.items() if t["type"] in TESTS_TYPES}
            if not tests & set(task["needs"]) or (task["type"] == "feature" and task.get("tests_from", "") not in tests & set(task["needs"])):
                wrong.append(f"{BUILD_BEFORE_TESTS}: {where}")
    if _loops(tasks):
        wrong.append(LOOP)
    return wrong


def _loops(tasks: dict[str, dict]) -> bool:
    done: set[str] = set()
    while len(done) < len(tasks):
        ready = {n for n, t in tasks.items() if n not in done and all(x in done or x not in tasks for x in t["needs"])}
        if not ready:
            return True
        done |= ready
    return False


@cache
def _prices() -> dict:
    return json.loads(PRICES.read_text())["metrics"]["by_type_size_tier"]


def price(found: dict, product: str) -> dict:
    """What P2 paid on the mean for tasks of these types on the starting model. Types P2 never ran are named."""
    repository = "markdown" if product == "markdown" else "fixture-notes"
    usd, unknown = 0.0, []
    for task in found["tasks"]:
        row = _prices().get(f"{task['type']}/{repository}/{STARTING_MODEL}", {})
        usd += row.get("usd_mean", 0.0)
        unknown += [] if row else [task["type"]]
    return {"usd": round(usd, 4), "types_without_a_price": sorted(set(unknown))}


def compared(name: str, found: dict, own_usd: float) -> dict:
    product = p2_specs()[name]["spec"]["product"]
    ours, theirs = by_pattern(name), found
    return {"task": name, "planner": {"refused_for": check(theirs, name), "tasks": [t["type"] for t in theirs.get("tasks", [])], **price(theirs, product), "own_usd": own_usd},
            "pattern": {"refused_for": check(ours, name), "tasks": [t["type"] for t in ours["tasks"]], **price(ours, product)}}
