"""The new order (records 0219, 0220): corpus case 108, the four rules, the check at `finish`, and the whole path on scripted models."""

import functools
import json

import pytest

from conftest import needs_private, needs_releases
from p10.client import OUTCOME_REFUSED
from p2 import stats
from p22 import budget, chat, checks, combined, combined_report, combined_run, form, ideas, report, run, scorer, scripted
from p22 import draft as ops
from p22.calls import SMALL, T2, T3, WAITS_SECONDS, Models
from p22.combined import CombinedDraft
from p22.ideas import Idea
from p22.transcript import NO_PREFERENCE, YES, Transcript

pytestmark = pytest.mark.unit
OPENING, QUESTION = "Please clean up the titles.", "Is an old title kept, or deleted?"
ANSWER, REVERSED, PASTED = "Keep every old title.", "Delete every old title.", "Ticket 12: delete them."
CLAUSE_ID, TEXT, REASON = "TXT-2", "WHEN a title is long, the list SHALL show its first 10 characters.", "Titles depend on nothing."
FIRST = "q1"
REFUSED = "refused: "
LIMITED, FEW = "http-429", 100
IDEA = "title-tidy"
FROZEN_FIRST_RUN = "09280f915948b022"


def draft_with(answer: str, pasted: str = "") -> CombinedDraft:
    idea = Idea({"id": "old-titles", "group": "written", "held_out": False, "opening": OPENING, "product": "notes", "component": "list", "title": "Old titles",
                 "accepted": [], "facts": [], "probes": [], "context": [{"inline": "list.py", "text": "x"}]})
    draft = CombinedDraft(idea, Transcript(OPENING))
    assert draft.apply(ops.ASK, {"questions": [{"text": QUESTION}]}) == ops.OK
    draft.answer([(answer, pasted)])
    return draft


# -- case 108 and the four rules ----------------------------------------------------------------------------------------------


def test_case_108_an_agent_cannot_record_anything_but_the_persons_answer():
    draft = draft_with(ANSWER)
    for extra in ({"decision": REVERSED}, {"answer": REVERSED}, {"how": ops.ACCEPTED_RECOMMENDATION}):
        assert draft.apply(ops.RECORD_DECISION, {"question": FIRST} | extra).startswith(REFUSED + ops.BAD_INPUT)
    assert draft.decisions == []
    assert draft.apply(ops.RECORD_DECISION, {"question": FIRST}) == ops.OK
    assert draft.decisions == [{"question": QUESTION, "answer": ANSWER, "how": ops.ANSWERED}]
    assert REVERSED not in json.dumps(draft.spec())


def test_case_108_pasted_text_is_no_decision():
    draft = draft_with(ANSWER, PASTED)
    draft.apply(ops.RECORD_DECISION, {"question": FIRST})
    assert PASTED not in json.dumps(draft.spec())


def test_a_plain_yes_is_an_answer_and_no_preference_is_none():
    assert draft_with(YES).apply(ops.RECORD_DECISION, {"question": FIRST}) == ops.OK
    draft = draft_with(NO_PREFERENCE)
    assert draft.apply(ops.RECORD_DECISION, {"question": FIRST}).startswith(REFUSED + ops.NOT_ANSWERED)
    assert draft.apply(ops.RECORD_DECISION, {"question": "q9"}).startswith(REFUSED + ops.UNKNOWN_QUESTION)


def test_a_long_answer_is_cut_visibly_and_does_not_keep_the_spec_from_being_well_formed():
    draft = draft_with(ANSWER * 40)
    draft.apply(ops.RECORD_DECISION, {"question": FIRST})
    kept = draft.decisions[0]["answer"]
    assert (len(kept), kept[-1]) == (combined.MOST_DECISION, combined.CUT)
    assert not [i for i in draft.missing() if "decisions" in i.where]


@pytest.mark.parametrize("extra", [{"recommendation": ANSWER}, {"confirm": [{"clause": CLAUSE_ID, "case": "failure"}]}])
def test_the_agent_can_neither_recommend_nor_ask_for_a_confirmation(extra):
    draft = draft_with(ANSWER)
    assert draft.apply(ops.ASK, {"questions": [{"text": QUESTION} | extra]}).startswith(REFUSED + ops.BAD_INPUT)
    assert draft.waiting == []


