"""The critic, the readers, and the two ways to compare answers (record 0206)."""

from __future__ import annotations

import itertools
import json
import re

from p22 import form
from p22.calls import SMALL, STRING, T2, T3, Meter, Models, many, obj

CRITIC, READER, COMPARE = "critic", "reader", "compare"
READERS = 3
MOST_NEW_CASES = 3
SILENT = "the spec does not say"
SAME, DIFFERENT = "same", "different"
LETTER, MODEL = "letter-for-letter", "small-model"
DISAGREE, AGAINST_EXAMPLE, UNSAID = "readers-disagree", "readers-against-example", "readers-find-nothing"
NEW = "new"

CRITIC_SYSTEM = """You review a specification before a person signs it. After that it is built and tested as it stands, by agents that see nothing else and cannot ask. Find what would make two careful builders build different things, or make them build what the person did not mean.

Ask about:
- a clause with two readings, or a word whose meaning the clause does not settle;
- a limit where it is not clear on which side the limit itself falls;
- an input to which two clauses apply with different results;
- an important case that no clause and no example settles;
- an example that says something else than its clause;
- a clause that contradicts an accepted clause of the product, unless the specification changes that clause.{rule}

Each question names one clause and the kind of case, and gives a certain input or situation in which the readings differ. Ask only what matters for the result. If a part is clear, say nothing about it; a specification without a flaw gets no questions. At most eight questions.

Then give up to three new cases: inputs that the clauses should settle and no example shows. Give the input only, never the result."""
EXACT_RULE = """
- an example that describes its result where it could quote it: ask for the exact form."""
READER_SYSTEM = """You read a specification and say what the program does in certain cases. You have only the specification. For each case, answer with the exact value the specification calls for: the exact text, number, element or name, as short as possible, and nothing else. If the specification does not settle the case, answer exactly: the spec does not say. Do not guess what would be usual or sensible.{code}"""
WITH_CODE = " You also get the code as it is before the change. It tells you what the program does today; the specification says what changes."
COMPARE_SYSTEM = """You compare pairs of answers to the same question about a program. For each pair, say "same" if both name the same result, and "different" if they do not. Another wording, quotes, backticks or a longer explanation do not make a result different. Another value, another text or another element does. "The spec does not say" is different from every result."""
CRITIC_SCHEMA = obj(questions=many(obj(clause=STRING, case={"type": "string", "enum": [form.NORMAL, *form.CASES]}, question=STRING)),
                    new_cases=many(obj(clause=STRING, case={"type": "string", "enum": [form.NORMAL, *form.CASES]}, given=STRING, when=STRING)))
READER_SCHEMA = obj(answers=many(obj(case=STRING, answer=STRING)))
COMPARE_SCHEMA = obj(pairs=many(obj(pair={"type": "integer"}, verdict={"type": "string", "enum": [SAME, DIFFERENT]})))


def shown(spec: dict, results: bool = True) -> str:
    """The parts of a spec that say what is built. Without `results`, no example shows what comes out."""
    clauses = []
    for clause in spec["clauses"]:
        kept = {k: clause[k] for k in ("id", "op", "text", "reason") if k in clause}
        if results:
            kept["examples"] = clause["examples"]
        if clause.get("not_applicable"):
            kept["does_not_apply"] = {n["case"]: n["reason"] for n in clause["not_applicable"]}
        clauses.append(kept)
    return json.dumps({"title": spec["title"], "goal": spec["goal"], "not_part_of_it": spec["non_goals"], "clauses": clauses}, ensure_ascii=False, indent=1)


def critic(models: Models, meter: Meter, spec: dict, accepted: dict[str, str], *, unit: str, exact_rule: bool = True) -> dict:
    listed = "\n".join(f"{name}: {text}" for name, text in accepted.items())
    data = models.ask(meter, step=CRITIC, unit=unit, model=T3, system=CRITIC_SYSTEM.format(rule=EXACT_RULE if exact_rule else ""), max_tokens=8000,
                      content=f"Accepted clauses of the product:\n{listed}\n\nThe specification:\n{shown(spec)}", schema=CRITIC_SCHEMA)
    return {"questions": data["questions"], "new_cases": data["new_cases"][:MOST_NEW_CASES]}


# -- readers ----------------------------------------------------------------------------------------------------------


def cases_of(spec: dict, new_cases: list[dict]) -> list[dict]:
    """Every case the readers answer: the examples, and the critic's new cases, which have no result."""
    found = [{"id": f"{c['id']}.{e['id']}", "clause": c["id"], "case": e["case"], "given": e["given"], "when": e["when"], "then": e["then"]}
             for c in spec["clauses"] for e in c["examples"]]
    return found + [{"id": f"{NEW}.{n}", "clause": c["clause"], "case": c["case"], "given": c["given"], "when": c["when"], "then": ""}
                    for n, c in enumerate(new_cases, 1)]


