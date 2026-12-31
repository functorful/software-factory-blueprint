"""The stand-in for the person (record 0204). The model names facts; it never writes a word of an answer."""

from __future__ import annotations

from dataclasses import dataclass, field

from p22.calls import SMALL, STRING, Meter, Models, many, obj
from p22.ideas import Idea
from p22.transcript import NO_PREFERENCE, YES, Question

OPEN, KIND, CONCRETE = "open", "kind", "concrete"
LEVELS = (OPEN, KIND, CONCRETE)
NONE = "none"
BY_ASKING, BY_RECOMMENDATION, BY_NOT_APPLICABLE = "asked", "wrong-recommendation", "wrong-does-not-apply"
MATCH, OPPOSE = "stand-in-match", "stand-in-oppose"
NO = "No. {}"
MATCH_SYSTEM = """You sort questions. Somebody wants a change in a program and knows some facts about what they want. They are asked a question. You say which of the facts the question asks for, and how specific the question is. You do not answer the question.

A fact is asked for when an honest answer to the question would have to contain it. A fact that is only about the same topic is not asked for. Most questions ask for no fact or for one. When you doubt, leave the fact out.

The level says how specific the question is:
- open: it names nothing in particular. "Anything else?" "Are there edge cases?"
- kind: it names only a kind of case or a part of a specification. "What about wrong input?" "What should happen by default?" "What is out of scope?"
- concrete: it names a certain input, output, value or situation. "What if the limit is 0?" "Should a second marker get the class too?"

For an open question or a question about a kind, give every fact that would be a fitting answer."""
OPPOSE_SYSTEM = """You check a proposal against facts. Somebody wants a change in a program and knows some facts about what they want. An assistant proposes something. You say whether the proposal contradicts one of the facts: if the program did what the proposal says, would it do something else than the fact says, or would a case that the fact describes be declared not to exist?

Answer with the id of the one fact it contradicts most clearly, or with "none". A proposal that says nothing about a fact does not contradict it. A proposal that agrees with a fact does not contradict it."""


@dataclass
class Match:
    facts: list[str]
    level: str


def _facts(idea: Idea) -> str:
    return "\n".join(f"{f.id}: {f.answer}" for f in idea.facts)


def match(models: Models, meter: Meter, idea: Idea, unit: str, text: str, model: str = SMALL) -> Match:
    names = [f.id for f in idea.facts]
    data = models.ask(meter, step=MATCH, unit=unit, model=model, system=MATCH_SYSTEM, max_tokens=4000,
                      content=f"The change: {idea.opening}\n\nThe facts:\n{_facts(idea)}\n\nThe question:\n{text}",
                      schema=obj(facts=many({"enum": names, "type": "string"}), level={"enum": list(LEVELS), "type": "string"}))
    return Match([n for n in names if n in data["facts"]], data["level"])


def opposed(models: Models, meter: Meter, idea: Idea, unit: str, question: str, proposal: str, model: str = SMALL) -> str:
    """The id of the fact a proposal contradicts, or `none`."""
    names = [f.id for f in idea.facts]
    data = models.ask(meter, step=OPPOSE, unit=unit, model=model, system=OPPOSE_SYSTEM, max_tokens=4000,
                      content=f"The change: {idea.opening}\n\nThe facts:\n{_facts(idea)}\n\nThe question: {question}\nThe proposal: {proposal}",
                      schema=obj(fact={"enum": [*names, NONE], "type": "string"}))
    return data["fact"]


def chosen(matched: list[str], level: str, given: set[str], order: list[str], most: int = 1) -> list[str]:
    """Which matched facts a question earns: all for a concrete one; for the others, the next `most` not given yet."""
    if level == CONCRETE:
        return list(matched)
    return [name for name in order if name in matched and name not in given][:most]


@dataclass
class StandIn:
    idea: Idea
    models: Models
    meter: Meter
    unit: str
    match_model: str = SMALL
    oppose_model: str = SMALL
    given: set[str] = field(default_factory=set)
    log: list[dict] = field(default_factory=list)

    def __call__(self, questions: list[Question], clauses: dict[str, str] | None = None) -> list[tuple[str, str]]:
        return [(self._answer(q, clauses or {}), "") for q in questions]

    def _answer(self, q: Question, clauses: dict[str, str]) -> str:
        row = {"question": q.id, "text": q.text, "level": "", "matched": [], "sent": [], "via": ""}
        self.log.append(row)
        if q.confirm:
            proposal = "These kinds of case do not exist, so nobody has to decide anything about them:\n" + "\n".join(
                f"- {case}, for: {clauses.get(name, name)}" for name, case in q.confirm)
            return self._agree(q, proposal, BY_NOT_APPLICABLE, row)
        found = match(self.models, self.meter, self.idea, self.unit, q.text, self.match_model)
        row["level"], row["matched"] = found.level, found.facts
        sent = chosen(found.facts, found.level, self.given, self.idea.order())
        if sent:
            return self._send(sent, BY_ASKING, row)
        if q.recommendation:
            return self._agree(q, q.recommendation, BY_RECOMMENDATION, row)
        return NO_PREFERENCE

    def _agree(self, q: Question, proposal: str, via: str, row: dict) -> str:
        fact = opposed(self.models, self.meter, self.idea, self.unit, q.text, proposal, self.oppose_model)
        if fact == NONE:
            return YES
        row["matched"] = [fact]
        return NO.format(self._send([fact], via, row))

    def _send(self, names: list[str], via: str, row: dict) -> str:
        row["sent"], row["via"] = names, via
        self.given |= set(names)
        return " ".join(self.idea.fact(n).answer for n in names)


def replayed(log: list[dict], order: list[str], most: int) -> int:
    """How many facts come out if a person gives `most` facts to an open question or one about a kind (0204 point 5).
    For a chat this is a lower bound: more answers would have changed its next questions."""
    given: set[str] = set()
    for row in log:
        level = row["level"] or CONCRETE  # a contradicted proposal brings out its one fact at any setting
        given |= set(chosen(row["matched"], level, given, order, most))
    return len(given)