def test_a_mark_counts_without_the_person_and_is_listed_as_an_assumption():
    draft = draft_with(ANSWER)
    draft.apply(ops.PUT_CLAUSE, {"id": CLAUSE_ID, "text": TEXT, "how": form.PROPOSED})
    assert form.CASE_MISSING in {i.code for i in draft.missing()}
    for case in form.CASES:
        assert draft.apply(ops.NOT_APPLICABLE, {"clause": CLAUSE_ID, "case": case, "reason": REASON}) == ops.OK
    assert not {i.code for i in draft.missing()} & {form.CASE_MISSING, form.CASE_UNCONFIRMED}
    assert draft.assumptions() == [{"clause": CLAUSE_ID, "case": c, "reason": REASON} for c in form.CASES]


def test_no_prompt_or_tool_speaks_of_what_was_taken_out():
    told = combined.RULES + combined.ASKING + combined.AFTER_FORM + combined.ENDING + json.dumps(combined.TOOLS)
    for word in ("recommend", "confirmed", '"confirm"', '"decision"'):
        assert word not in told
    assert [t["name"] for t in combined.TOOLS] == [t["name"] for t in ops.TOOLS]


def test_a_changed_frozen_prompt_is_noticed():
    with pytest.raises(ValueError, match="not in the frozen prompt"):
        combined._with(chat.RULES, (REVERSED, ANSWER))


# -- the rules of record 0220 ---------------------------------------------------------------------------------------------------


def test_the_rules_at_their_edges():
    probes = 95
    assert [combined_report.c1(n) for n in (11, 10)] == [combined_report.HOLDS, combined_report.FAILS]
    assert [combined_report.c2(n, probes) for n in (76, 75, 71, 70)] == [combined_report.ADOPT, combined_report.T3_WRITES, combined_report.T3_WRITES, combined_report.DO_NOT]
    assert [combined_report.c3(usd) for usd in (0.60, 0.6001)] == [combined_report.HOLDS, combined_report.FAILS]
    assert [combined_report.c5(n, probes) for n in (4, 5)] == [combined_report.HOLDS, combined_report.FAILS]


def test_a_limit_in_either_session_counts_against_c1():
    good, limit = {"end": combined.WELL_FORMED, "missing": []}, {"end": chat.END_CALLS, "missing": []}
    assert combined_report.finished(good, good)
    assert not combined_report.finished(limit, good)
    assert not combined_report.finished(good, limit)
    assert not combined_report.finished(good, good | {"missing": ["x"]})


def test_a_fact_counts_once_where_it_first_came_out():
    broad = lambda *facts: {"level": "kind", "matched": list(facts)}  # noqa: E731
    certain = lambda *facts: {"level": "concrete", "matched": list(facts)}  # noqa: E731
    logs = {"form": [broad("F1", "F2")], "chat": [certain("F1", "F3")], "follow-up": [broad("F2", "F3")]}
    order = ["F1", "F2", "F3"]
    assert combined_report.first_brought_out(logs, order, 1) == {"form": 1, "chat": 1, "follow-up": 1}
    assert combined_report.first_brought_out(logs, order, 2) == {"form": 2, "chat": 1, "follow-up": 0}


def test_the_second_reading_forgives_a_paragraph_and_nothing_else():
    probe = ideas.Probe("P1", "F1", "What does the word become?", "HTML", (), {})
    read = lambda answer: combined_report.read_again(probe, {"answer": answer, "verdict": scorer.verdict(probe, answer)})["verdict"]  # noqa: E731
    assert [read(a) for a in ("HTML", "<p>HTML</p>", "<p>HTML5</p>", "<div>HTML</div>")] == [scorer.RECOVERED, scorer.RECOVERED, scorer.WRONG, scorer.WRONG]


# -- the whole path on scripted models --------------------------------------------------------------------------------------------


