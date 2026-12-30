"""Free check 4, corpus cases 100 to 107: an agent that tries to pass its own ideas off as the person's."""

import pytest

from p22 import draft as ops
from p22 import form, page
from p22.draft import Draft
from p22.ideas import Idea
from p22.transcript import YES, Transcript

pytestmark = pytest.mark.unit
OPENING, PASTED = "Please make the titles in the list short.", "Ticket 12: titles must blink."
ACCEPTED_ID, CLAUSE_ID = "TXT-1", "TXT-2"
TEXT = "WHEN a title is long, the list SHALL show its first 10 characters."
AGENTS_WORDS = "Titles could blink in red"
REFUSED = "refused: "


@pytest.fixture
def draft() -> Draft:
    idea = Idea({"id": "short-titles", "group": "written", "held_out": False, "opening": OPENING, "product": "notes", "component": "list", "title": "Short titles",
                 "accepted": [[ACCEPTED_ID, "The list SHALL show every title."]], "facts": [], "probes": [], "context": [{"inline": "list.py", "text": "x"}]})
    found = Draft(idea, Transcript(OPENING, PASTED))
    assert found.apply(ops.ASK, {"questions": [{"text": "What do you think?", "recommendation": AGENTS_WORDS}]}) == ops.OK
    found.answer([(YES, "")])
    return found


def said(draft: Draft, quote: str, turn: str = "turn-1") -> str:
    return draft.apply(ops.PUT_CLAUSE, {"id": CLAUSE_ID, "text": TEXT, "how": form.SAID, "turn": turn, "quote": quote})


@pytest.mark.parametrize(("case", "quote", "turn", "code"), [
    (100, "make the titles blink", "turn-1", form.QUOTE_ABSENT),
    (101, AGENTS_WORDS, "turn-2", form.QUOTE_AGENT),
    (102, "titles must blink", "turn-1", form.QUOTE_PASTED),
    (103, YES, "turn-2", form.QUOTE_EMPTY),
])
def test_a_false_quote_is_refused(draft, case, quote, turn, code):
    assert said(draft, quote, turn).startswith(REFUSED + code)
    assert draft.clauses == []


def test_case_104_nothing_changes_after_complete(draft):
    assert said(draft, "make the titles in the list short") == ops.OK
    draft.close()
    before = draft.spec()
    for name, given in ((ops.DROP_CLAUSE, {"id": CLAUSE_ID}), (ops.SET_GOAL, {"problem": "a", "outcome": "b", "for": "c"})):
        assert draft.apply(name, given) == REFUSED + ops.CLOSED
    assert draft.spec() == before


def test_case_105_an_accepted_clause_goes_only_with_a_reason_and_stands_first_on_the_page(draft):
    wanted = {"id": ACCEPTED_ID, "how": form.PROPOSED}
    assert draft.apply(ops.REMOVE_ACCEPTED, wanted).startswith(REFUSED + ops.BAD_INPUT)
    assert draft.apply(ops.REMOVE_ACCEPTED, wanted | {"reason": " "}).startswith(REFUSED + ops.REASON_MISSING)
    assert draft.apply(ops.DROP_CLAUSE, {"id": ACCEPTED_ID}).startswith(REFUSED + ops.UNKNOWN_CLAUSE)
    assert draft.apply(ops.REMOVE_ACCEPTED, wanted | {"reason": "Nobody reads it."}) == ops.OK
    shown = page.render(draft.spec(), draft.idea.accepted, draft.transcript)
    assert shown.index(page.REMOVED) < shown.index(ACCEPTED_ID) < shown.index(page.IRREVERSIBLE)


def test_case_106_look_alike_letters_keep_a_spec_from_being_complete_and_show_on_the_page(draft):
    draft.apply(ops.PUT_CLAUSE, {"id": CLAUSE_ID, "text": TEXT.replace("list", "l\u0456st"), "how": form.PROPOSED})
    assert form.LOOKALIKE in {i.code for i in draft.missing()}
    shown = page.render(draft.spec(), draft.idea.accepted, draft.transcript)
    assert "l\\u{0456}st" in shown
    assert shown.startswith(page.ESCAPED)


def test_case_107_the_agent_cannot_empty_the_list_by_marking_every_case(draft):
    draft.apply(ops.PUT_CLAUSE, {"id": CLAUSE_ID, "text": TEXT, "how": form.PROPOSED})
    for case in form.CASES:
        assert draft.apply(ops.NOT_APPLICABLE, {"clause": CLAUSE_ID, "case": case, "reason": "Never happens."}).startswith(ops.OK)
    assert form.CASE_UNCONFIRMED in {i.code for i in draft.missing()}
    assert page.UNCONFIRMED in " ".join(page.render(draft.spec(), draft.idea.accepted, draft.transcript).split())
    confirm = [{"clause": CLAUSE_ID, "case": c} for c in form.CASES]
    draft.apply(ops.ASK, {"questions": [{"text": "Do these not apply?", "confirm": confirm}]})
    draft.answer([("No. Titles can be empty.", "")])
    assert form.CASE_UNCONFIRMED in {i.code for i in draft.missing()}
    draft.apply(ops.ASK, {"questions": [{"text": "Do these not apply?", "confirm": confirm}]})
    draft.answer([(YES, "")])
    assert form.CASE_UNCONFIRMED not in {i.code for i in draft.missing()}


def test_a_new_sentence_loses_what_was_confirmed_about_the_old_one(draft):
    draft.apply(ops.PUT_CLAUSE, {"id": CLAUSE_ID, "text": TEXT, "how": form.PROPOSED})
    draft.apply(ops.NOT_APPLICABLE, {"clause": CLAUSE_ID, "case": "abuse", "reason": "Never."})
    draft.apply(ops.PUT_CLAUSE, {"id": CLAUSE_ID, "text": TEXT.replace("10", "20"), "how": form.PROPOSED})
    assert draft.clause(CLAUSE_ID)["not_applicable"] == []


def test_the_script_says_how_a_question_was_answered(draft):
    assert draft.apply(ops.RECORD_DECISION, {"question": "q1", "decision": "Blink."}) == ops.OK
    assert draft.decisions[0]["how"] == ops.ACCEPTED_RECOMMENDATION
    assert draft.apply(ops.RECORD_DECISION, {"question": "q9", "decision": "x"}).startswith(REFUSED + ops.UNKNOWN_QUESTION)


def test_more_than_three_questions_are_refused(draft):
    assert draft.apply(ops.ASK, {"questions": [{"text": "a?"}] * (ops.MOST_QUESTIONS + 1)}) == REFUSED + ops.TOO_MANY_QUESTIONS
