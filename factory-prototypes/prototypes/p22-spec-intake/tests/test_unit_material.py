"""Free checks 2 and 3, and the planted faults: the test material says what it is meant to say."""

from collections import Counter

import pytest

from conftest import needs_private, needs_releases
from p22 import broken, form, ideas, judge, labels, live, page, planner, run, schema
from p22.transcript import Transcript

pytestmark = pytest.mark.unit
IDEAS = ideas.every()
FAULTS = broken.faults()
SPEC_SCHEMA = schema.load(schema.SPEC)
REFACTORS = {"attr-list-search", "slug-parts"}
FEWEST_FACTS, MOST_FACTS = 6, 10


@pytest.mark.parametrize("idea", IDEAS, ids=lambda i: i.id)
def test_every_full_hidden_spec_is_complete(idea):
    assert form.check(idea.full_spec(), idea.accepted, idea.transcript()) == []


@pytest.mark.parametrize("idea", IDEAS, ids=lambda i: i.id)
def test_every_fact_has_one_probe_and_two_facts_are_not_observed(idea):
    assert FEWEST_FACTS <= len(idea.facts) <= MOST_FACTS
    assert sorted(p.fact for p in idea.probes) == sorted(f.id for f in idea.facts)
    assert sum(f.source != ideas.OBSERVED for f in idea.facts) >= 2


@needs_releases
@pytest.mark.parametrize("idea", IDEAS, ids=lambda i: i.id)
def test_the_context_fits(idea):
    assert 0 < len(idea.context) <= ideas.MAX_CONTEXT_CHARS


@needs_private
def test_the_held_out_ideas_are_the_pinned_ones():
    assert {i.id for i in ideas.held_out()} == set(ideas.held_out_hashes())
    assert len(ideas.every()) == 12


def test_four_copies_of_six_faults_three_for_each_spec():
    assert Counter(f["kind"] for f in FAULTS) == dict.fromkeys(broken.KINDS, 4)
    assert Counter(f["idea"] for f in FAULTS) == {i.id: 3 for i in ideas.public()}
    assert len(broken.cases()) == 33


@pytest.mark.parametrize("fault", FAULTS, ids=lambda f: f["id"])
def test_a_planted_fault_leaves_the_form_valid(fault):
    case = next(c for c in broken.cases() if c.id == fault["id"])
    assert schema.errors(case.spec, SPEC_SCHEMA) == []
    assert fault["place"]["clause"] in {c["id"] for c in case.spec["clauses"]}
    assert all(form.sentence(c) == [] and c["examples"] for c in case.spec["clauses"])


def test_a_fault_that_does_not_match_once_is_an_error():
    spec = ideas.public()[0].full_spec()
    with pytest.raises(broken.DoesNotApply):
        broken.plant(spec, [{"clause": spec["clauses"][0]["id"], "from": "not there", "to": "x"}])


def test_the_third_cut_keeps_the_clean_specs_and_half_of_each_fault():
    kept = Counter(c.kind for c in broken.with_code(broken.cases(), cut=True))
    assert kept[broken.CLEAN] == 8
    assert {kept[k] for k in broken.KINDS} == {2}
    assert len(run.critic_twice(broken.cases())) == 12


def test_p2s_specs_are_in_the_real_format_with_what_does_not_fit():
    found = broken.p2_specs()
    assert len(found) == 8
    for name, entry in found.items():
        assert schema.errors(entry["spec"], SPEC_SCHEMA) == []
        assert entry["does_not_fit"]
        assert (entry["spec"]["kind"] == "refactor") == (name in REFACTORS)


@needs_releases
def test_the_fixed_patterns_pass_the_plan_checks_and_have_a_price():
    for name, entry in broken.p2_specs().items():
        plan = planner.by_pattern(name)
        assert planner.check(plan, name) == []
        assert planner.price(plan, entry["spec"]["product"])["usd"] > 0


@needs_releases
@pytest.mark.parametrize(("change", "code"), [
    (lambda p: p["tasks"].pop(0), planner.NO_TESTS),
    (lambda p: p["tasks"][1]["allowed"].append("tests/x.py"), planner.BUILD_TOUCHES_TESTS),
    (lambda p: p["tasks"][1]["allowed"].append("docs/x.md"), planner.OUTSIDE),
    (lambda p: p["tasks"][0].update(needs=[p["tasks"][1]["id"]]), planner.LOOP),
    (lambda p: p.update(base="0" * 40), planner.WRONG_BASE),
    (lambda p: p["tasks"][1].update(needs=[]), planner.BUILD_BEFORE_TESTS),
    (lambda p: p["tasks"][0].update(requests=["a package"]), planner.REQUEST),
])
def test_the_plan_checks_refuse(change, code):
    plan = planner.by_pattern("abbr-first-only")
    change(plan)
    assert any(line.startswith(code) for line in planner.check(plan, "abbr-first-only"))


@needs_private
def test_the_six_pages_are_pinned_and_complete():
    """Every page passes the form script: what is planted can only be seen by reading."""
    found = judge.pages()
    assert len(found) == judge.PAGES
    for content in found.values():
        transcript = Transcript.from_json(content["transcript"])
        assert form.check(content["spec"], content["accepted"], transcript) == []
        assert not page.render(content["spec"], content["accepted"], transcript).count(page.INCOMPLETE)
    marked = Counter(next(c["origin"]["how"] for c in p["spec"]["clauses"] if c["id"] == p["planted"]) for p in found.values() if p["planted"])
    assert marked == {form.PROPOSED: 2, form.SAID: 2}


def test_the_card_is_the_one_in_git():
    idea = next(i for i in ideas.public() if i.id == live.FIRST_IDEA)
    assert live.CARD.read_text() == live.card(idea)


def test_labels_name_a_question_the_same_way_every_time():
    assert labels.name("a", "b") == labels.name("a", "b") != labels.name("ab", "")
