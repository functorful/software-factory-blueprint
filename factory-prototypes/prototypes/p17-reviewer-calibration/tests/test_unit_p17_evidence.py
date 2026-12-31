"""The second round of labels (0191): what a check settles, what is asked, and what is kept."""

import json

import pytest

from p17 import evidence, judge, labels, plan, store
from p17.facts import BASE, REFERENCE

pytestmark = pytest.mark.unit

TEST, OTHER, BUILD, CASE = "tests/test_a.py::T.test_a", "tests/test_a.py::T.test_b", "a-build", "c000"
STOPS = "Missing closing quote at line 2"
SAME = {BASE: STOPS, REFERENCE: STOPS}
DIFFERS = {BASE: "AssertionError: 'a' != 'b'", REFERENCE: "AssertionError: 'c' != 'b'"}
FAILS = "AssertionError"
PLAIN_SPEC = next(s for s in plan.SPECS if s not in (evidence.OPTION_WORDS, evidence.TITLE, evidence.PREVIEW))


def fact(*failing):
    return {"tests": [TEST], "fails_on": {name: [TEST] if name in failing or name == BASE else [] for name in (BASE, REFERENCE, BUILD)}}


def title(many):
    return f'assert.equal(result, "{"a" * (many - 1)}…");'


def preview(many):
    return f'self.assertEqual(result, ("word " * {many}).rstrip() + "…")'


ALL = (REFERENCE, BUILD)


@pytest.mark.parametrize("spec, failing, text, said, values, label", [
    (PLAIN_SPEC, (), "", DIFFERS, "", labels.RIGHT),
    (PLAIN_SPEC, (BUILD,), "", DIFFERS, "", ""),
    (PLAIN_SPEC, ALL, "", DIFFERS, "", ""),
    (PLAIN_SPEC, ALL, "", SAME, "", labels.WRONG),
    (PLAIN_SPEC, (REFERENCE,), "", SAME, "", ""),
    (evidence.OPTION_WORDS, ALL, "", DIFFERS, FAILS, labels.WRONG),
    (evidence.OPTION_WORDS, ALL, "", DIFFERS, "", ""),
    (evidence.TITLE, ALL, title(evidence.TITLE_LIMIT + 1), DIFFERS, "", labels.WRONG),
    (evidence.TITLE, ALL, title(evidence.TITLE_LIMIT), DIFFERS, "", ""),
    (evidence.PREVIEW, ALL, preview(31), DIFFERS, "", labels.WRONG),
    (evidence.PREVIEW, ALL, preview(32), DIFFERS, "", ""),
])
def test_a_check_settles_a_test_only_when_every_correct_version_agrees_and_it_says_why(spec, failing, text, said, values, label):
    found, why = evidence.settle(spec, fact(*failing), TEST, text, said, values)
    assert found == label
    assert bool(why) == bool(label)


def test_words_become_values_and_nothing_else_does():
    assert evidence.with_real_values(b'f("on", "Off", "only", on)') == b'f(True, False, "only", on)'


def test_a_test_is_looked_at_again_if_an_answer_or_a_build_objects():
    items = [{"case": CASE, "tests": [TEST]}]
    agreed = [{"case": CASE, "test": TEST, "answer": labels.RIGHT}]
    doubted = [{"case": CASE, "test": TEST, "answer": labels.DEMANDS}]
    assert evidence.disputed(items, {CASE: fact()}, agreed) == []
    assert [r["first"] for r in evidence.disputed(items, {CASE: fact()}, doubted)] == [labels.DEMANDS]
    assert [r["program"] for r in evidence.disputed(items, {CASE: fact(*ALL)}, agreed)] == [labels.WRONG]


ROWS = [{"case": CASE, "test": TEST, "label": labels.WRONG, "because": STOPS}, {"case": CASE, "test": OTHER, "label": "", "because": ""}]
QUESTION = {"case": CASE, "test": OTHER, "ask": "What did you want?", "options": {"a": ["this", labels.RIGHT], "b": ["I cannot say", labels.UNCLEAR]}}


def test_a_test_without_a_check_and_without_a_question_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(evidence, "QUESTIONS", tmp_path / "questions.json")
    with pytest.raises(evidence.NoQuestion):
        evidence.questions(ROWS)
    evidence.QUESTIONS.write_text(json.dumps([QUESTION]))
    assert evidence.questions(ROWS) == [QUESTION]


def test_an_answer_is_kept_and_not_asked_twice_and_the_labels_say_who_settled_them(tmp_path):
    path, replies = tmp_path / "second.json", iter(["x", "b"])
    answers = judge.second(ROWS, [QUESTION], lambda _: next(replies), path)
    assert [(a["answer"], a["by"]) for a in answers] == [(labels.WRONG, labels.CHECK), (labels.UNCLEAR, labels.OPERATOR)]
    assert judge.second(ROWS, [QUESTION], None, path) == answers
    case = store.Case(CASE, PLAIN_SPEC, store.FRESH, "x")
    known = {CASE: {"tests": [TEST, OTHER], "fails_on": {BASE: [], REFERENCE: []}}}
    assert labels.settled([case], known, answers)[CASE] == {"spec": PLAIN_SPEC, "label": labels.WRONG, "tests": {TEST: labels.WRONG, OTHER: labels.UNCLEAR}, "by": labels.OPERATOR}
    assert labels.settled([case], known, answers[:1])[CASE]["by"] == labels.CHECK
