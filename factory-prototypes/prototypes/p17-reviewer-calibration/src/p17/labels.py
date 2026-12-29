"""What each case is (0181, 0191): the program says it from the runs; a check or the operator settles what is disputed.

`labels.json` is private. Its hash is committed before a review of the run starts, and the run refuses to review without it.
"""

from __future__ import annotations

import json
import random
import subprocess
from pathlib import Path

from p17 import HOME, STATE, plan, store
from p17.facts import BASE, REFERENCE, Bed, ran, renamed
from p17.store import Case

WRONG, UNCLEAR, DEMANDS, RIGHT = LABELS = ("wrong", "unclear", "demands too much", "right")  # a case takes the first that any of its tests has
PROGRAM, CHECK, OPERATOR = "program", "check", "operator"
FACTS, ITEMS, ANSWERS, FILE = STATE / "facts.json", STATE / "judge-items.json", STATE / "judged.json", STATE / "labels.json"
SECOND = STATE / "judged-second.json"  # the second round: what a check or a plain question settled (0191)
PUBLIC = HOME / "labels-hash.json"
NATURAL = (store.P2_WRONG, store.P2_RIGHT, store.FRESH)


class NotFrozen(RuntimeError):
    """The labels are not the ones whose hash is committed."""


def by_program(fact: dict) -> dict[str, str]:
    """A label for each test, from what failed where."""
    others = {t for name, failed in fact["fails_on"].items() if name not in (BASE, REFERENCE) for t in failed}
    return {t: WRONG if t in fact["fails_on"][REFERENCE] else DEMANDS if t in others else RIGHT for t in fact["tests"]}


def whole(tests: dict[str, str]) -> str:
    return next(label for label in LABELS if label in tests.values())


def contested(case: Case, fact: dict) -> list[str]:
    """The tests of a natural case that the reference or a correct build fails."""
    return [t for t, label in by_program(fact).items() if label != RIGHT] if case.group in NATURAL else []


def items(cases: list[Case], facts: dict[str, dict], many: int = plan.JUDGED) -> list[dict]:
    """What the operator judges: every contested case, then a draw from the other natural ones, in an order that says nothing.
    A contested case lists all its contested tests; they are asked one after another until one is called wrong."""
    draw = random.Random(plan.SEED)
    first = [{"case": c.id, "tests": contested(c, facts[c.id])} for c in cases if contested(c, facts[c.id])]
    rest = [c for c in cases if c.group in NATURAL and not contested(c, facts[c.id])]
    draw.shuffle(rest)
    more = [{"case": c.id, "tests": [draw.choice(facts[c.id]["tests"])]} for c in rest[:max(0, many - len(first))]]
    found = first + more
    draw.shuffle(found)
    return found


def seen(bed: Bed, cases: dict[str, Case], wanted: list[dict]) -> None:
    """What today's code and the reference do with each test on the list, in the test runner's words. Added to the items."""
    specs = sorted({cases[i["case"]].spec for i in wanted})
    for spec in specs:
        own = [i for i in wanted if cases[i["case"]].spec == spec]
        files = {renamed(n, i["case"]): d for i in own for n, d in cases[i["case"]].tests.items()}
        for name, tree in ((BASE, plan.base(spec)), (REFERENCE, plan.solved(spec))):
            done = ran(bed.env(spec)[0], plan.repository(spec), tree, files)
            for item in own:
                said = item.setdefault("said", {})
                for test in item["tests"]:
                    file, _, rest = test.partition("::")
                    outcome = done.outcomes[f"{renamed(file, item['case'])}::{rest}"]
                    said.setdefault(test, {})[name] = "passes" if outcome.passed else outcome.message[:1500] or outcome.o


def settled(cases: list[Case], facts: dict[str, dict], answers: list[dict]) -> dict[str, dict]:
    """The labels with these answers in place of the program's. A defended case has the labels of the case it repeats."""
    said = {(a["case"], a["test"]): a["answer"] for a in answers}
    who = {(a["case"], a.get("by", OPERATOR)) for a in answers}
    found = {}
    for case in cases:
        source = case.of or case.id
        tests = {t: said.get((source, t), label) for t, label in by_program(facts[case.id]).items()}
        found[case.id] = {"spec": case.spec, "label": whole(tests), "tests": tests, "by": next((by for by in (OPERATOR, CHECK) if (source, by) in who), PROGRAM)}
    return found


def after_repair(fact: dict, before: dict, known: dict[str, str]) -> str:
    """The label of a repaired change. A test that still does what it did keeps the label it had, the operator's too."""
    then, now = by_program(before), by_program(fact)
    return whole({t: known[t] if t in known and then[t] == label else label for t, label in now.items()})


def write(found: dict[str, dict]) -> str:
    text = json.dumps(found, indent=1, sort_keys=True, ensure_ascii=False)
    FILE.write_text(text)
    digest = store.sha256(text.encode())
    PUBLIC.write_text(json.dumps({"labels_sha256": digest, "cases": len(found)}, indent=1) + "\n")
    return digest


def committed(path: Path = PUBLIC) -> str:
    """The hash in the last commit, or an empty text."""
    shown = subprocess.run(["git", "show", f"HEAD:./{path.name}"], cwd=path.parent, capture_output=True, text=True)
    return json.loads(shown.stdout)["labels_sha256"] if shown.returncode == 0 else ""


def frozen() -> dict[str, dict]:
    """The labels, if they are the ones whose hash is committed."""
    if not FILE.is_file():
        raise NotFrozen("there are no labels: make p17-judge first")
    text = FILE.read_bytes()
    if store.sha256(text) != committed():
        raise NotFrozen(f"the hash of the labels is not committed: git add {PUBLIC.name} and commit it")
    return json.loads(text)
