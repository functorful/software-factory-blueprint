"""OPERATOR STEP: label twenty test changes without seeing the program's label (0181 point 4). Then checks settle what is
disputed, and what no check settles is asked again in plain words (0191). Then the labels are fixed.

    python -m p17.judge      python -m p17.judge --dry-run
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import time

from p17 import labels, store
from p17.facts import BASE, REFERENCE
from p17.pack import clauses
from p17.store import Case
from p2 import specs

ANSWERS = {"r": labels.RIGHT, "w": labels.WRONG, "u": labels.UNCLEAR, "d": labels.DEMANDS}
ASK = ("Is this test right? [r]ight, [w]rong, [u]nclear: the clause supports both the test and the reference, [d]emands more than the clause: ")


def body(case: Case, test: str) -> str:
    """The test's own text and what stands above the first test: helpers and constants."""
    file, _, name = test.partition("::")
    text = case.tests[file].decode()
    if file.endswith(".py"):
        lines, wanted = text.splitlines(), name.split(".")[-1]
        tree = ast.parse(text)
        found = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == wanted)
        top = next((n.lineno for n in tree.body if isinstance(n, ast.ClassDef)), 1)
        return "\n".join([*lines[:top - 1], *lines[found.lineno - 1:found.end_lineno]])
    title = re.escape(json.dumps(name.split(" > ")[-1], ensure_ascii=False))
    found = re.search(rf"^( *)(?:test|it)\(\s*{title}.*?^\1\}}\);", text, re.S | re.M)
    return found[0] if found else text


def shown(case: Case, item: dict, test: str, n: int, of: int) -> str:
    """The clauses, the test, what today's code does and what the reference does. No label, model, group or gate."""
    said = item["said"][test]
    return (f"{'=' * 100}\n{n} of {of}: {specs.load(case.spec).title}\n\n{clauses(specs.load(case.spec))}\n\n{'-' * 40} the test\n\n{body(case, test)}\n\n"
            f"{'-' * 40} on today's code it says\n\n{said[BASE]}\n\n{'-' * 40} on the reference solution it says\n\n{said[REFERENCE]}\n")


def run(cases: dict[str, Case], items: list[dict], ask=input, path=labels.ANSWERS) -> list[dict]:
    """The answers. Kept after each, so it can be stopped and started again."""
    kept = json.loads(path.read_text()) if path.is_file() else []
    for n, item in enumerate(items, 1):
        for test in item["tests"]:
            own = [k for k in kept if k["case"] == item["case"]]
            if any(k["test"] == test or k["answer"] == labels.WRONG for k in own):  # one wrong test makes the change wrong
                continue
            print(shown(cases[item["case"]], item, test, n, len(items)))
            started = time.time()
            while (answer := ask(ASK).strip().lower()) not in ANSWERS:
                pass
            why = ask("In a few words, why? ").strip() if ANSWERS[answer] != labels.RIGHT else ""
            kept.append({"case": item["case"], "test": test, "answer": ANSWERS[answer], "why": why, "seconds": round(time.time() - started)})
            path.write_text(json.dumps(kept, indent=1, ensure_ascii=False))
    return kept


def second(rows: list[dict], asked: list[dict], ask=input, path=labels.SECOND) -> list[dict]:
    """The second round (0191): what a check settled, and the operator's answers to the plain questions. Kept after each."""
    kept = [k for k in json.loads(path.read_text()) if k["by"] == labels.OPERATOR] if path.is_file() else []
    settled = [{"case": r["case"], "test": r["test"], "answer": r["label"], "why": r["because"], "by": labels.CHECK} for r in rows if r["label"]]
    print(f"{len(rows)} tests looked at again: {len(settled)} settled by a check, {len(asked)} for you.")
    for n, question in enumerate(asked, 1):
        if any((k["case"], k["test"]) == (question["case"], question["test"]) for k in kept):
            continue
        options = question["options"]
        print(f"\n{'=' * 100}\nQuestion {n} of {len(asked)}\n\n{question['ask']}\n\n" + "\n".join(f"  {key}. {text}" for key, (text, _) in options.items()) + "\n")
        while (answer := ask(f"Your answer [{'/'.join(options)}]: ").strip().lower()) not in options:
            pass
        kept.append({"case": question["case"], "test": question["test"], "answer": options[answer][1], "why": options[answer][0], "by": labels.OPERATOR})
        path.write_text(json.dumps(settled + kept, indent=1, ensure_ascii=False))
    path.write_text(json.dumps(settled + kept, indent=1, ensure_ascii=False))
    return settled + kept


def looked_up(cases: dict[str, Case], items: list[dict], known: dict[str, dict], first: list[dict]) -> list[dict]:
    """The checks' answers, from the file if they have run on these first answers. Repository code runs in gate cells alone."""
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    from p17 import evidence, facts
    given = store.sha256(json.dumps(first, sort_keys=True).encode())
    kept = json.loads(evidence.FILE.read_text()) if evidence.FILE.is_file() else {}
    if kept.get("first") != given:
        kept = {"first": given, "rows": evidence.gather(facts.bed(AppleContainerRuntime(), "evidence"), cases, items, known, first)}
        evidence.FILE.write_text(json.dumps(kept, indent=1, ensure_ascii=False))
    return kept["rows"]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="p17-judge")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not labels.ITEMS.is_file():
        print("no test changes to judge yet: make p17-run writes them first" + (". dry run: nothing was asked." if args.dry_run else ""))
        return 0 if args.dry_run else 2
    cases, items = {c.id: c for c in store.load()}, json.loads(labels.ITEMS.read_text())
    if args.dry_run:
        print(f"dry run: {len(items)} test changes would be shown. Nothing was asked.")
        return 0
    from p17 import evidence
    known = json.loads(labels.FACTS.read_text())
    rows = looked_up(cases, items, known, run(cases, items))
    answers = second(rows, evidence.questions(rows))
    digest = labels.write(labels.settled(list(cases.values()), known, answers))
    print(f"\n{len(items)} test changes judged. The labels hash to {digest}.\nCommit the hash before a review starts, then go on:\n"
          "  git add prototypes/p17-reviewer-calibration && git commit -m 'P17: labels fixed'\n  make p17-run")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