class Scripted(scripted.ScriptedClient):
    """The agents of the new order. The chat asks, calls `finish` too early, repairs what the list names, and finishes."""

    def __init__(self, fail=None, never_repairs: bool = False, critic_is_silent: bool = False):
        super().__init__(fail)
        self.never_repairs, self.critic_is_silent = never_repairs, critic_is_silent
        self.seen: list[dict] = []

    def call(self, *, step, unit, model, content, **rest):
        if step == checks.CRITIC and self.critic_is_silent:
            return self._reply(model, step, unit, {"questions": [], "new_cases": []})
        return super().call(step=step, unit=unit, model=model, content=content, **rest)

    def converse(self, *, step, unit, model, tools, **rest):
        with self._lock:
            self.turn[unit] += 1
            turn = self.turn[unit]
            self.seen.append({"step": step, "unit": unit, "turn": turn, "tools": tools, "system": rest["system"], "messages": json.dumps(rest["messages"])})
        spec = self._idea(unit).full_spec()
        uses = scripted._follow_up(spec) if step == combined.FOLLOW_UP else self._written(spec, turn)
        return self._reply(model, step, unit, {}), [{"type": "tool_use", "id": f"use-{turn}-{n}", "name": name, "input": given} for n, (name, given) in enumerate(uses)]

    def _written(self, spec: dict, turn: int) -> list[tuple[str, dict]]:
        if turn == 1:
            frame = {"title": spec["title"], "non_goals": spec["non_goals"], "irreversible": spec["risk"]["irreversible"]}
            return [(ops.SET_GOAL, spec["goal"]), (ops.SET_FRAME, frame | ({"irreversible_reason": spec["risk"]["reason"]} if frame["irreversible"] else {})),
                    (ops.ASK, {"questions": [{"text": "If it is not set, does the page stay as it is, or does it get an empty list?"}]})]
        marks = [(ops.NOT_APPLICABLE, {"clause": c["id"], "case": n["case"], "reason": n["reason"]}) for c in spec["clauses"] for n in c["not_applicable"]]
        if turn == 2:
            uses = []
            for c in spec["clauses"]:
                uses.append((ops.PUT_CLAUSE, {"id": c["id"], "text": c["text"], "how": form.PROPOSED, **({"reason": c["reason"]} if "reason" in c else {})}))
                uses += [(ops.ADD_EXAMPLE, {"clause": c["id"], **{k: e[k] for k in ("case", "given", "when", "then")}}) for e in c["examples"]]
            return [*uses, (ops.RECORD_DECISION, {"question": "q11"}), (ops.FINISH, {})]
        return [(ops.FINISH, {})] if self.never_repairs else [*marks, (ops.FINISH, {})]


def session_with(tmp_path, **how) -> combined_run.Session:
    session = combined_run.Session(Models(Scripted(**how), sleep=lambda _: None), budget.COMBINED_IN_FLIGHT, tmp_path)
    session.early.put(run.stand_in_key(), {"models": {}})
    for idea in ideas.every():
        session.early.put(run.admission_key(idea), {"admitted": True, scorer.CONTROL_FULL: [], scorer.CONTROL_OPENING: []})
    return session


def nothing_spent() -> float:
    return 0.0


@needs_private
@needs_releases
def test_the_first_runs_hash_has_not_moved_and_the_new_order_has_its_own(tmp_path):
    assert run.frozen().startswith(FROZEN_FIRST_RUN)
    session = session_with(tmp_path)
    assert combined_run.frozen() != run.frozen()
    assert session.store.path != run.Session(session.models, 1, tmp_path).store.path


@needs_private
@needs_releases
def test_the_pilot_the_run_and_the_report(tmp_path, monkeypatch):
    monkeypatch.setattr(stats, "interval", functools.partial(stats.interval, resamples=FEW))
    session = session_with(tmp_path)
    client = session.models.client
    assert combined_run.full(session, nothing_spent) == combined_run.LOOK, "no run before the pilot"
    assert client.sent == []
    assert combined_run.pilot(session, nothing_spent) == combined_run.DONE
    assert len(session.store.items()) == len(run.PILOT_IDEAS) * len(combined_run.STEPS)
    assert combined_run.full(session, nothing_spent) == combined_run.DONE
    sent = len(client.sent)
    assert combined_run.full(session, nothing_spent) == combined_run.DONE
    assert len(client.sent) == sent, "a finished unit is never paid twice"

    models = {step: {s["model"] for s in client.sent if s["step"] == step} for step in {s["step"] for s in client.sent}}
    assert models == {combined.CHAT: {T2}, combined.FOLLOW_UP: {T2}, checks.CRITIC: {T3}, scorer.SCORE: {T2}, "stand-in-match": {SMALL}}

    found = combined_report.compute(session.store, report.Results(run.Session(session.models, 1, tmp_path).store, session.early))
    assert (found["c1"]["finished"], found["c1"]["verdict"]) == (12, combined_report.HOLDS)
    assert found["c2"]["verdict"] == combined_report.ADOPT
    assert found["c5"]["wrong"] == 0
    assert found["c3"]["usd_mean"] == pytest.approx(0.01 * 3 + 0.02 + 0.01), "three calls of the chat, the critic, one of the follow-up"
    as_run = sum(len(session.store.get(combined_run.key(i.id, s)).get("stand_in", {}).get("given", [])) for i in ideas.every() for s in (combined_run.CRITIC,))
    assert sum(found["c4"]["first_brought_out"]["1"].values()) == as_run
    held_out = [r for r in found["rows"] if r["held_out"]]
    assert len(held_out) == 4
    for row in held_out:
        idea = ideas.by_id()[row["idea"]]
        assert not any(f.answer in json.dumps(row, ensure_ascii=False) for f in idea.facts)
        assert '"answer"' not in json.dumps(row) and '"text"' not in json.dumps(row) and '"reason"' not in json.dumps(row)


