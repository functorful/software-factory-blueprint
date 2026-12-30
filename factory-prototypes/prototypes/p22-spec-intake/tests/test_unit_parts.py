"""The stand-in's rules, the comparison of answers, the scorer, the budget and the operator's steps."""

import pytest

from p22 import budget, checks, gateway_session, judge, live, person, run, scorer
from p22.ideas import Probe, public
from p22.transcript import Question

pytestmark = pytest.mark.unit
ORDER = ["F3", "F1", "F2"]
PROBE = Probe("P1", "F1", "?", "a b", ("a  b!",))
CASE = {"id": "TXT-2.a", "clause": "TXT-2", "case": "normal", "given": "x", "when": "y"}


@pytest.mark.parametrize(("matched", "level", "given", "sent"), [
    (["F1", "F2"], person.CONCRETE, {"F1"}, ["F1", "F2"]),
    (["F1", "F3"], person.KIND, set(), ["F3"]),
    (["F1", "F3"], person.KIND, {"F3"}, ["F1"]),
    (["F1"], person.OPEN, {"F1"}, []),
])
def test_what_a_question_earns(matched, level, given, sent):
    assert person.chosen(matched, level, given, ORDER) == sent


def test_the_log_says_what_more_generous_people_would_have_said():
    log = [{"level": person.OPEN, "matched": ["F1", "F2", "F3"]}, {"level": "", "matched": ["F1"]}]
    assert [person.replayed(log, ORDER, most) for most in (1, 2, 99)] == [2, 2, 3]


@pytest.mark.parametrize(("answer", "verdict"), [("`a b`.", scorer.RECOVERED), ("a b!", scorer.RECOVERED), ("a c", scorer.WRONG), ("The spec does not say.", scorer.MISSING)])
def test_a_probe_is_recovered_wrong_or_missing(answer, verdict):
    assert scorer.verdict(PROBE, answer) == verdict


@pytest.mark.parametrize(("text", "expected"), [(" 'x' ", "x"), ("one…", "one…"), ("wait...", "wait..."), ("`a` and `b`", "`a` and `b`"), ("", "")])
def test_what_does_not_change_an_answer(text, expected):
    assert checks.plain(text) == expected


@pytest.mark.parametrize(("answers", "then", "kinds"), [
    (["1", "1", "1"], "1", []),
    (["1", "2", "1"], "1", [checks.DISAGREE]),
    (["2", "2", "2"], "1", [checks.AGAINST_EXAMPLE]),
    ([checks.SILENT, checks.SILENT, "1"], "1", [checks.DISAGREE, checks.UNSAID]),
    ([checks.SILENT] * 3, "", [checks.UNSAID]),
])
def test_flags_of_the_readers(answers, then, kinds):
    found = checks.flags([CASE | {"answers": answers, "then": then}], {})
    assert [f["kinds"] for f in found] == ([kinds] if kinds else [])


def test_the_labels_of_the_stand_in_name_real_facts():
    import json
    known, labels = {i.id: i for i in public()}, json.loads(run.LABELS.read_text())
    assert (len(labels["questions"]), len(labels["recommendations"])) == (60, 30)
    for label in labels["questions"]:
        assert set(label["facts"]) <= set(known[label["idea"]].order())
        assert label["level"] in person.LEVELS
    for label in labels["recommendations"]:
        assert set(label["contradicts"]) <= {*known[label["idea"]].order(), person.NONE}


def test_a_right_match_is_one_that_sends_the_right_answer():
    idea = public()[0]
    label = {"level": person.KIND, "facts": idea.order()[:2]}
    assert run.right_match(idea, label, person.Match(idea.order()[:1], person.OPEN))
    assert not run.right_match(idea, label, person.Match(idea.order()[:1], person.CONCRETE))
    assert not run.right_match(idea, label, person.Match([], person.KIND))


def test_no_cap_above_the_hard_cap(tmp_path):
    with pytest.raises(ValueError):
        budget.SoftStop(budget.HARD_CAP_USD + 1, 1)
    with pytest.raises(ValueError):
        gateway_session.build(budget.HARD_CAP_USD + 1, 0, tmp_path / "x.jsonl")


@pytest.mark.parametrize("step", [lambda: gateway_session.main(["--dry-run"]), lambda: run.main(["--dry-run"]), lambda: run.main(["--pilot", "--dry-run"]), lambda: live.main(["1", "--dry-run"])])
def test_every_operator_step_has_a_dry_run(step, capsys):
    if step() == 0:
        assert "dry run" in capsys.readouterr().out


def typing(*lines: str):
    left = list(lines)
    return lambda _prompt: left.pop(0)


@pytest.mark.parametrize(("lines", "said", "pasted"), [
    (["", "ten letters"], "ten letters", ""),
    (["<<<", "from a ticket", "", "more", ">>>", "that one"], "that one", "from a ticket\n\nmore"),
    (["see this", ], "see this", ""),
])
def test_pasted_text_is_kept_apart_from_what_is_typed(lines, said, pasted):
    assert live.typed("> ", typing(*lines)) == (said, pasted)


def test_a_page_takes_approve_or_a_clause_and_nothing_else(capsys):
    idea = public()[0]
    content = {"asked": idea.opening, "spec": idea.full_spec(), "accepted": idea.accepted, "transcript": idea.transcript().to_json()}
    clause = idea.full_spec()["clauses"][0]["id"]
    ticks = iter([0.0, 90.0])
    given = judge.ask(content, 1, typing("yes", clause.lower(), "I never said that"), lambda: next(ticks))
    assert given == {"answer": clause, "why": "I never said that", "seconds": 90.0, "layout": judge.LAYOUT}


def test_the_operators_answers_are_timed():
    ticks = iter([0.0, 12.0])
    operator = live.Operator(typing("ten"), lambda: next(ticks))
    assert operator([Question("q1", "How long?", "Eight.")]) == [("ten", "")]
    assert operator.seconds == [12.0]
