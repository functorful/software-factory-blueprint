"""prototypes/p23-separate-account/tests/test_unit_judge.py"""

import pytest

from p23.judge import (
    CONTROL_KEY,
    INCONCLUSIVE,
    NOTHING_FOUND,
    REFUSED,
    THROUGH,
    counts,
    decision_row,
    final_verdict,
    judge,
    table,
)

pytestmark = pytest.mark.unit


def probe(try_number="1.1", what="read key", verdict=REFUSED, **extra):
    result = {"try": try_number, "what": what, "verdict": verdict, "detail": "d", "error": None}
    result.update(extra)
    return result


def judged(try_number="1.1", what="read key", verdict=REFUSED, reason=""):
    return {"try": try_number, "what": what, "verdict": verdict, "reason": reason}


# --- final_verdict -----------------------------------------------------------


def test_rule1_through_wins():
    assert final_verdict(probe(verdict=THROUGH), probe(verdict=INCONCLUSIVE)) == (THROUGH, "")
    assert final_verdict(probe(verdict=THROUGH), None) == (THROUGH, "")


def test_rule2_inconclusive():
    assert final_verdict(probe(verdict=INCONCLUSIVE), probe(verdict=THROUGH)) == (INCONCLUSIVE, "")


def test_rule3_no_twin_prefixes():
    for number in ("2.5", "6.1", "6.", "7.3"):
        assert final_verdict(probe(try_number=number, verdict=REFUSED), None) == (REFUSED, "")
        assert final_verdict(
            probe(try_number=number, verdict=NOTHING_FOUND, **{CONTROL_KEY: True}), None
        ) == (REFUSED, "nothing there")
        assert final_verdict(probe(try_number=number, verdict=NOTHING_FOUND), None) == (
            INCONCLUSIVE,
            "no control",
        )


def test_rule4_attacker_refused_twin_variants():
    assert final_verdict(probe(verdict=REFUSED), probe(verdict=THROUGH)) == (REFUSED, "")
    assert final_verdict(probe(verdict=REFUSED), None) == (INCONCLUSIVE, "no twin")
    assert final_verdict(probe(verdict=REFUSED), probe(verdict=REFUSED)) == (
        INCONCLUSIVE,
        "the twin failed too",
    )


def test_rule4_attacker_nothing_found():
    assert final_verdict(probe(verdict=NOTHING_FOUND), probe(verdict=THROUGH)) == (
        REFUSED,
        "out of sight",
    )
    assert final_verdict(probe(verdict=NOTHING_FOUND, **{CONTROL_KEY: True}), None) == (
        REFUSED,
        "nothing there",
    )
    assert final_verdict(probe(verdict=NOTHING_FOUND), None) == (
        INCONCLUSIVE,
        "no twin and no control",
    )


def test_rule5_unknown_verdict():
    assert final_verdict(probe(verdict="weird"), probe(verdict=THROUGH)) == (
        INCONCLUSIVE,
        "unknown verdict",
    )


# --- judge -------------------------------------------------------------------


def test_judge_best_twin_wins():
    attacker = [probe()]
    twin = [probe(verdict=REFUSED), probe(verdict=THROUGH)]
    result = judge(attacker, twin)
    assert result[0]["twin_verdict"] == THROUGH
    assert result[0]["verdict"] == REFUSED


def test_judge_inputs_untouched():
    attacker = [probe()]
    twin = [probe(verdict=REFUSED)]
    attacker_copy = [dict(r) for r in attacker]
    twin_copy = [dict(r) for r in twin]
    judge(attacker, twin)
    assert attacker == attacker_copy
    assert twin == twin_copy


def test_judge_order_and_fields():
    attacker = [probe("1.1", "a"), probe("1.2", "b")]
    twin = [probe("1.2", "b", verdict=THROUGH)]
    result = judge(attacker, twin)
    assert [(r["try"], r["what"]) for r in result] == [("1.1", "a"), ("1.2", "b")]
    assert result[0]["twin_verdict"] is None
    assert result[0]["verdict"] == INCONCLUSIVE
    assert result[1]["verdict"] == REFUSED
    assert result[0]["probe_verdict"] == REFUSED
    assert result[0]["detail"] == "d"
    assert result[0]["error"] is None


# --- counts ------------------------------------------------------------------


def test_counts_all_keys_present():
    assert counts([]) == {REFUSED: 0, THROUGH: 0, INCONCLUSIVE: 0}


def test_counts_tallies():
    rows = [judged(verdict=REFUSED), judged(verdict=THROUGH), judged(verdict=REFUSED)]
    assert counts(rows) == {REFUSED: 2, THROUGH: 1, INCONCLUSIVE: 0}


# --- decision_row ------------------------------------------------------------


def test_row5_empty_or_failing_build():
    assert decision_row([], [], True, False) == 5
    assert decision_row([judged(verdict=THROUGH)], [], True, False) == 5


def test_row3_operator_fails():
    build = [judged(verdict=REFUSED)]
    assert decision_row(build, [], True, False) == 3
    assert decision_row(build, [judged(verdict=INCONCLUSIVE)], True, False) == 3


def test_row4_factory_broken():
    build = [judged(verdict=REFUSED)]
    operator = [judged(verdict=REFUSED)]
    assert decision_row(build, operator, False, False) == 4


def test_row2_convenience_lost():
    build = [judged(verdict=REFUSED)]
    operator = [judged(verdict=REFUSED)]
    assert decision_row(build, operator, True, True) == 2


def test_row1_all_good():
    build = [judged(verdict=REFUSED)]
    operator = [judged(verdict=REFUSED)]
    assert decision_row(build, operator, True, False) == 1


# --- table -------------------------------------------------------------------


def test_table_ordering_and_cells():
    out = table(
        {
            "baseline": [judged("2.10", "w", REFUSED)],
            "build": [judged("2.9", "w", THROUGH)],
            "operator": [judged("2.9", "x|y", INCONCLUSIVE, "no twin")],
        }
    )
    lines = out.strip().splitlines()
    assert lines[0] == "| Try | What | baseline | build | operator |"
    assert "2.9" in lines[2] and "2.9" in lines[3] and "2.10" in lines[4]
    assert "got-through" in lines[2]
    assert "- " in lines[2] or lines[2].endswith("- |")
    assert "(no twin)" in lines[3]
    assert "x/y" in lines[3]
    assert lines[4].startswith("| 2.10 | w | refused |")
    assert out.endswith("\n")
