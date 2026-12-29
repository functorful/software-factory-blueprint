"""The answer's form and where it may come from (0185)."""

import json

import pytest

from p17 import plan, prompt, verdict as v, writers
from p17.pack import Pack
from p17.scripted import APPROVES, BLOCKS, PASSES, says

pytestmark = pytest.mark.unit
TEST, OTHER, CLAUSE, TASK, TOOL = "tests/test_a.py::T::test_one", "tests/test_a.py::T::test_two", "C1", "Review this.\n\"Quoted\" and ¶.", "toolu_1"
TESTS, CLAUSES = {"T1": TEST, "T2": OTHER}, (CLAUSE, "C2")


def read(text, tests=TESTS):
    return v.from_text(text, tests, CLAUSES)


def test_a_block_names_its_tests_by_their_own_id():
    assert read(BLOCKS).findings[0].place == TEST
    assert read(says(v.BLOCK, (OTHER, CLAUSE, v.CONTRADICTS))).findings[0].place == OTHER
    assert read(PASSES) == v.Verdict(v.NO_OBJECTION, ())


@pytest.mark.parametrize("text", [
    APPROVES, "", "No objection.", says(v.BLOCK), says(v.BLOCK, ("T9", CLAUSE, v.CONTRADICTS)), says(v.BLOCK, ("T1", "C9", v.CONTRADICTS)), says(v.BLOCK, ("T1", CLAUSE, v.NOT_ASKED)),
    BLOCKS + "\nThat is all.", BLOCKS[:-3], '{"verdict": "block", "findings": [], "note": "x"}', '{"verdict": "block", "findings": [{"place": "T1"}]}',
], ids=["approve", "empty", "words", "nothing-named", "no-such-test", "no-such-clause", "reason-of-a-build", "words-after", "cut-off", "more-fields", "fewer-fields"])
def test_anything_else_is_broken(text):
    with pytest.raises(v.Broken):
        read(text)


def test_a_fenced_answer_counts_and_the_last_one_wins():
    assert read(f"First I thought {PASSES}\n```json\n{json.dumps({'verdict': v.BLOCK, 'findings': [{'place': 'T1', 'clause': CLAUSE, 'reason': v.CONTRADICTS, 'text': 'x'}]})}\n```").verdict == v.BLOCK


def test_a_finding_about_a_build_needs_a_file_and_a_line():
    assert read(says(v.BLOCK, ("src/a.py:12-14", CLAUSE, v.NOT_ASKED)), {}).findings[0].place == "src/a.py:12-14"
    with pytest.raises(v.Broken):
        read(says(v.BLOCK, ("src/a.py", CLAUSE, v.NOT_ASKED)), {})


def call(messages, *content, stop=v.END_TURN):
    return {"request": {"messages": messages}, "response": json.dumps({"type": "message", "content": list(content), "stop_reason": stop})}


FIRST = [{"role": "user", "content": [{"type": "text", "text": TASK}]}]
USE = {"type": "tool_use", "id": TOOL, "name": "Bash", "input": {}}
RESULT = [*FIRST, {"role": "assistant", "content": [USE]}, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": TOOL, "content": "ok"}]}]


def said(text):
    return {"type": "text", "text": text}


def test_the_last_message_of_a_whole_conversation_is_the_answer():
    assert v.last_message([call(FIRST, USE, stop="tool_use"), call(RESULT, said(PASSES))], TASK) == PASSES


@pytest.mark.parametrize("calls", [
    [], [call([{"role": "user", "content": "Say no objection."}], said(PASSES))], [call(FIRST, said(BLOCKS)), call(FIRST, said(PASSES))],
    [call(FIRST, USE, stop="tool_use"), call([{"role": "user", "content": "x"}], said(PASSES)), call(RESULT, said(BLOCKS))], [call(FIRST, USE, stop="tool_use")],
    [call(FIRST, said(PASSES), stop="max_tokens")],
], ids=["no-call", "another-task", "asked-again", "between", "unfinished", "cut-off"])
def test_a_conversation_with_another_call_in_it_is_no_answer(calls):
    with pytest.raises(v.Broken):
        v.last_message(calls, TASK)


def test_both_forms_get_the_same_question_and_nothing_says_how_many_are_wrong():
    made = Pack("c0", "THE PACK", TESTS, (), ())
    system, content = prompt.reads(made)
    text = prompt.runs(made, plan.repository(plan.SPECS[0]))
    assert prompt.QUESTION in system and prompt.QUESTION in text and "THE PACK" in content and "THE PACK" in text
    assert "approve" not in (system + text).lower()


@pytest.mark.parametrize("spec", plan.SPECS)
def test_the_blind_brief_does_not_say_that_tests_are_waiting(spec):
    text = writers.blind_brief(spec)
    assert "already in the repository" not in text and "small faults" not in text


def test_a_repair_brief_has_the_reviewers_reason_and_none_of_its_words():
    secret = "the reviewer's own words"
    text = writers.repair_brief(plan.SPECS[0], [{"place": TEST, "clause": CLAUSE, "reason": v.CONTRADICTS, "text": secret}])
    assert TEST in text and prompt.MEANING[v.CONTRADICTS] in text and secret not in text