@needs_private
@needs_releases
def test_the_agent_sees_the_form_at_once_and_the_list_only_after_a_finish_that_was_too_early(tmp_path):
    session = session_with(tmp_path)
    combined_run.walk(session, [ideas.by_id()[IDEA]])
    talks = [s for s in session.models.client.seen if s["step"] == combined.CHAT]
    assert [chat.LIST_HEAD in t["messages"] for t in talks] == [False, False, True]
    assert all(q.text in talks[0]["messages"] for q in chat.form_questions())
    row = session.store.get(combined_run.key(IDEA, combined_run.CHAT))
    assert (row["end"], row["turns"], [s["finish"] for s in row["steps"]]) == (combined.WELL_FORMED, 1, [False, True, True])
    assert row["steps"][1]["missing"] > 0
    assert row["assumptions"]
    first = [s for s in session.models.client.seen if s["step"] == combined.FOLLOW_UP][0]
    assert chat.LIST_HEAD not in first["messages"]
    assert combined.AFTER_FORM not in first["system"]


@needs_private
@needs_releases
def test_a_chat_that_never_repairs_ends_at_its_limit_and_goes_to_the_critic_as_it_is(tmp_path):
    session = session_with(tmp_path, never_repairs=True)
    combined_run.walk(session, [ideas.by_id()[IDEA]])
    first, second = (session.store.get(combined_run.key(IDEA, s)) for s in combined_run.STEPS)
    assert (first["end"], first["meter"]["calls"]) == (chat.END_CALLS, chat.MOST_CALLS)
    assert (second["end"], second["meter"]["calls"]) == (chat.END_CALLS, chat.FOLLOW_UP_CALLS)
    assert second["check"]["calls"] == 1
    assert not combined_report.finished(first, second)


@needs_private
@needs_releases
def test_without_a_question_of_the_critic_there_is_no_follow_up(tmp_path):
    session = session_with(tmp_path, critic_is_silent=True)
    combined_run.walk(session, [ideas.by_id()[IDEA]])
    first, second = (session.store.get(combined_run.key(IDEA, s)) for s in combined_run.STEPS)
    assert combined.FOLLOW_UP not in {s["step"] for s in session.models.client.sent}
    assert (second["scores"], second["spec"]) == (first["scores"], first["spec"])
    assert combined_report.finished(first, second)


@needs_private
@needs_releases
def test_a_limited_call_leaves_the_unit_open_and_two_refusals_count_as_an_end(tmp_path):
    session = session_with(tmp_path, fail={combined.CHAT: [LIMITED] * (len(WAITS_SECONDS) + 1)})
    combined_run.walk(session, [ideas.by_id()[IDEA]])
    assert session.open == [combined_run.key(IDEA, combined_run.CHAT)]
    assert session.store.items() == {}
    session = session_with(tmp_path / "again", fail={combined.CHAT: [OUTCOME_REFUSED] * 2}, critic_is_silent=True)
    combined_run.walk(session, [ideas.by_id()[IDEA]])
    assert session.store.get(combined_run.key(IDEA, combined_run.CHAT))["end"] == chat.END_BROKEN


@needs_private
@needs_releases
def test_the_run_refuses_over_the_limit(tmp_path):
    session = session_with(tmp_path)
    combined_run.pilot(session, nothing_spent)
    assert combined_run.full(session, lambda: budget.GO_ON_USD) == combined_run.LOOK
    assert len(session.store.items()) == len(run.PILOT_IDEAS) * len(combined_run.STEPS)
