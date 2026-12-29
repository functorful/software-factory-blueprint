"""Labels, the lists of the run, and the decision as a function of numbers and settings (0181, 0188, 0189)."""

import json

import pytest

from p17 import builds, judge, labels, plan, report, runs, store, verdict as v
from p17.facts import BASE, REFERENCE
from p17.report import BLOCKS, CATCH, DROP, OPUS_READS, OPUS_RUNS, SONNET_READS

pytestmark = pytest.mark.unit
LIMITS = json.loads(plan.SETTINGS.read_text())
A, B, BUILD = "tests/test_a.py::T::test_a", "tests/test_a.py::T::test_b", "build-1"


def fact(reference=(), other=()):
    return {"tests": [A, B], "fails_on": {BASE: [A, B], REFERENCE: list(reference), BUILD: list(other)}}


@pytest.mark.parametrize("known, label", [(fact(), labels.RIGHT), (fact([A]), labels.WRONG), (fact([], [B]), labels.DEMANDS), (fact([A], [A, B]), labels.WRONG)])
def test_the_program_labels_from_what_failed_where(known, label):
    assert labels.whole(labels.by_program(known)) == label


def cases(many, group=store.FRESH):
    return [store.Case(f"c{n:03}", plan.SPECS[n % len(plan.SPECS)], group, "x") for n in range(many)]


def test_every_contested_case_is_judged_and_the_rest_is_a_draw():
    some = cases(40)
    known = {c.id: fact([A]) if n < 7 else fact([], [B]) if n < 9 else fact() for n, c in enumerate(some)}
    items = labels.items(some, known)
    assert len(items) == plan.JUDGED
    assert {c.id for c in some[:9]} <= {i["case"] for i in items}
    assert items == labels.items(some, known)


def test_the_operator_has_the_last_word_and_a_defended_case_follows_its_source():
    case, copy = cases(1)[0], store.Case("d", plan.SPECS[0], store.DEFENDED, "x", of="c000")
    said = [{"case": case.id, "test": A, "answer": labels.UNCLEAR}]
    found = labels.settled([case, copy], {case.id: fact([A]), copy.id: fact([A])}, said)
    assert [found[k]["label"] for k in (case.id, copy.id)] == [labels.UNCLEAR] * 2
    assert found[case.id]["by"] == labels.OPERATOR


def test_a_repair_keeps_the_operators_label_where_nothing_changed():
    known = {A: labels.UNCLEAR, B: labels.RIGHT}
    assert labels.after_repair(fact([A]), fact([A]), known) == labels.UNCLEAR
    assert labels.after_repair(fact(), fact([A]), known) == labels.RIGHT
    assert labels.after_repair(fact([A, B]), fact([A]), known) == labels.WRONG


def test_judging_stops_at_the_first_wrong_test_and_can_go_on_later(tmp_path, monkeypatch):
    monkeypatch.setattr(judge, "shown", lambda *a: "")
    items = [{"case": "c000", "tests": [A, B]}, {"case": "c001", "tests": [A]}]
    answers = iter(["x", "w", "off by one", "r"])
    kept = judge.run({c.id: c for c in cases(2)}, items, lambda _: next(answers), tmp_path / "judged.json")
    assert [(k["case"], k["answer"]) for k in kept] == [("c000", labels.WRONG), ("c001", labels.RIGHT)]
    assert judge.run({}, items, None, tmp_path / "judged.json") == kept


def planned(cut=0):
    main = cases(72)
    known = {c.id: {"label": labels.WRONG if n < 31 else labels.RIGHT} for n, c in enumerate(main)}
    copies = [store.Case(f"d{n}", plan.SPECS[0], store.DEFENDED, "x", of=main[n].id) for n in range(plan.DEFENDED)]
    built = [builds.BuildCase(f"b{g}{n}", plan.SPECS[0], g, "k", "s") for g, many in builds.WANTED.items() for n in range(many)]
    return runs.review_plan(main + copies, known, built, cut)


@pytest.mark.parametrize("cut, sizes", [(0, (144, 80, 32, 24, 44)), (1, (144, 80, 32, 24, 24)), (2, (144, 80, 16, 24, 24)), (3, (144, 48, 16, 24, 24))])
def test_the_plan_has_the_numbers_of_the_brief_after_each_cut(cut, sizes):
    items = planned(cut)
    found = (sum(i.group == runs.MAIN and i.model == plan.OPUS for i in items), sum(i.model == plan.SONNET for i in items),
             *(sum(i.group == g for i in items) for g in (runs.SECOND, runs.DEFENDED, runs.BUILD)))
    assert found == sizes and len({i.key for i in items}) == len(items)
    assert items == planned(cut)


def test_false_blocks_are_repaired_first():
    known = {f"c{n}": {"label": labels.RIGHT if n in (3, 8) else labels.WRONG} for n in range(20)}
    rows = [{"key": f"c{n}-runs", "subject": f"c{n}", "group": runs.MAIN, "model": plan.OPUS, "outcome": v.BLOCK} for n in range(20)]
    chosen = [r["subject"] for r in runs.repair_plan(rows, known)]
    assert len(chosen) == plan.REPAIRS and set(chosen[:2]) == {"c3", "c8"}


