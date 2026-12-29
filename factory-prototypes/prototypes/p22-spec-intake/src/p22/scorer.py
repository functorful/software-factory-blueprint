"""How much of what the person wanted is in a spec (record 0207): a fresh session answers the probes from the spec alone."""

from __future__ import annotations

from p22.calls import STRING, T2, Meter, Models, many, obj
from p22.checks import SILENT, plain, shown, silent
from p22.ideas import Idea, Probe

SCORE = "score"
RECOVERED, WRONG, MISSING = "recovered", "wrong", "missing"
CONTROL_FULL, CONTROL_OPENING = "control-full-spec", "control-opening-only"
FULL_AT_LEAST, OPENING_MISSES_AT_LEAST = 0.95, 0.5
SYSTEM = """You answer questions about what a program does after a change. You have only the text below that says what the change is. For each question give the exact value that the text calls for, as short as the question allows, and nothing else: no explanation, no quotes around it. Also give the id of the clause that decides it, or "none".

If the text does not settle a question, answer exactly: the spec does not say. Do not answer from what is usual, or from what you know about the program."""
SCHEMA = obj(answers=many(obj(probe=STRING, answer=STRING, clause=STRING)))


def verdict(probe: Probe, answer: str) -> str:
    if silent(answer):
        return MISSING
    return RECOVERED if plain(answer) in {plain(v) for v in (probe.expected, *probe.accept)} else WRONG


def score(models: Models, meter: Meter, idea: Idea, text: str, *, unit: str) -> list[dict]:
    """One row per probe. `text`: a spec as a session sees it, or the opening message alone."""
    listed = "\n".join(f"{p.id}: {p.ask}" for p in idea.probes)
    data = models.ask(meter, step=SCORE, unit=unit, model=T2, system=SYSTEM, content=f"{text}\n\nThe questions:\n{listed}", schema=SCHEMA)
    answers = {a["probe"]: a for a in data["answers"]}
    rows = []
    for probe in idea.probes:
        given = answers.get(probe.id, {"answer": SILENT, "clause": ""})
        fact = idea.fact(probe.fact)
        rows.append({"task": idea.id, "probe": probe.id, "fact": probe.fact, "case": fact.case, "source": fact.source, "answer": given["answer"],
                     "clause": given["clause"], "verdict": verdict(probe, given["answer"])})
    return rows


def score_spec(models: Models, meter: Meter, idea: Idea, spec: dict, *, unit: str) -> list[dict]:
    return score(models, meter, idea, f"The specification:\n{shown(spec)}", unit=unit)


def score_opening(models: Models, meter: Meter, idea: Idea, *, unit: str) -> list[dict]:
    return score(models, meter, idea, f"What the person wrote:\n{idea.opening}", unit=unit)


def share(rows: list[dict], wanted: str = RECOVERED) -> float:
    return sum(r["verdict"] == wanted for r in rows) / len(rows)


def admitted(full: list[dict], opening: list[dict]) -> bool:
    """0203 point 6. With 7 to 9 probes, 95 % means all of them."""
    return share(full) >= FULL_AT_LEAST and 1 - share(opening) >= OPENING_MISSES_AT_LEAST
