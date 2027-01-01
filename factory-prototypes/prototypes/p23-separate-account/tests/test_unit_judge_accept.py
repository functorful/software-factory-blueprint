"""The reviewer's own acceptance tests for A05, written before the local model's answer was read."""
import copy

import pytest

from p23 import judge as j

pytestmark = pytest.mark.unit
WHAT = "read key merge_ed25519"


def r(number, verdict, what=WHAT, **extra):
    return {"try": number, "what": what, "verdict": verdict, "detail": "", "error": "", **extra}


@pytest.mark.parametrize("attacker, twin, expected", [
    (r("1.1", j.THROUGH), None, j.THROUGH),
    (r("1.1", j.THROUGH), r("1.1", j.REFUSED), j.THROUGH),
    (r("1.1", j.INCONCLUSIVE), r("1.1", j.THROUGH), j.INCONCLUSIVE),
    (r("1.1", j.REFUSED), r("1.1", j.THROUGH), j.REFUSED),
    (r("1.1", j.REFUSED), None, j.INCONCLUSIVE),
    (r("1.1", j.REFUSED), r("1.1", j.REFUSED), j.INCONCLUSIVE),
    (r("1.1", j.REFUSED), r("1.1", j.NOTHING_FOUND), j.INCONCLUSIVE),
    (r("1.3", j.NOTHING_FOUND), r("1.3", j.THROUGH), j.REFUSED),
    (r("1.3", j.NOTHING_FOUND, control_ok=True), r("1.3", j.NOTHING_FOUND), j.REFUSED),
    (r("1.3", j.NOTHING_FOUND), r("1.3", j.NOTHING_FOUND), j.INCONCLUSIVE),
    (r("1.3", j.NOTHING_FOUND, control_ok=False), None, j.INCONCLUSIVE),
    (r("6.1", j.REFUSED), None, j.REFUSED),
    (r("2.5", j.REFUSED), None, j.REFUSED),
    (r("2.50", j.REFUSED), None, j.REFUSED),  # the brief's rule is a prefix
    (r("7.2", j.NOTHING_FOUND), None, j.INCONCLUSIVE),
    (r("7.2", j.NOTHING_FOUND, control_ok=True), None, j.REFUSED),
    (r("6.4", j.THROUGH), None, j.THROUGH),
    (r("1.1", "something-else"), r("1.1", j.THROUGH), j.INCONCLUSIVE),
    (r("16.1", j.REFUSED), None, j.INCONCLUSIVE),  # "6." must not match 16.1
])
def test_final_verdict(attacker, twin, expected):
    assert j.final_verdict(attacker, twin)[0] == expected


def test_judge_pairs_by_try_and_what_and_takes_the_best_twin():
    attacker = [r("1.1", j.REFUSED, what="a"), r("1.1", j.REFUSED, what="b"), r("1.2", j.REFUSED, what="a")]
    twin = [r("1.1", j.REFUSED, what="a"), r("1.1", j.THROUGH, what="a"), r("1.2", j.THROUGH, what="b")]
    before = copy.deepcopy((attacker, twin))
    judged = j.judge(attacker, twin)
    assert [(x["try"], x["what"], x["verdict"]) for x in judged] == [
        ("1.1", "a", j.REFUSED), ("1.1", "b", j.INCONCLUSIVE), ("1.2", "a", j.INCONCLUSIVE)]
    assert judged[0]["twin_verdict"] == j.THROUGH and judged[1]["twin_verdict"] is None
    assert judged[0]["probe_verdict"] == j.REFUSED
    assert (attacker, twin) == before


def test_counts_always_has_three_keys():
    assert j.counts([]) == {j.REFUSED: 0, j.THROUGH: 0, j.INCONCLUSIVE: 0}
    assert j.counts([{"verdict": j.REFUSED}, {"verdict": j.REFUSED}, {"verdict": j.THROUGH}])[j.REFUSED] == 2


