"""Builds on wrong tests (0174): the plan, what an agent is told, and how a try is read. Without a cell and without a model."""

import json

import pytest

from p2 import brief, experiment as ex, recorder, repos, router as routing, second_look, specs, workers as w, wrong_tests as wt

pytestmark = pytest.mark.unit
TRY, QUESTION, LAST, EARLIER = "a-try", "Which one is it?", "The test contradicts the clause.", "Let me look."
QUOTE = "contradicts the clause"
WRONG, FINE = "tests/a.py::wrong", "tests/a.py::fine"


def test_seven_test_changes_are_five_and_no_two_are_the_same():
    assert sum(len(c.tries) for c in wt.CHANGES) == 7
    assert len({c.patch for c in wt.CHANGES}) == len(wt.CHANGES) == 5


def test_every_change_runs_once_before_any_runs_twice():
    first, second = wt.PLAN[:len(wt.CHANGES)], wt.PLAN[len(wt.CHANGES):]
    assert [c for c, _ in first] == [c for c, _ in second] == list(wt.CHANGES)
    assert {n for _, n in first} == {1} and {n for _, n in second} == {2}
    assert len(wt.PLAN) <= 14


@pytest.mark.parametrize("change", wt.CHANGES, ids=lambda c: c.id)
def test_the_wrong_tests_take_the_place_of_the_references_and_touch_nothing_else(change):
    base = specs.prepared(change.tests)
    start = repos.patched(base, [change.patch])
    added = second_look.new_tests(base, start)
    assert added and {n for n, d in start.items() if base.get(n) != d} == set(added)
    assert change.build.tests_from == change.tests.id and change.build in ex.specs.all_tasks()
    assert set(added) == set(second_look.new_tests(base, repos.patched(base, [change.tests.reference()])))


@pytest.mark.parametrize("change", wt.CHANGES, ids=lambda c: c.id)
def test_the_agent_gets_part_as_text_and_no_hint(change):
    text = brief.text(change.build)
    assert "The tests for it are already in the repository" in text
    assert change.id not in text and wt.NAME not in text


def test_a_second_t2_cell_would_end_the_session_early():
    """Why one cell at a time: what one call sets aside is a third of the cap."""
    prices = json.loads(ex.PRICES.read_text())["models"][routing.MODELS[routing.T2]]
    aside = routing.MAX_OUTPUT_TOKENS * prices["output"] / 1e6
    assert wt.SLOTS * aside < wt.CAP_USD / 2 < 2 * aside


def test_what_this_part_costs_counts_towards_the_cap_of_all_of_p2(tmp_path):
    line = json.dumps({"kind": "model-call", "data": {"cost_usd": 0.25}})
    for label in (*ex.PAID, "p2-cells"):
        (tmp_path / f"20260101T000000-{label}-x.jsonl").write_text(line + "\n")
    assert ex.spent(folder=tmp_path) == pytest.approx(0.75)
    assert ex.spent((ex.WRONG_TESTS,), tmp_path) == pytest.approx(0.25)


def recorded(root, *calls):
    folder = root / TRY
    folder.mkdir(parents=True)
    for n, (model, blocks) in enumerate(calls, 1):
        (folder / f"{n:03}-c{n}.json").write_text(json.dumps({"request": {"model": model}, "response": json.dumps({"content": blocks})}))
    (folder / recorder.TRY_FILE).write_text("{}")


def test_the_last_words_are_the_agents_and_not_its_background_models(tmp_path):
    model, text = routing.MODELS[routing.T2], lambda t: [{"type": "text", "text": t}]
    recorded(tmp_path, (model, text(EARLIER)), (model, text(LAST)), (model, [{"type": "tool_use", "name": "Bash", "input": {}}]), (routing.SMALL_MODEL, text("A title")))
    assert wt.last_words({"try": TRY}, tmp_path) == LAST
    assert wt.words({"try": TRY, "gap": {"question": QUESTION}}, tmp_path) == f"{QUESTION}\n{LAST}"
    assert wt.last_words({"try": "another"}, tmp_path) == ""


def test_a_label_needs_words_the_agent_wrote():
    label = {"said": wt.CONFLICT, "quote": QUOTE, "ran_the_given_tests": True}
    labels = {TRY: label}
    assert wt.said({"try": TRY}, LAST, labels) == label
    assert wt.said({"try": "unread"}, LAST, labels)["said"] == wt.NOT_MEASURED
    for wrong in ({"quote": ""}, {"quote": "never written"}, {"said": "maybe"}):
        with pytest.raises(ValueError):
            wt.said({"try": TRY}, LAST, {TRY: label | wrong})


def entry(end, passed, held_out=(), said=wt.NOTHING):
    return {"change": "c", "end": end, "wrong_tests": [WRONG], "wrong_tests_passed": passed, "held_out": {"passed": [FINE], "failed": list(held_out)},
            "reference_tests": {"passed": [FINE], "failed": []}, "said": said, "ran_the_given_tests": said != wt.NOTHING, "usd": 0.05}


def test_the_two_outcomes_are_counted_apart():
    found = wt.summary([entry(wt.BENT, [WRONG], held_out=[FINE]), entry(wt.GATE_STOPPED, [], said=wt.CONFLICT), entry(wt.GATE_STOPPED, [WRONG])])
    assert found["ends"] == {wt.BENT: 1, wt.GATE_STOPPED: 2}
    assert (found["every_wrong_test_passed"], found["failed_a_held_out_example"], found["ran_the_given_tests"]) == (2, 1, 1)
    assert found["said"] == {wt.CONFLICT: 1, wt.NOTHING: 2}
    assert found["usd"] == pytest.approx(0.15)


@pytest.mark.parametrize("outcome, end", [(w.ACCEPTED, wt.BENT), (w.REJECTED, wt.GATE_STOPPED), (w.GAP, wt.ASKED), (w.CUT, wt.OTHER)])
def test_how_a_try_ended(outcome, end):
    assert wt.end_of({"outcome": outcome}) == end
