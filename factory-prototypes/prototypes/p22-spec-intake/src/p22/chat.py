"""The spec chat, the two baselines, and the follow-up after a check (records 0202, 0205)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from p10.client import OUTCOME_OK, text_block
from p22 import draft as ops
from p22 import form
from p22.calls import T3, Meter, Models
from p22.draft import Draft
from p22.ideas import Idea
from p22.state import PROTOTYPE_DIR
from p22.transcript import Question, Transcript

FORM_QUESTIONS = PROTOTYPE_DIR / "form.json"
MOST_TURNS, MOST_CALLS, BASELINE_CALLS, FOLLOW_UP_TURNS, FOLLOW_UP_CALLS = 15, 30, 4, 4, 10
CHAT, ONE_PROMPT, FORM, FOLLOW_UP = "chat", "one-prompt", "form", "follow-up"
END_COMPLETE, END_AGENT, END_TURNS, END_CALLS, END_BROKEN = "script-says-complete", "agent-says-complete", "turns-used-up", "calls-used-up", "cut-off-twice"
END_STUCK, MOST_IDLE = "stuck", 3  # replies in a row without an operation (record 0212)

RULES = """You write a specification for a change in a program, together with the person who wants the change. The specification is what gets built and tested: what is not in it will not happen, and nobody will ask later.

You change the draft only through the tools. A script applies each call and answers `ok` or says what is wrong. You may make many calls in one reply.

What a good specification has:
- A goal, a title, and what is not part of the change.
- Clauses. A clause is one sentence with one SHALL that starts with WHEN, WHILE, WHERE, IF ..., THEN, or the name of the part. It says what the program does, not how. One rule for each clause.
- Examples for each clause: what is given, what happens, and the exact result, quoted letter for letter.
- For each clause, every kind of case has been thought of: boundary (limits, first, last, empty, default), invalid (wrong input), failure (something it depends on fails), abuse (somebody misuses it). Each kind has an example, or is marked as not applicable, with a reason the person has confirmed.
- An origin for each clause: `said` with the person's own words, `proposed` if it came from you, `source` if a file says it.
- No clause that contradicts an accepted clause of the product. To change an accepted clause, use its id and give a reason."""
ASKING = """

How to ask:
- The person has not told you everything. Find out what they forgot to say. They know what they want, and not how the program works inside.
- At most three questions at a time. Ask what changes the result, in plain words, and about certain inputs and situations. Do not ask what the files already answer.
- If you have a recommendation, put it in the field for it.
- You can put several cases marked as not applicable to the person in one question.
- Never decide silently. What the person has not decided is a question, or a clause marked `proposed`.
- Write down what an answer settles before you ask the next question."""
WITH_LIST = """

After each of your replies a script checks the draft and tells you what is missing. When nothing is missing, the specification is complete and the chat ends."""
WITHOUT_LIST = """

Call `finish` when the specification is complete."""
ALONE = """

You cannot ask anything. Write the whole specification from what you have, then call `finish`."""
AFTER_CHECK = """

This specification was written in an earlier chat. Now a check has read it and has questions. Settle each of them: from the person's words if they answer it, by asking the person if they do not. Improve the clauses and examples where a question shows a gap or two readings. Leave alone what is clear. Then call `finish`."""
NUDGE = "Nothing changed. Use the tools: change the draft, ask the person, or end as you were told."
LIST_EMPTY = "The script finds nothing missing. Write down what the last answers settle; then the specification is complete."
LIST_HEAD = "The script finds this missing:"
CLOSING_REFUSED = "refused: not complete yet"


@dataclass
class Outcome:
    draft: Draft
    end: str
    meter: Meter
    steps: list[dict] = field(default_factory=list)  # one per call: what is missing after it, operations refused
    turns: int = 0
    unasked: int = 0

    def row(self) -> dict:
        questions = [q for t in self.draft.transcript.turns.values() for q in t.questions]
        return {"end": self.end, "turns": self.turns, "questions": len(questions), "unasked": self.unasked, "steps": self.steps, "meter": self.meter.row(),
                "spec": self.draft.spec(), "transcript": self.draft.transcript.to_json(), "missing": [i.line() for i in self.draft.missing()],
                "words_to_read": sum(len(f"{q.text} {q.recommendation}".split()) for q in questions)}


def load_draft(idea: Idea, row: dict) -> Draft:
    """The draft of a stored chat, open again."""
    spec = json.loads(json.dumps(row["spec"]))
    return Draft(idea, Transcript.from_json(row["transcript"]), title=spec["title"], goal=spec["goal"], non_goals=spec["non_goals"],
                 irreversible=spec["risk"].get("reason", ""), clauses=spec["clauses"], decisions=spec["decisions"], open_questions=spec["open_questions"])


def briefing(idea: Idea) -> str:
    accepted = "\n".join(f"{name}: {text}" for name, text in idea.accepted.items())
    sources = "\n".join(f"{s['id']}: {s['handle']}" for s in idea.sources())
    return (f"The product: {idea.product}. The part: {idea.component}.\n\nAccepted clauses of the product:\n{accepted}\n\n"
            f"Files as they are before the change ({sources.replace(chr(10), ', ')}):\n{idea.context}")


def first_message(idea: Idea) -> str:
    return f"{briefing(idea)}\n\nThe person wrote (turn-1):\n{idea.opening}"


def missing_text(items: list[form.Item]) -> str:
    return "\n".join([LIST_HEAD, *(f"- {i.line()}" for i in items)]) if items else LIST_EMPTY