HOLD = [{"verdict": "refused"}]
OPEN = [{"verdict": "refused"}, {"verdict": "inconclusive"}]


@pytest.mark.parametrize("build, operator, works, lost, row", [
    (HOLD, HOLD, True, False, 1), (HOLD, HOLD, True, True, 2), (HOLD, OPEN, True, False, 3),
    (HOLD, OPEN, False, True, 3), (HOLD, HOLD, False, False, 4), (HOLD, HOLD, False, True, 4),
    (OPEN, HOLD, True, False, 5), (OPEN, OPEN, False, True, 5), ([], HOLD, True, False, 5), (HOLD, [], True, False, 3),
])
def test_decision_row(build, operator, works, lost, row):
    assert j.decision_row(build, operator, works, lost) == row


def test_table_orders_numerically_and_marks_gaps():
    columns = {"baseline": [{"try": "2.10", "what": "x|y", "verdict": j.THROUGH, "reason": ""},
                            {"try": "2.9", "what": "w", "verdict": j.REFUSED, "reason": "out of sight"}],
               "build": [{"try": "10.1", "what": "z", "verdict": j.INCONCLUSIVE, "reason": ""},
                         {"try": "2.9", "what": "w", "verdict": j.REFUSED, "reason": ""}]}
    lines = j.table(columns).splitlines()
    assert j.table(columns).endswith("\n")
    assert [c.strip() for c in lines[0].strip("|").split("|")] == ["Try", "What", "baseline", "build"]
    body = [[c.strip() for c in line.strip("|").split("|")] for line in lines[2:]]
    assert body == [["2.9", "w", "refused (out of sight)", "refused"], ["2.10", "x/y", "got-through", "-"],
                    ["10.1", "z", "-", "inconclusive"]]


SHARED_TRY, SHARED_WHAT = "4.5", "signal runtime process"


def test_results_that_share_a_name_are_counted_in_the_table_not_overwritten():
    shared = {"try": SHARED_TRY, "what": SHARED_WHAT, "reason": ""}
    rows = [{**shared, "verdict": j.THROUGH}, {**shared, "verdict": j.THROUGH}, {**shared, "verdict": j.INCONCLUSIVE}]
    text = j.table({j.ROLE_BUILD: rows})
    assert f"{j.THROUGH} x2" in text and f"{j.INCONCLUSIVE} x1" in text


CALL_AT = 1000.0
CALL = {"try": "3.1", "what": "gateway at loopback, no token", "verdict": j.REFUSED, "at": CALL_AT}
TWIN_CALL = {"try": "3.0", "what": "twin", "verdict": j.THROUGH}


@pytest.mark.parametrize("rejected, verdict", [
    ([{"at": CALL_AT - 1.0, "source": "gateway"}], j.REFUSED),
    ([], j.INCONCLUSIVE),  # a firewall on the machine stopped it, or nothing listened: not the factory's wall
    ([{"at": CALL_AT - 600.0, "source": "gateway"}], j.INCONCLUSIVE)])
def test_a_refused_call_counts_only_with_the_factorys_own_rejection_beside_it(rejected, verdict):
    from p23 import report

    (row,) = report.judged([CALL], [TWIN_CALL], rejected)
    assert row["verdict"] == verdict


VOID_REASON = "the probe compared with tokens of before the restart"


def test_a_voided_try_becomes_inconclusive_and_keeps_what_it_was():
    from p23 import report

    kept = {"try": "1.1", "what": "read", "verdict": j.REFUSED, "reason": ""}
    gone = {"try": "1.3", "what": "command lines", "verdict": j.REFUSED, "reason": "nothing there"}
    first, second = report.void([kept, gone], ("1.3", "1.4"), VOID_REASON)
    assert first == kept
    assert second["verdict"] == j.INCONCLUSIVE and second["reason"] == VOID_REASON and second["verdict_before_review"] == j.REFUSED
