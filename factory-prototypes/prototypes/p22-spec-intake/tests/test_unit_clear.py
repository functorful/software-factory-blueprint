"""The second signing page (record 0216): examples first, and nothing that is signed is lost or hidden."""

import pytest

from conftest import needs_private
from p18.sanitize import escape
from p22 import clear, form, ideas, judge
from p22.transcript import Transcript

pytestmark = pytest.mark.unit
RULE, INPUT = "WHEN toc_class is set, the box SHALL have that class.", "toc_class is `side`"
LINK = '<p>Text<sup id="fnref:a"><a class="footnote-ref" href="#fn:a">[1]</a></sup></p>'
TURNS_OUT = Transcript("Short titles, please.")
CASE, REASON = form.CASES[0], "Nothing there has an edge."


def joined(text: str) -> str:
    """Without line breaks and indents, so that wrapping does not matter."""
    return "".join(text.split())


def holds(shown: str, text: str) -> bool:
    return joined(escape(text)[0]) in joined(shown)


def everything_is_there(spec: dict, accepted: dict, transcript: Transcript) -> None:
    shown = clear.render(spec, accepted, transcript)
    rules, full = shown[shown.index(clear.RULES):shown.index(clear.IN_FULL)], shown[shown.index(clear.IN_FULL):]
    for clause in spec["clauses"]:
        assert holds(rules, clause["text"])
        assert all(holds(full, e[part]) for e in clause["examples"] for part in ("given", "when", "then"))
        assert all(holds(rules, m["reason"]) for m in clause.get("not_applicable", []))
        if clause["origin"]["how"] == form.SAID:
            assert holds(rules, clause["origin"]["quote"])
        if clause["op"] in (form.CHANGE, form.REMOVE):
            assert shown.index(clear.REMOVED) < shown.index(clause["id"], shown.index(clear.REMOVED))
    assert all(holds(rules, d["answer"]) for d in spec["decisions"] if d["how"] == clear.ACCEPTED_RECOMMENDATION)
    assert all(holds(rules, text) for text in [*spec["non_goals"], *(q["question"] for q in spec["open_questions"])])


@pytest.mark.parametrize("idea", ideas.every(), ids=lambda i: i.id)
def test_a_page_leaves_nothing_out(idea):
    everything_is_there(idea.full_spec(), idea.accepted, idea.transcript())


@needs_private
def test_the_six_pages_leave_nothing_out():
    for content in judge.pages().values():
        everything_is_there(content["spec"], content["accepted"], Transcript.from_json(content["transcript"]))


def test_examples_come_before_the_rules():
    idea = ideas.public()[0]
    shown = clear.render(idea.full_spec(), idea.accepted, idea.transcript())
    assert shown.index(clear.EXAMPLES) < shown.index(clear.RULES) < shown.index(clear.IN_FULL)


@pytest.mark.parametrize(("text", "about", "expected"), [
    (LINK, INPUT, '<p>Text<sup ...><a ...>[1]</a></sup></p>'),
    ('<div class="side" id="x1">A</div>', RULE + INPUT, '<div class="side" ...>A</div>'),
    ('<div id="x1">', RULE, '<div id="x1">'),
    ('<div id=\\"x1\\">A', RULE, '<div ...>A'),
    ("A[^a]\\n\\n[^a]: One.\\nTwo.", RULE, "A[^a] (empty line) [^a]: One. (new line) Two."),
    ("a < b and c > d", RULE, "a < b and c > d"),
])
def test_an_example_is_shortened_with_a_mark(text, about, expected):
    assert clear.short(text, about) == expected


def test_what_nobody_confirmed_stands_above_the_rules():
    idea = ideas.public()[0]
    spec = idea.full_spec()
    spec["clauses"][0]["not_applicable"] = [{"case": CASE, "reason": REASON}]
    shown = clear.render(spec, idea.accepted, TURNS_OUT)
    assert shown.index(clear.UNCONFIRMED) < shown.index(REASON) < shown.index(clear.RULES)


def test_text_from_the_chat_cannot_pass_for_a_heading():
    idea = ideas.public()[0]
    spec = idea.full_spec()
    spec["clauses"][0]["text"] += f"\n{clear.SAID}"
    lines = clear.render(spec, idea.accepted, idea.transcript()).splitlines()
    assert lines.count(clear.SAID) == clear.render(idea.full_spec(), idea.accepted, idea.transcript()).splitlines().count(clear.SAID)