def read(models: Models, meter: Meter, spec: dict, new_cases: list[dict], *, unit: str, code: str = "") -> list[dict]:
    """The cases with three independent answers each."""
    cases = cases_of(spec, new_cases)
    listed = "\n".join(f"{c['id']}: given {c['given']}; when {c['when']}" for c in cases)
    content = (f"The code before the change:\n{code}\n\n" if code else "") + f"The specification:\n{shown(spec, results=False)}\n\nThe cases:\n{listed}"
    for reader in range(READERS):
        data = models.ask(meter, step=READER, unit=f"{unit}/{reader + 1}", model=T2, system=READER_SYSTEM.format(code=WITH_CODE if code else ""),
                          content=content, schema=READER_SCHEMA, max_tokens=8000)
        answers = {a["case"]: a["answer"] for a in data["answers"]}
        for case in cases:
            case.setdefault("answers", []).append(answers.get(case["id"], SILENT))
    return cases


def plain(text: str) -> str:
    """An answer without what does not change it: white space at the ends, one pair of quotes, a last full stop."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > 1 and not text.endswith("..") and text.endswith("."):
        text = text[:-1]
    if len(text) > 1 and text[0] == text[-1] and text[0] in "`'\"" and text[0] not in text[1:-1]:
        text = text[1:-1]
    if len(text) > 1 and not text.endswith("..") and text.endswith("."):
        text = text[:-1]
    return text


def silent(text: str) -> bool:
    return SILENT in text.lower()


def compare(models: Models, meter: Meter, cases: list[dict], *, unit: str) -> dict[str, dict[tuple[str, str], bool]]:
    """Whether two answers are the same, both ways, for every pair that a case needs."""
    pairs: list[tuple[dict, str, str]] = []
    for case in cases:
        values = dict.fromkeys([*case["answers"], *([case["then"]] if case["then"] else [])])
        pairs += [(case, a, b) for a, b in itertools.combinations(values, 2)]
    letters = {(a, b): plain(a) == plain(b) for _, a, b in pairs}
    # What a script can settle is not sent: equal letters, and "does not say" against a value.
    model = {(a, b): silent(a) and silent(b) for _, a, b in pairs if silent(a) or silent(b)} | {pair: True for pair, same in letters.items() if same}
    asked = [(case, a, b) for case, a, b in pairs if (a, b) not in model]
    if asked:
        listed = "\n".join(f"{n}. question: given {c['given']}; when {c['when']}\n   A: {a}\n   B: {b}" for n, (c, a, b) in enumerate(asked, 1))
        data = models.ask(meter, step=COMPARE, unit=unit, model=SMALL, system=COMPARE_SYSTEM, content=listed, schema=COMPARE_SCHEMA, max_tokens=12000)
        verdicts = {p["pair"]: p["verdict"] == SAME for p in data["pairs"]}
        model |= {(a, b): verdicts.get(n, False) for n, (_, a, b) in enumerate(asked, 1)}
    return {LETTER: letters, MODEL: model}


def flags(cases: list[dict], same: dict[tuple[str, str], bool]) -> list[dict]:
    """What the readers' answers say about each case. A flag is a question to the person."""
    def equal(a: str, b: str) -> bool:
        return a == b or same.get((a, b), same.get((b, a), False))

    found = []
    for case in cases:
        answers, kinds = case["answers"], []
        if any(not equal(a, b) for a, b in itertools.combinations(answers, 2)):
            kinds.append(DISAGREE)
        if sum(silent(a) for a in answers) * 2 > len(answers):
            kinds.append(UNSAID)
        if case["then"] and sum(not silent(a) and not equal(a, case["then"]) for a in answers) * 2 > len(answers):
            kinds.append(AGAINST_EXAMPLE)
        if kinds:
            found.append({"id": case["id"], "clause": case["clause"], "case": case["case"], "kinds": kinds,
                          "question": f"Given {case['given']}, when {case['when']}: what is the exact result?"})
    return found


def readers(models: Models, meter: Meter, spec: dict, new_cases: list[dict], *, unit: str, code: str = "") -> dict:
    cases = read(models, meter, spec, new_cases, unit=unit, code=code)
    same = compare(models, meter, cases, unit=unit)
    return {"cases": cases, "flags": {way: flags(cases, table) for way, table in same.items()}}


def as_questions(found: list[dict]) -> list[str]:
    return [f"{q['clause']}, {q['case']}: {q['question']}" for q in found]


def flag_questions(found: list[dict], cases: list[dict]) -> list[str]:
    """The readers' flags as questions for the chat, with what the readers answered."""
    by_id = {c["id"]: c for c in cases}
    return [f"{f['clause']}, {f['case']}: {f['question']} Three readers of the specification answered: {' | '.join(by_id[f['id']]['answers'])}."
            + (f" The example says: {by_id[f['id']]['then']}" if by_id[f["id"]]["then"] else "") for f in found]
