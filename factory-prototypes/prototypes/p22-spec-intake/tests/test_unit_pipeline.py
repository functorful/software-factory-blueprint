"""Free check 5: the whole pipeline once with scripted models, and what happens when calls fail."""

import functools

import pytest

from conftest import needs_private, needs_releases
from p2 import stats
from p10.client import OUTCOME_REFUSED
from p22 import broken, budget, calls, chat, checks, ideas, labels, person, report, run, scorer, scripted
from p22.calls import Meter, Models, NotAResult

pytestmark = [pytest.mark.unit, needs_private, needs_releases]
LIMITED, WRONG_REQUEST = "http-429", "http-400"
IDEA = "title-tidy"
FEW = 100


@pytest.fixture
def session(tmp_path) -> run.Session:
    return run.Session(Models(scripted.ScriptedClient(), sleep=lambda _: None), 4, tmp_path)


@pytest.fixture
def quick(monkeypatch):
    monkeypatch.setattr(stats, "interval", functools.partial(stats.interval, resamples=FEW))


def nothing_spent() -> float:
    return 0.0


def test_the_pilot_the_run_and_the_report(session, quick, monkeypatch):
    assert run.pilot(session, nothing_spent) == 0
    assert run.full(session, nothing_spent, ()) == 0
    wanted = {k for keys in run.expected().values() for k in keys}
    assert set(session.store.items()) == wanted
    sent = len(session.models.client.sent)
    assert run.full(session, nothing_spent, ()) == 0
    assert len(session.models.client.sent) == sent, "a finished unit is never paid twice"

    results = report.Results(session.store, session.early)
    monkeypatch.setattr(labels, "given", lambda: {k: labels.CATCH for k in labels.every_question(session.store)})
    found = report.compute(results)
    assert found["m1"]["per_arm"][run.DESIGNED]["all"]["recovered"]["value"] == 1.0
    assert found["m1"]["per_arm"][report.OPENING]["all"]["recovered"]["value"] == 0.0
    table = found["m3"]["per_check_and_fault"]
    assert table[f"{run.READ}/{checks.MODEL}"][broken.AGAINST_PRODUCT] == "not shown"
    assert table[run.CRITIC][broken.AGAINST_PRODUCT] == {"caught": 4, "of": 4, "only_differs_from_the_example": 0}
    assert found["m7"][report.AS_RUN]["pattern_at_least_as_good"] == 8
    assert found["m7"][report.REPAIRED]["refused"] == 0


def test_the_run_refuses_without_a_pilot(session):
    assert run.full(session, nothing_spent, ()) == 4
    assert session.models.client.sent == []


def test_the_run_refuses_over_the_limit_and_the_cuts_bring_it_down(session):
    run.pilot(session, nothing_spent)
    whole, cut = run.projection(session.store, budget.GO_ON_USD), run.projection(session.store, budget.GO_ON_USD, run.CUTS)
    assert not whole["may_run"]
    assert cut["total_usd"] < whole["total_usd"]


def test_a_limited_call_is_not_a_result(session):
    session.models.client.fail = {scorer.SCORE: [LIMITED] * (len(calls.WAITS_SECONDS) + 1)}
    one = ideas.public()[:1]
    assert run.admit(session, one) == {one[0].id: {}}
    assert session.early.items() == {}
    assert run.admit(session, one)[one[0].id]["admitted"]


def test_a_request_that_is_wrong_is_not_sent_again_and_again(session):
    session.models.client.fail = {person.OPPOSE: [WRONG_REQUEST]}
    with pytest.raises(NotAResult):
        person.opposed(session.models, Meter(), ideas.public()[0], f"x/{ideas.public()[0].id}", "a?", "b")
    assert len(session.models.client.sent) == 1


def test_a_chat_that_is_declined_twice_ends(session):
    session.models.client.fail = {chat.CHAT: [OUTCOME_REFUSED] * 2}
    out = chat.chat(session.models, ideas.by_id()[IDEA], lambda *_: [], unit=f"x/{IDEA}")
    assert (out.end, out.turns) == (chat.END_BROKEN, 0)


def test_with_the_list_finish_is_not_offered_and_without_it_the_list_is_not_shown(session):
    seen: list[dict] = []
    original = session.models.client.converse
    session.models.client.converse = lambda **k: (seen.append(k), original(**k))[1]
    idea = ideas.by_id()[IDEA]
    stand_in = person.StandIn(idea, session.models, Meter(), f"x/{IDEA}")
    for with_list in (True, False):
        seen.clear()
        chat.chat(session.models, idea, stand_in, unit=f"{with_list}/{IDEA}", with_list=with_list)
        assert any(t["name"] == "finish" for t in seen[0]["tools"]) is not with_list
        assert (chat.LIST_HEAD in str(seen[-1]["messages"])) is with_list
        assert str(seen[-1]["messages"]).count("cache_control") == 2


def test_the_baselines_are_told_nothing_about_the_list(session):
    seen: list[dict] = []
    original = session.models.client.converse
    session.models.client.converse = lambda **k: (seen.append(k), original(**k))[1]
    out = chat.one_prompt(session.models, ideas.by_id()[IDEA], unit=f"x/{IDEA}")
    assert out.end == chat.END_AGENT
    assert chat.LIST_HEAD not in str(seen)
