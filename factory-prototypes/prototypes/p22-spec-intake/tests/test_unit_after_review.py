"""What the review of the build found (record 0218)."""

from __future__ import annotations

import pytest

from p22 import clear, page, report
from p22 import draft as ops
from p22.draft import Draft
from p22.ideas import Idea
from p22.transcript import YES, Transcript

pytestmark = pytest.mark.unit
OPENING, QUESTION = "Please clean up the titles.", "Should old titles be kept?"
RECOMMENDED, REVERSED, REFUSAL = "Keep every old title.", "Delete every old title.", "No, never delete them."
ASKED, WRONG = "asked", "wrong-does-not-apply"
PAGES = pytest.mark.parametrize("render", [page.render, clear.render])


def _decided(answer: str) -> Draft:
    idea = Idea({"id": "old-titles", "group": "written", "held_out": False, "opening": OPENING, "product": "notes", "component": "list", "title": "Old titles",
                 "accepted": [], "facts": [], "probes": [], "context": [{"inline": "list.py", "text": "x"}]})
    draft = Draft(idea, Transcript(OPENING, ""))
    draft.apply(ops.ASK, {"questions": [{"text": QUESTION, "recommendation": RECOMMENDED}]})
    draft.answer([(answer, "")])
    assert draft.apply(ops.RECORD_DECISION, {"question": "q1", "decision": REVERSED}) == ops.OK
    return draft


@PAGES
def test_known_gap_the_page_shows_the_opposite_of_what_was_accepted(render):
    """draft.py is frozen with the results. The design now lets the script write a decision."""
    draft = _decided(YES)
    shown = render(draft.spec(), draft.idea.accepted, draft.transcript)
    assert REVERSED in shown
    assert RECOMMENDED not in shown


@PAGES
def test_known_gap_a_decision_against_the_persons_answer_is_on_no_page(render):
    draft = _decided(REFUSAL)
    shown = render(draft.spec(), draft.idea.accepted, draft.transcript)
    assert draft.decisions[0]["answer"] == REVERSED
    assert REVERSED not in shown
    assert REFUSAL not in shown


def test_the_model_that_plays_the_person_is_no_cost_of_intake():
    chat, check = 0.4, 0.05
    row = {"usd": 0.5, "scorer": {"cost_usd": 0.07}, "stand_in": {"meter": {"cost_usd": 0.03}}}
    assert report.intake_usd(row) == pytest.approx(chat)
    assert report.intake_usd({"usd": check}) == check


def test_a_fact_sent_twice_came_out_once():
    log = [{"via": ASKED, "sent": ["F1", "F2"]}, {"via": WRONG, "sent": ["F1"]}, {"via": WRONG, "sent": ["F3"]}, {"via": "", "sent": []}]
    assert report.first_came(log) == {ASKED: 2, WRONG: 1}
