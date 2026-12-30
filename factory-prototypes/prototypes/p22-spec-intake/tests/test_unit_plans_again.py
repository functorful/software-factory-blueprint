"""Plans the answer's schema spoiled are judged a second time, without hiding what the planner got wrong (record 0215)."""

import copy

import pytest

from p22 import planner, report

pytestmark = pytest.mark.unit
SPEC, OUTSIDE_PATH, NOTE_LIMIT = "abbr-first-only", "docs/x.md", 600


def as_the_run_left_it() -> dict:
    """A good plan with an empty `spec` and ids in capitals."""
    plan = copy.deepcopy(planner.by_pattern(SPEC))
    plan["spec"] = {}
    for task in plan["tasks"]:
        task.update(id=task["id"].upper(), needs=[n.upper() for n in task["needs"]])
        if "tests_from" in task:
            task["tests_from"] = task["tests_from"].upper()
    return plan


def test_the_repair_gives_back_the_plan_and_leaves_the_stored_one_alone():
    stored = as_the_run_left_it()
    assert planner.check(stored, SPEC)
    assert report.repaired(stored, SPEC) == planner.by_pattern(SPEC)
    assert stored == as_the_run_left_it()


@pytest.mark.parametrize(("spoil", "code"), [
    (lambda p: p["tasks"][1]["allowed"].append(OUTSIDE_PATH), planner.OUTSIDE),
    (lambda p: p["tasks"][1].update(needs=[]), planner.BUILD_BEFORE_TESTS),
    (lambda p: p["tasks"][0].update(note="x" * (NOTE_LIMIT + 1)), planner.FORM),
])
def test_what_the_planner_got_wrong_stays_refused(spoil, code):
    plan = as_the_run_left_it()
    spoil(plan)
    assert any(line.startswith(code) for line in planner.check(report.repaired(plan, SPEC), SPEC))
