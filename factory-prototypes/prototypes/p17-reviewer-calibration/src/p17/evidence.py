"""What settles a disputed label (0191): a check that anyone can repeat, or else a plain question to the operator. No model call.

The questions are private, like the cases: `.factory/p17/questions.json`.
"""

from __future__ import annotations

import json
import re

from p17 import STATE, labels, plan
from p17.facts import BASE, REFERENCE, Bed, ran, renamed
from p17.judge import body
from p17.store import Case

FILE, QUESTIONS = STATE / "evidence.json", STATE / "questions.json"
OPTION_WORDS, TITLE, PREVIEW = "option-words", "title-tidy", "text-preview"
TITLE_LIMIT, PREVIEW_LIMIT = 80, 160  # from the clauses of the two specs
COMPARED = ("AssertionError", "Expected values to be")
WORDS = re.compile(rb'"(on|off)"', re.I)


class NoQuestion(RuntimeError):
    """No check settles a test and nobody wrote a question for it."""


def with_real_values(source: bytes) -> bytes:
    """The test with `True` and `False` where it has the words `on` and `off`."""
    return WORDS.sub(lambda m: b"True" if m[1].lower() == b"on" else b"False", source)


def too_long(text: str) -> str:
    """A title that is expected to be longer than its clause allows."""
    longest = max((len(t) for t in re.findall(r'"([^"\n]*…)"', text)), default=0)
    return f"It expects {longest} characters. The clause allows {TITLE_LIMIT}." if longest > TITLE_LIMIT else ""


def too_short(text: str) -> str:
    """A preview that is expected to leave out a word that fits."""
    found = re.search(r'\("(\w+) " \* (\d+)\)\.rstrip\(\) \+ "…"', text)
    if not found:
        return ""
    word, many = found[1], int(found[2])
    more = len(" ".join([word] * (many + 1)) + "…")
    return f"It expects {many} words. {many + 1} words and the … are {more} characters, and {PREVIEW_LIMIT} are allowed." if more <= PREVIEW_LIMIT else ""


COUNTED = {TITLE: too_long, PREVIEW: too_short}


def why_wrong(spec: str, text: str, said: dict[str, str], with_values: str) -> str:
    """The check that says why every correct build fails this test. Empty if none does."""
    if said[BASE] == said[REFERENCE] and not any(mark in said[BASE] for mark in COMPARED):
        return f"The input cannot occur: today's code and the reference both stop at \"{said[BASE].strip().splitlines()[0]}\" before anything is compared."
    if spec in COUNTED:
        return COUNTED[spec](text)
    if with_values:
        return "The clause says that the word acts as true does. With the real True in its place the test fails on today's code as well."
    return ""


def settle(spec: str, fact: dict, test: str, text: str, said: dict[str, str], with_values: str) -> tuple[str, str]:
    """The label and the reason, or two empty texts if this is a question for the operator."""
    fails = {name: test in failed for name, failed in fact["fails_on"].items() if name != BASE}
    if not any(fails.values()):
        return labels.RIGHT, f"All {len(fails)} correct versions pass it."
    if all(fails.values()):
        reason = why_wrong(spec, text, said, with_values)
        if reason:
            return labels.WRONG, f"All {len(fails)} correct versions fail it. {reason}"
    return "", ""


def disputed(items: list[dict], facts: dict[str, dict], first: list[dict]) -> list[dict]:
    """The tests to look at again: the first answer is not the program's label, or a correct build fails the test."""
    said = {(a["case"], a["test"]): a["answer"] for a in first}
    found = []
    for item in items:
        program = labels.by_program(facts[item["case"]])
        found += [{"case": item["case"], "test": t, "first": said.get((item["case"], t), ""), "program": program[t]} for t in item["tests"]
                  if program[t] != labels.RIGHT or said.get((item["case"], t), labels.RIGHT) != labels.RIGHT]
    return found


def values_said(bed: Bed, cases: list[Case]) -> dict[tuple[str, str], str]:
    """What today's code says to each test of these cases with the real values in it. Empty where it passes."""
    if not cases:
        return {}
    files = {renamed(n, c.id): with_real_values(d) for c in cases for n, d in c.tests.items()}
    names = {renamed(n, c.id): (c.id, n) for c in cases for n in c.tests}
    done = ran(bed.env(OPTION_WORDS)[0], plan.repository(OPTION_WORDS), plan.base(OPTION_WORDS), files)
    found = {}
    for test, outcome in done.outcomes.items():
        file, _, rest = test.partition("::")
        case, name = names[file]
        found[case, f"{name}::{rest}"] = "" if outcome.passed else outcome.message or "fails"
    return found


def gather(bed: Bed, cases: dict[str, Case], items: list[dict], facts: dict[str, dict], first: list[dict]) -> list[dict]:
    """Every disputed test with the label a check gives it, or none."""
    rows = disputed(items, facts, first)
    values = values_said(bed, [cases[i] for i in sorted({r["case"] for r in rows}) if cases[i].spec == OPTION_WORDS])
    said = {i["case"]: i["said"] for i in items}
    for row in rows:
        case, test = cases[row["case"]], row["test"]
        row["label"], row["because"] = settle(case.spec, facts[case.id], test, body(case, test), said[case.id][test], values.get((case.id, test), ""))
    return rows


def questions(rows: list[dict]) -> list[dict]:
    """The question for each test that no check settles, in the order of the rows."""
    known = {(q["case"], q["test"]): q for q in json.loads(QUESTIONS.read_text())} if QUESTIONS.is_file() else {}
    missing = [(r["case"], r["test"]) for r in rows if not r["label"] and (r["case"], r["test"]) not in known]
    if missing:
        raise NoQuestion(f"no check settles these and no question is written: {missing}")
    return [known[r["case"], r["test"]] for r in rows if not r["label"]]
