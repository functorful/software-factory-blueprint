"""The draft and the typed operations on it (record 0202). The chat agent proposes; a script applies or refuses.

Every operation returns a line: `ok`, or a code and why. The script stores the turn, looks up how a question was answered,
and computes the hash of an accepted clause. The agent has no way to set any of these.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field

from p22 import form, ideas
from p22.ideas import Idea
from p22.transcript import Question, Transcript, Turn

OK = "ok"
CLOSED = "draft-is-closed"
UNKNOWN_OPERATION = "unknown-operation"
BAD_INPUT = "input-has-another-form"
UNKNOWN_CLAUSE = "no-such-clause-in-the-draft"
UNKNOWN_EXAMPLE = "no-such-example"
UNKNOWN_QUESTION = "no-such-question"
NOT_ANSWERED = "question-has-no-answer"
TOO_MANY_QUESTIONS = "at-most-three-questions"
NO_QUESTIONS = "no-question"
TOO_MANY_EXAMPLES = "at-most-eight-examples"
CASE_SHOWN = "case-has-an-example"
NOT_MARKED = "case-is-not-marked"
REASON_MISSING = "reason-missing"
ALREADY_ASKING = "one-ask-at-a-time"
MOST_QUESTIONS = 3
MOST_EXAMPLES = 8
LETTERS = "abcdefgh"
ACCEPTED_RECOMMENDATION, ANSWERED = "accepted-recommendation", "answered"
CLAUSE_ID = re.compile(r"[A-Z][A-Z0-9]{1,11}-[0-9]+\Z")

TEXT = {"type": "string"}


def _tool(name: str, description: str, required: dict, optional: dict | None = None) -> dict:
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": required | (optional or {}), "required": list(required), "additionalProperties": False}}


CLAUSE = {"type": "string", "description": "Clause id, such as TEXT-4"}
CASE = {"enum": list(form.CASES)}
SET_GOAL, SET_FRAME, PUT_CLAUSE, DROP_CLAUSE = "set_goal", "set_frame", "put_clause", "drop_clause"
REMOVE_ACCEPTED, ADD_EXAMPLE, DROP_EXAMPLE, NOT_APPLICABLE = "remove_accepted_clause", "add_example", "drop_example", "not_applicable"
RECORD_DECISION, OPEN_QUESTION, CLOSE_QUESTION, ASK, FINISH = "record_decision", "add_open_question", "close_open_question", "ask", "finish"
ORIGIN = {"how": {"enum": [form.SAID, form.PROPOSED, form.SOURCE], "description": "said: the person's own words carry this clause. proposed: you came up with it. source: a file you were given says it"},
          "turn": {"type": "string", "description": "For said: the turn, such as turn-2"},
          "quote": {"type": "string", "description": "For said: the person's words, copied letter for letter from that turn, at most 300 characters"},
          "source": {"type": "string", "description": "For source: its id, such as context-1"}}
_ORIGIN_OPTIONAL = {k: ORIGIN[k] for k in ("turn", "quote", "source")}
TOOLS = [
    _tool(SET_GOAL, "Set the goal: the problem today, the outcome wanted, and for whom.", {"problem": TEXT, "outcome": TEXT, "for": TEXT}),
    _tool(SET_FRAME, "Set the title, what is not part of the change, and whether something cannot be undone (then say what).",
          {"title": TEXT, "non_goals": {"type": "array", "items": TEXT}, "irreversible": {"type": "boolean"}}, {"irreversible_reason": TEXT}),
    _tool(PUT_CLAUSE, "Add a clause, or replace the one with this id. With the id of an accepted clause it changes that clause, and needs a reason. "
          "The text is one sentence with exactly one SHALL that starts with WHEN, WHILE, WHERE, IF ..., THEN, or the name of the part. At most 400 characters.",
          {"id": CLAUSE, "text": TEXT, "how": ORIGIN["how"]}, _ORIGIN_OPTIONAL | {"reason": TEXT, "verify": {"enum": ["example", "property", "judge"]}}),
    _tool(DROP_CLAUSE, "Take a clause out of the draft.", {"id": CLAUSE}),
    _tool(REMOVE_ACCEPTED, "Propose to remove an accepted clause of the product. Needs a reason.", {"id": CLAUSE, "reason": TEXT, "how": ORIGIN["how"]}, _ORIGIN_OPTIONAL),
    _tool(ADD_EXAMPLE, "Add an example to a clause. `then` quotes the exact result. Each part has at most 400 characters.",
          {"clause": CLAUSE, "case": {"enum": [form.NORMAL, *form.CASES]}, "given": TEXT, "when": TEXT, "then": TEXT}),
    _tool(DROP_EXAMPLE, "Take an example out of a clause.", {"clause": CLAUSE, "example": {"type": "string", "description": "Its letter"}}),
    _tool(NOT_APPLICABLE, "Note that a kind of case does not apply to a clause, and why. It counts only once the person has confirmed it: put it to them with `ask`.",
          {"clause": CLAUSE, "case": CASE, "reason": TEXT}),
    _tool(RECORD_DECISION, "Record what was decided in answer to one of your questions.", {"question": {"type": "string", "description": "Its id, such as q3"}, "decision": TEXT}),
    _tool(OPEN_QUESTION, "Note a question that nobody has answered yet, and the clauses it blocks.", {"question": TEXT, "blocks": {"type": "array", "items": CLAUSE}}),
    _tool(CLOSE_QUESTION, "Take an open question off the list.", {"number": {"type": "integer"}}),
    _tool(ASK, "Ask the person one to three questions. You get the answers as the result.",
          {"questions": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["text"], "properties": {
              "text": TEXT,
              "recommendation": {"type": "string", "description": "What you would do, if you recommend something. Leave it out if you do not"},
              "confirm": {"type": "array", "description": "Cases marked `does not apply` that you want the person to confirm with this question",
                          "items": {"type": "object", "additionalProperties": False, "required": ["clause", "case"], "properties": {"clause": CLAUSE, "case": CASE}}}}}}}),
    _tool(FINISH, "Say that the spec is complete.", {}),
]
WRITING = [t for t in TOOLS if t["name"] not in (ASK, FINISH)]


class Refused(Exception):
    def __init__(self, code: str, why: str = ""):
        super().__init__(f"refused: {code}{': ' + why if why else ''}")
        self.code = code


@dataclass
class Draft:
    idea: Idea
    transcript: Transcript
    title: str = ""
    goal: dict = field(default_factory=dict)
    non_goals: list[str] = field(default_factory=list)
    irreversible: str = ""
    clauses: list[dict] = field(default_factory=list)
    decisions: list[dict] = field(default_factory=list)
    open_questions: list[dict] = field(default_factory=list)
    closed: bool = False
    finished: bool = False
    waiting: list[Question] = field(default_factory=list)

    # -- reading ----------------------------------------------------------------------------------------------------

    def spec(self) -> dict:
        return copy.deepcopy(ideas.assemble(self.idea, title=self.title, kind="feature", goal=self.goal, clauses=self.clauses, non_goals=self.non_goals,
                                            irreversible=self.irreversible, decisions=self.decisions, open_questions=self.open_questions))

    def missing(self) -> list[form.Item]:
        return form.check(self.spec(), self.idea.accepted, self.transcript)

    def clause(self, name: str) -> dict:
        for clause in self.clauses:
            if clause["id"] == name:
                return clause
        raise Refused(UNKNOWN_CLAUSE, name)

    # -- the one way in ---------------------------------------------------------------------------------------------

    def apply(self, name: str, given: dict) -> str:
        """Apply one operation. Never raises on what an agent sends."""
        if self.closed:
            return str(Refused(CLOSED))
        tool = next((t for t in TOOLS if t["name"] == name), {})
        if not tool:
            return str(Refused(UNKNOWN_OPERATION, name))
        problem = _shape(given, tool["input_schema"])
        if problem:
            return str(Refused(BAD_INPUT, problem))
        try:
            return getattr(self, "_" + name)(given) or OK
        except Refused as refusal:
            return str(refusal)

    def answer(self, answers: list[tuple[str, str]]) -> Turn:
        """The person's answers to the waiting questions, each as (typed, pasted). One turn."""
        for question, (typed, pasted) in zip(self.waiting, answers, strict=True):
            question.answer, question.pasted = typed, pasted
        turn = self.transcript.add(self.waiting)
        self.waiting = []
        for name, case in turn.confirmed():
            for mark in next((c for c in self.clauses if c["id"] == name), {}).get("not_applicable", []):
                if mark["case"] == case:
                    mark["confirmed"] = turn.id
        return turn

    def close(self) -> None:
        self.closed = True

    # -- operations -------------------------------------------------------------------------------------------------

    def _now(self) -> str:
        return list(self.transcript.turns)[-1]

    def _origin(self, name: str, given: dict) -> dict:
        how = given["how"]
        found = {"how": how, "ref": given.get("turn", "") if how == form.SAID else given.get("source", "") if how == form.SOURCE else self._now()}
        if how == form.SAID:
            found["quote"] = given.get("quote", "")
        problems = form.origin({"id": name, "origin": found}, {s["id"] for s in self.idea.sources()}, self.transcript)
        if problems:
            raise Refused(problems[0].code, problems[0].text)
        return found

    def _set_goal(self, given: dict) -> None:
        self.goal = dict(given)

    def _set_frame(self, given: dict) -> None:
        if given["irreversible"] and not given.get("irreversible_reason"):
            raise Refused(REASON_MISSING, "say what cannot be undone")
        self.title, self.non_goals = given["title"], list(given["non_goals"])
        self.irreversible = given.get("irreversible_reason", "") if given["irreversible"] else ""

    def _put_clause(self, given: dict) -> None:
        name, accepted = given["id"], self.idea.accepted
        if not CLAUSE_ID.match(name):
            raise Refused(BAD_INPUT, "a clause id is capital letters, a dash and a number")
        origin = self._origin(name, given)
        if name in accepted and not given.get("reason"):
            raise Refused(REASON_MISSING, f"{name} is an accepted clause of the product; changing it needs a reason. For a new clause take another number")
        problems = form.sentence({"id": name, "text": given["text"]})
        if problems:
            raise Refused(problems[0].code, problems[0].text)
        old = next((c for c in self.clauses if c["id"] == name), {})
        clause = {"id": name, "op": form.CHANGE if name in accepted else form.ADD, "text": given["text"], "examples": old.get("examples", []),
                  "not_applicable": [], "verify": given.get("verify", "example"), "origin": origin}
        # Another sentence is another clause: what the person confirmed about the old one does not carry over.
        if old.get("text") == given["text"]:
            clause["not_applicable"] = old["not_applicable"]
        if name in accepted:
            clause["was"] = form.clause_hash(name, accepted[name])
        if given.get("reason"):
            clause["reason"] = given["reason"]
        self._replace(clause)

    def _replace(self, clause: dict) -> None:
        for index, old in enumerate(self.clauses):
            if old["id"] == clause["id"]:
                self.clauses[index] = clause
                return
        self.clauses.append(clause)

    def _drop_clause(self, given: dict) -> None:
        self.clauses.remove(self.clause(given["id"]))

    def _remove_accepted_clause(self, given: dict) -> None:
        name = given["id"]
        if name not in self.idea.accepted:
            raise Refused(form.ACCEPTED_UNKNOWN, name)
        if not given["reason"].strip():
            raise Refused(REASON_MISSING)
        self._replace({"id": name, "op": form.REMOVE, "text": self.idea.accepted[name], "examples": [], "not_applicable": [], "verify": "example",
                       "origin": self._origin(name, given), "was": form.clause_hash(name, self.idea.accepted[name]), "reason": given["reason"]})

    def _add_example(self, given: dict) -> str:
        clause = self.clause(given["clause"])
        used = {e["id"] for e in clause["examples"]}
        if len(used) >= MOST_EXAMPLES:
            raise Refused(TOO_MANY_EXAMPLES)
        letter = next(c for c in LETTERS if c not in used)
        clause["examples"] = [*clause["examples"], {"id": letter, **{k: given[k] for k in ("case", "given", "when", "then")}}]
        clause["not_applicable"] = [n for n in clause["not_applicable"] if n["case"] != given["case"]]
        return f"{OK}, example {letter}"

    def _drop_example(self, given: dict) -> None:
        clause = self.clause(given["clause"])
        kept = [e for e in clause["examples"] if e["id"] != given["example"]]
        if len(kept) == len(clause["examples"]):
            raise Refused(UNKNOWN_EXAMPLE)
        clause["examples"] = kept

    def _not_applicable(self, given: dict) -> str:
        clause = self.clause(given["clause"])
        if any(e["case"] == given["case"] for e in clause["examples"]):
            raise Refused(CASE_SHOWN)
        clause["not_applicable"] = [*(n for n in clause["not_applicable"] if n["case"] != given["case"]), {"case": given["case"], "reason": given["reason"]}]
        return f"{OK}, once the person has confirmed it"

    def _record_decision(self, given: dict) -> None:
        question = self.transcript.questions().get(given["question"])
        if question is None:
            raise Refused(UNKNOWN_QUESTION, given["question"])
        if not question.accepted() and not question.answered():
            raise Refused(NOT_ANSWERED)
        entry = {"question": form.visible(question.text)[:300], "answer": given["decision"], "how": ACCEPTED_RECOMMENDATION if question.accepted() else ANSWERED}
        self.decisions = [*(d for d in self.decisions if d["question"] != entry["question"]), entry]

    def _add_open_question(self, given: dict) -> str:
        self.open_questions.append({"question": given["question"], "blocks": list(given["blocks"])})
        return f"{OK}, open question {len(self.open_questions)}"

    def _close_open_question(self, given: dict) -> None:
        if not 1 <= given["number"] <= len(self.open_questions):
            raise Refused(UNKNOWN_QUESTION)
        self.open_questions.pop(given["number"] - 1)

    def _ask(self, given: dict) -> None:
        asked = given["questions"]
        if self.waiting:
            raise Refused(ALREADY_ASKING)
        if not asked or any(not q["text"].strip() for q in asked):
            raise Refused(NO_QUESTIONS)
        if len(asked) > MOST_QUESTIONS:
            raise Refused(TOO_MANY_QUESTIONS)
        for question in asked:
            for pair in question.get("confirm", []):
                if all(n["case"] != pair["case"] for n in self.clause(pair["clause"])["not_applicable"]):
                    raise Refused(NOT_MARKED, f"{pair['clause']} {pair['case']}")
        first = len(self.transcript.questions()) + 1
        self.waiting = [Question(f"q{first + n}", q["text"], q.get("recommendation", ""), [[p["clause"], p["case"]] for p in q.get("confirm", [])])
                        for n, q in enumerate(asked)]

    def _finish(self, _given: dict) -> None:
        self.finished = True


def _shape(given: object, wanted: dict) -> str:
    """What is wrong with an operation's input; empty when nothing is. The provider does not check it."""
    from p22 import schema

    found = schema.errors(given, wanted)
    return found[0] if found else ""
