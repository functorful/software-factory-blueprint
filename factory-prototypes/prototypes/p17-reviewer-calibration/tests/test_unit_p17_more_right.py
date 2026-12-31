"""The further right changes for Sonnet: which they are, and how 46 are read (0192)."""

import pytest

from p17 import labels, more_right as more, plan, store
from p17.reviews import Item

pytestmark = pytest.mark.unit
LIMIT, ALL = 0.10, 46
SPEC = plan.SPECS[0]


@pytest.mark.parametrize("blocked, says", [(0, more.SHOWN), (1, more.SHOWN), (2, more.PASSES), (4, more.PASSES), (5, more.FAILS), (ALL, more.FAILS)])
def test_46_are_read_by_the_rule_of_the_record(blocked, says):
    assert more.reading(blocked, ALL, LIMIT) == says


@pytest.mark.parametrize("count, of, bound", [(0, 16, 0.1707), (0, ALL, 0.063), (1, ALL, 0.099), (3, 3, 1.0)])
def test_the_bound_is_the_exact_one(count, of, bound):
    assert more.upper_bound(count, of) == pytest.approx(bound, abs=0.0005)


def row(case, model=plan.SONNET, form=plan.RUNS):
    return {"subject": case, "model": model, "form": form}


def test_every_right_change_this_form_has_not_seen_is_reviewed_once():
    cases = [store.Case(f"c{n}", SPEC, store.FRESH, "x") for n in range(6)] + [store.Case("defended", SPEC, store.DEFENDED, "x")]
    known = {c.id: {"label": labels.RIGHT} for c in cases} | {"c0": {"label": labels.WRONG}, "c1": {"label": labels.UNCLEAR}}
    main = [row("c2"), row("c3", model=plan.OPUS), row("c4", form=plan.READS)]
    found = more.unseen(cases, known, main)
    assert sorted(i.subject for i in found) == ["c3", "c4", "c5"]
    assert {(i.model, i.form, i.group) for i in found} == {(plan.SONNET, plan.RUNS, more.GROUP)}
    assert found == more.unseen(list(reversed(cases)), known, main)


def looked(blocked=False, failed=False, usd=0.04):
    return {"spec": SPEC, "blocked": blocked, "failed": failed, "right_tests": 2, "right_named": int(blocked), "reasons": ["contradicts"] if blocked else [], "usd": usd, "seconds": 9.0}


def test_a_review_without_a_verdict_is_counted_both_ways():
    found = more.measured([looked(failed=True)] + [looked()] * 15, [looked(blocked=True)] + [looked()] * 29, LIMIT)
    assert (found["blocked"]["count"], found["blocked"]["says"]) == (1, more.SHOWN)
    assert (found["blocked_or_no_verdict"]["count"], found["blocked_or_no_verdict"]["says"]) == (2, more.PASSES)
    assert found["right_tests_named"] == "1 of 92"


def test_there_is_no_result_before_all_reviews_are_there(monkeypatch):
    monkeypatch.setattr(more, "items", lambda: [Item("c1", SPEC, plan.RUNS, plan.SONNET, group=more.GROUP)])
    monkeypatch.setattr(more.runs, "rows_of", lambda group="": [])
    assert more.everything() == {}