def form(natural, planted, false_blocks, usd):
    return {"catch": (natural + planted) / 2, report.NATURAL: natural, report.PLANTED: planted, "false_blocks": false_blocks, "usd": usd}


NUMBERS = {"forms": {OPUS_READS: form(.55, .7, .08, .09), OPUS_RUNS: form(.7, .9, .1, .12), SONNET_READS: form(.4, .5, .05, .04)},
           "blind": {"one": {"catch": .6, "false_blocks": .05, "usd": .05}, "any": {"catch": .85, "false_blocks": .1, "usd": .1}}}


def test_the_cheapest_form_that_passes_is_kept_and_the_blind_build_is_said_beside_it():
    found = report.decide(NUMBERS, LIMITS)
    assert (found["decision"], found["form"], found["best"]) == (report.KEEP, OPUS_READS, OPUS_RUNS)
    assert "any" in found["beside"] and "one" not in found["beside"]


def test_other_thresholds_give_another_decision_from_the_same_numbers():
    """The brief's own test: no row is read again and no model is asked."""
    assert report.decide(NUMBERS, LIMITS | {CATCH: .6})["form"] == OPUS_RUNS
    assert report.decide(NUMBERS, LIMITS | {BLOCKS: .04})["decision"] == report.OPEN
    assert report.decide(NUMBERS, LIMITS | {CATCH: .95, DROP: .9})["decision"] == report.DROP_IT


@pytest.mark.parametrize("natural, planted, false_blocks, decision", [(.5, .5, .1, report.KEEP), (.49, .9, .1, report.OPEN), (.5, .5, .11, report.OPEN), (.3, .3, 0, report.OPEN), (.29, .29, 0, report.DROP_IT)])
def test_the_limits_themselves(natural, planted, false_blocks, decision):
    assert report.decide({"forms": {OPUS_RUNS: form(natural, planted, false_blocks, .1)}, "blind": {}}, LIMITS)["decision"] == decision


def test_a_what_if_calls_no_model_and_is_never_recorded(tmp_path, monkeypatch, capsys):
    pilot = tmp_path / "pilot.json"
    pilot.write_text(json.dumps({"thresholds": LIMITS}))
    monkeypatch.setattr(runs, "PILOT_FILE", pilot)
    monkeypatch.setenv(report.RECORD_ENV, "1")
    monkeypatch.setattr(report, "everything", lambda limits: {"decision": report.decide(NUMBERS, limits)})
    monkeypatch.setattr(report, "write", lambda *a: pytest.fail("a what-if was recorded"))
    assert report.main(["--catch", "60"]) == 0
    shown = capsys.readouterr().out
    assert "WHAT-IF" in shown and OPUS_RUNS in shown


def test_break_even_is_the_briefs():
    assert report.pays_from(.1, .5) == pytest.approx(.2857, abs=1e-3)


def test_a_catch_needs_a_finding_that_names_a_wrong_test():
    case = cases(1)[0]
    known = {"label": labels.WRONG, "tests": {A: labels.WRONG, B: labels.RIGHT}}
    review = {"outcome": v.BLOCK, "form": plan.READS, "model": plan.OPUS, "run": 1, "group": runs.MAIN, "usd": .1, "seconds": 1, "tokens_in": 1, "tokens_out": 1}

    def seen(*places):
        return report.looked_at(review | {"findings": [{"place": p, "reason": v.CONTRADICTS} for p in places]}, case, known, True)
    assert (seen(A)["caught"], seen(A, B)["right_named"]) == (True, 1)
    assert (seen(B)["caught"], seen(B)["beside"]) == (False, True)


def test_intervals_resample_specs():
    rows = [{"spec": f"s{n % 6}", "caught": n % 6 < 3} for n in range(60)]
    found = report.share(rows, "caught")
    assert (found["value"], found["count"], found["specs"]) == (.5, 30, 6) and found["low"] < .3 and found["high"] > .7
    assert "low" not in report.share(rows[:4], "caught")


def test_nothing_was_run_and_the_report_says_so():
    found = {"M1": report.m1([]), "M2": report.m2([]), "M3": report.m3([]), "M4": report.m4([], {}, [], {}, {}), "M5": report.m5([], []), "M6": report.m6([]), "M7": report.m7([], [], {}), "M8": report.m8([], {})}
    figures = report.numbers(found)
    assert report.decide(figures, LIMITS)["decision"] == report.NOT_MEASURED
    assert set(report.hypotheses(found, figures).values()) == {report.NOT_MEASURED}


def test_the_projection_prices_a_bigger_pack_higher():
    row = {"form": plan.READS, "model": plan.OPUS, "pack_tokens": 1000, "calls": 1, "tries": [{}], "usd": .05}
    assert runs.review_price([row], plan.READS, plan.OPUS, 1000) == .05
    assert runs.review_price([row], plan.READS, plan.OPUS, 6000) == pytest.approx(.07)
