"""What the first pilot found (record 0212): a copied question nobody could repair, replies without an operation, results carried over."""

import pytest

from p22 import carry, chat, form, ideas, run
from p22 import draft as ops
from p22.calls import Models
from p22.draft import Draft
from p22.scripted import ScriptedClient
from p22.transcript import Transcript

pytestmark = pytest.mark.unit
IDEA, OTHER_IDEA, YES = "title-tidy", "superscript-text", "Yes."
FAMILY = "Does \U0001F468\u200d\U0001F469 count as\none character?"
SHOWN = "Does \U0001F468\\u{200D}\U0001F469 count as one character?"
PLAIN = "Is it cut?"


@pytest.mark.parametrize(("text", "expected"), [(FAMILY, SHOWN), (PLAIN, PLAIN), ("p\u0430ge", "p\\u{0430}ge"), ("caf\u00e9 \u2026", "caf\u00e9 \u2026")])
def test_a_copied_text_shows_what_does_not_show(text, expected):
    assert form.visible(text) == expected


def test_a_decision_copies_nothing_that_the_form_refuses():
    idea = ideas.by_id()[IDEA]
    draft = Draft(idea, Transcript(idea.opening))
    assert draft.apply(ops.ASK, {"questions": [{"text": FAMILY, "recommendation": "Yes, as one."}]}) == ops.OK
    draft.answer([(YES, "")])
    assert draft.apply(ops.RECORD_DECISION, {"question": "q1", "decision": "It counts as one."}) == ops.OK
    assert draft.decisions[0]["question"] == SHOWN
    assert [i for i in draft.missing() if "decisions" in i.where] == []


class Talker(ScriptedClient):
    """An agent that talks and uses no operation."""

    def converse(self, *, step: str, unit: str, model: str, **_: object):
        return self._reply(model, step, unit, {}), [{"type": "text", "text": "All done."}]


def test_a_chat_without_operations_ends():
    client = Talker()
    out = chat.chat(Models(client), ideas.by_id()[IDEA], lambda *_: [], unit=f"x/{IDEA}")
    assert (out.end, len(client.sent)) == (chat.END_STUCK, chat.MOST_IDLE)


def row(kind: str, idea: str, operations: list[int], question: str = PLAIN, **more: str) -> dict:
    return {"kind": kind, "idea": idea, "steps": [{"operations": n} for n in operations], "transcript": [{"questions": [{"text": question}]}], **more}


def test_only_what_the_repair_can_have_changed_runs_again():
    designed, other, plain = run.arm_key(run.DESIGNED, IDEA), run.arm_key(run.DESIGNED, OTHER_IDEA), "broken/x/critic"
    rows = {designed: row("arm/a", IDEA, [2, 0, 0, 0]), other: row("arm/a", OTHER_IDEA, [2, 0, 0, 1, 0]), plain: {"kind": "broken/critic"},
            "arm/b": row("arm/b", OTHER_IDEA, [1], FAMILY)}
    for idea in (IDEA, OTHER_IDEA):
        rows |= {run.check_key(idea, s): row(f"{run.CHECKS}/{s}", idea, [1], stage=s) for s in run.STAGES}
    kept, again = carry.split(rows)
    assert set(again) == {designed, "arm/b", *(run.check_key(IDEA, s) for s in run.STAGES)}
    assert set(kept) == {other, plain, *(run.check_key(OTHER_IDEA, s) for s in run.STAGES)}