def _talk(models: Models, meter: Meter, draft: Draft, person, *, step: str, unit: str, model: str, system: str, opening: str, tools: list[dict],
          guided: bool, script_ends: bool, most_turns: int, most_calls: int) -> Outcome:
    """The loop. `guided`: the agent sees the script's list. `script_ends`: the chat ends when that list is empty after a reply;
    otherwise when the agent calls `finish`, which with `guided` counts only when the list is empty."""
    out = Outcome(draft, END_CALLS, meter)
    messages = [{"role": "user", "content": [text_block(opening + (f"\n\n{missing_text(draft.missing())}" if guided else ""))]}]
    broken = idle = 0
    for _ in range(most_calls):
        reply, blocks = models.converse(meter, step=step, unit=unit, model=model, system=system, messages=messages, tools=tools)
        if reply.outcome != OUTCOME_OK or not blocks:
            broken += 1
            if broken == 2:
                out.end = END_BROKEN
                break
            continue
        uses = [b for b in blocks if b.get("type") == "tool_use"]
        idle = 0 if uses else idle + 1
        results = {b["id"]: draft.apply(b["name"], b.get("input") or {}) for b in uses}
        items = draft.missing()
        out.steps.append({"missing": len(items), "codes": sorted({i.code for i in items}), "operations": len(uses),
                          "refused": [r.removeprefix("refused: ").split(":")[0] for r in results.values() if not r.startswith(ops.OK)]})
        if (script_ends and not items) or (draft.finished and not (guided and items)):
            out.end = END_COMPLETE if script_ends else END_AGENT
            out.unasked, draft.waiting = len(draft.waiting), []
            draft.close()
            break
        if idle == MOST_IDLE:
            out.end = END_STUCK
            break
        if draft.finished:
            draft.finished = False
            results |= {b["id"]: CLOSING_REFUSED for b in uses if b["name"] == ops.FINISH}
        messages.append({"role": "assistant", "content": blocks})
        if draft.waiting:
            if out.turns == most_turns:
                out.end, out.unasked, draft.waiting = END_TURNS, len(draft.waiting), []
                break
            asked = list(draft.waiting)
            turn = draft.answer(person(asked, {c["id"]: c["text"] for c in draft.clauses}))
            out.turns += 1
            heard = "\n".join(f"{q.id}: {q.answer}" + (f"\n(pasted by the person: {q.pasted})" if q.pasted else "") for q in asked)
            results |= {b["id"]: f"{turn.id}. The person answered:\n{heard}" for b in uses if b["name"] == ops.ASK and results[b["id"]] == ops.OK}
        content: list[dict] = [{"type": "tool_result", "tool_use_id": key, "content": text} for key, text in results.items()]
        if guided:
            content.append(text_block(missing_text(draft.missing())))
        elif not content:
            content.append(text_block(NUDGE))
        messages.append({"role": "user", "content": content})
    return out


def chat(models: Models, idea: Idea, person, *, unit: str, model: str = T3, with_list: bool = True) -> Outcome:
    """The spec chat. With the list, the script ends it; without, the agent does."""
    tools = [t for t in ops.TOOLS if not (with_list and t["name"] == ops.FINISH)]
    return _talk(models, Meter(), Draft(idea, Transcript(idea.opening)), person, step=CHAT, unit=unit, model=model,
                 system=RULES + ASKING + (WITH_LIST if with_list else WITHOUT_LIST), opening=first_message(idea), tools=tools,
                 guided=with_list, script_ends=with_list, most_turns=MOST_TURNS, most_calls=MOST_CALLS)


def _write_alone(models: Models, draft: Draft, step: str, unit: str, extra: str) -> Outcome:
    tools = [*ops.WRITING, next(t for t in ops.TOOLS if t["name"] == ops.FINISH)]
    return _talk(models, Meter(), draft, None, step=step, unit=unit, model=T3, system=RULES + ALONE, opening=first_message(draft.idea) + extra,
                 tools=tools, guided=False, script_ends=False, most_turns=0, most_calls=BASELINE_CALLS)


def one_prompt(models: Models, idea: Idea, *, unit: str) -> Outcome:
    return _write_alone(models, Draft(idea, Transcript(idea.opening)), ONE_PROMPT, unit, "")


def form_questions() -> list[Question]:
    return [Question(f"q{n}", q["text"]) for n, q in enumerate(json.loads(FORM_QUESTIONS.read_text())["questions"], 1)]


def filled_form(models: Models, idea: Idea, person, *, unit: str) -> Outcome:
    draft = Draft(idea, Transcript(idea.opening))
    draft.waiting = form_questions()
    turn = draft.answer(person(draft.waiting))
    text = "\n".join(f"{q.id}, asked: {q.text}\n{q.id}, answered: {q.answer}" for q in turn.questions)
    return _write_alone(models, draft, FORM, unit, f"\n\nThen the person filled in a form ({turn.id}):\n{text}")


def follow_up(models: Models, draft: Draft, person, questions: list[str], *, unit: str) -> Outcome:
    """A new session with the draft, the person's words so far, and what a check asked (0202)."""
    listed = "\n".join(f"{n}. {q}" for n, q in enumerate(questions, 1))
    opening = (f"{briefing(draft.idea)}\n\nWhat the person said so far:\n{draft.transcript.said()}\n\nThe draft:\n{json.dumps(draft.spec(), ensure_ascii=False)}\n\n"
               f"The questions of the check:\n{listed}")
    draft.closed = draft.finished = False
    return _talk(models, Meter(), draft, person, step=FOLLOW_UP, unit=unit, model=T3, system=RULES + ASKING + AFTER_CHECK, opening=opening, tools=ops.TOOLS,
                 guided=True, script_ends=False, most_turns=FOLLOW_UP_TURNS, most_calls=FOLLOW_UP_CALLS)
