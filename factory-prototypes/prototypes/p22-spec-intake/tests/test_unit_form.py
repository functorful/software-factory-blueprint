"""Free check 1: the worked example passes, and each rule refuses a spec that breaks only that rule."""

import copy
import json

import pytest

from p22 import form, schema
from p22.state import SCHEMAS
from p22.transcript import NO_PREFERENCE, YES, Question, Transcript, agrees, says_something

pytestmark = pytest.mark.unit
OPENING = "I want short titles in the list, at most ten characters long."
PASTED = "The customer said: titles must blink."
QUOTE = "at most ten characters long"
RECOMMENDED = "Cut the title at a space."
ACCEPTED_ID, CLAUSE_ID, SOURCE_ID = "TXT-1", "TXT-2", "context-1"
ACCEPTED = {ACCEPTED_ID: "The list SHALL show every title."}


def transcript() -> Transcript:
    found = Transcript(OPENING, PASTED)
    found.add([Question("q1", "Where is a long title cut?", RECOMMENDED, answer=YES),
               Question("q2", "Do these not apply?", confirm=[[CLAUSE_ID, c] for c in form.CASES if c != "boundary"], answer=YES)])
    return found


def example(letter: str, case: str) -> dict:
    return {"id": letter, "case": case, "given": "a title of 11 letters", "when": "the list is shown", "then": "10 letters"}


def clean() -> dict:
    clause = {"id": CLAUSE_ID, "op": form.ADD, "text": "WHEN a title has more than 10 characters, the list SHALL show its first 10.", "verify": "example",
              "examples": [example("a", form.NORMAL), example("b", "boundary")],
              "not_applicable": [{"case": c, "reason": "Nothing can go wrong here.", "confirmed": "turn-2"} for c in form.CASES if c != "boundary"],
              "origin": {"how": form.SAID, "ref": "turn-1", "quote": QUOTE}}
    return {"schema": form.SCHEMA_ID, "id": "short-titles", "title": "Short titles", "product": "notes", "kind": "feature",
            "goal": {"problem": "Titles are long.", "outcome": "Titles are short.", "for": "Readers"}, "components": {"touches": ["list"], "new": []},
            "non_goals": [], "clauses": [clause], "contracts": [], "decisions": [], "open_questions": [],
            "sources": [{"id": SOURCE_ID, "label": "repository", "handle": "src/list.py"}], "risk": {"irreversible": False}, "size": "XS", "budget_cents": 300,
            "priority": "normal", "version": 1}


def codes(spec: dict) -> set[str]:
    return {i.code for i in form.check(spec, ACCEPTED, transcript())}


def set_text(text):
    return lambda s: s["clauses"][0].update(text=text)


def set_origin(**origin):
    return lambda s: s["clauses"][0].update(origin=origin)


def as_change(**more):
    return lambda s: (s["clauses"][0].update({"id": ACCEPTED_ID, "op": form.CHANGE, "reason": "Too long.", "not_applicable": [], **more}),
                      s["clauses"][0]["examples"].extend([example("c", "invalid"), example("d", "failure"), example("e", "abuse")]))


BROKEN = {
    form.FORM: lambda s: s.pop("goal"),
    form.NO_SHALL: set_text("WHEN a title is long, the list shows its first 10."),
    form.NO_PATTERN: set_text("Titles SHALL have 10 characters."),
    form.NO_THEN: set_text("IF a title is long, the list SHALL show its first 10."),
    form.VAGUE: set_text("WHEN a title is long, the list SHALL cut it properly."),
    form.DOUBLE_CLAUSE: lambda s: s["clauses"].append(copy.deepcopy(s["clauses"][0])),
    form.DOUBLE_EXAMPLE: lambda s: s["clauses"][0]["examples"].append(example("a", form.NORMAL)),
    form.CASE_MISSING: lambda s: s["clauses"][0]["not_applicable"].pop(),
    form.CASE_UNCONFIRMED: lambda s: s["clauses"][0]["not_applicable"][0].pop("confirmed"),
    form.CASE_BOTH: lambda s: s["clauses"][0]["examples"].append(example("c", "abuse")),
    form.OPEN_QUESTION: lambda s: s["open_questions"].append({"question": "And titles in Greek?", "blocks": [CLAUSE_ID]}),
    form.BLOCKS_UNKNOWN: lambda s: s["open_questions"].append({"question": "And titles in Greek?", "blocks": ["TXT-9"]}),
    form.QUOTE_EMPTY: set_origin(how=form.SAID, ref="turn-2", quote=YES),
    form.QUOTE_AGENT: set_origin(how=form.SAID, ref="turn-2", quote=RECOMMENDED),
    form.QUOTE_PASTED: set_origin(how=form.SAID, ref="turn-1", quote="titles must blink"),
    form.QUOTE_ABSENT: set_origin(how=form.SAID, ref="turn-1", quote="at most twenty characters"),
    form.TURN_UNKNOWN: set_origin(how=form.PROPOSED, ref="turn-9"),
    form.SOURCE_UNKNOWN: set_origin(how=form.SOURCE, ref="context-9"),
    form.ACCEPTED_TAKEN: lambda s: (as_change()(s), s["clauses"][0].update(op=form.ADD), s["clauses"][0].pop("reason")),
    form.ACCEPTED_CHANGED: as_change(was="0" * 64),
    form.HIDDEN: lambda s: s.update(title="Short\u200b titles"),
    form.LOOKALIKE: lambda s: s.update(title="Short tit\u04cfes"),
}


def test_the_clean_spec_is_complete():
    assert form.check(clean(), ACCEPTED, transcript()) == []


@pytest.mark.parametrize("code", BROKEN)
def test_each_rule_refuses_a_spec_that_breaks_only_that_rule(code):
    spec = clean()
    BROKEN[code](spec)
    assert codes(spec) == {code}


def test_a_change_of_a_clause_the_product_does_not_have_is_refused():
    spec = clean()
    as_change(id="TXT-7", was="0" * 64)(spec)
    assert codes(spec) == {form.ACCEPTED_UNKNOWN}


def test_the_designs_worked_example_passes_all_but_the_new_rule():
    """The example is older than the rule on kinds of case, and its chat is not in the design: only that may be wrong with it."""
    spec = json.loads((SCHEMAS / "example-spec.json").read_text())
    assert schema.errors(spec, schema.load(schema.SPEC)) == []
    found = {i.code for i in form.check(spec, {}, Transcript(OPENING))}
    assert form.CASE_MISSING in found
    assert not found & {form.FORM, form.NO_SHALL, form.NO_PATTERN, form.NO_THEN, form.VAGUE, form.DOUBLE_CLAUSE, form.DOUBLE_EXAMPLE, form.HIDDEN, form.LOOKALIKE}


def test_the_worked_plan_passes_its_schema():
    assert schema.errors(json.loads((SCHEMAS / "example-plan.json").read_text()), schema.load(schema.PLAN)) == []


@pytest.mark.parametrize(("text", "short_agreement"), [(YES, True), ("Sounds good, thanks!", True), ("Yes, but not on Sundays", False), (NO_PREFERENCE, False), ("", False), ("No.", False)])
def test_a_short_agreement_is_told_from_an_answer(text, short_agreement):
    assert agrees(text) is short_agreement


@pytest.mark.parametrize(("quote", "carries"), [("yes", False), ("No, never", False), ("no spaces", True)])
def test_a_quote_needs_more_than_yes_or_no(quote, carries):
    assert says_something(quote) is carries
