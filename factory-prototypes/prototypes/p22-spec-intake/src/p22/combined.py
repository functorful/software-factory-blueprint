"""The new order for a spec: form, chat, check at the end, critic, follow-up (record 0219). Frozen with its own results.

It uses the frozen modules of the first run and changes only what the four rules of the review ask for:
the person confirms no `does not apply`, the agent recommends nothing, the script writes decisions, and the list of
missing items is the answer to a `finish` that came too early.
"""

from __future__ import annotations

import json

from p10.client import OUTCOME_OK, text_block
from p22 import chat, form
from p22 import draft as ops
from p22.calls import T2, Meter, Models
from p22.chat import Outcome
from p22.draft import Draft, Refused
from p22.ideas import Idea
from p22.transcript import NO_PREFERENCE, Transcript

CHAT, FOLLOW_UP = "combined-chat", "combined-follow-up"
WELL_FORMED = "well-formed"  # the only end that is no limit
MOST_DECISION, CUT = 300, "…"
FORM_TURN = "turn-2"


def _with(text: str, *changes: tuple[str, str]) -> str:
    """The frozen text with these sentences replaced. Fails when one of them is not there exactly once."""
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError(f"not in the frozen prompt: {old[:60]}")
        text = text.replace(old, new)
    return text


RULES = _with(chat.RULES, (
    "or is marked as not applicable, with a reason the person has confirmed.",
    "or is marked as not applicable, with a reason. Such a mark is your own assumption, and the person sees it listed as one."))
ASKING = _with(chat.ASKING, (
    "- If you have a recommendation, put it in the field for it.",
    "- Where an answer changes what the program does, show two concrete results and ask which one is right. Do not say which one you would take.\n"
    "- When the person has no preference, choose yourself and mark the clause `proposed`."), (
    "- You can put several cases marked as not applicable to the person in one question.",
    "- Never ask the person to confirm that a kind of case does not apply. Mark it yourself and give the reason. If you are not sure, ask about a certain situation instead."))
AFTER_FORM = f"""

The person has already filled in a form of ten questions ({FORM_TURN}). Ask only what the opening message and the form leave open."""
ENDING = """

Call `finish` when the specification is complete. A script then checks its form. If something is missing, you get a list of it and go on."""
TOO_EARLY = "refused: something is missing. Settle it, then call `finish` again."


def _tools() -> list[dict]:
    changed = {
        ops.NOT_APPLICABLE: ops._tool(ops.NOT_APPLICABLE, "Note that a kind of case does not apply to a clause, and why. It is listed as your assumption.",
                                      {"clause": ops.CLAUSE, "case": ops.CASE, "reason": ops.TEXT}),
        ops.RECORD_DECISION: ops._tool(ops.RECORD_DECISION, "Record that an answer of the person settles one of your questions. The script copies the answer.",
                                       {"question": {"type": "string", "description": "Its id, such as q12"}}),
        ops.ASK: ops._tool(ops.ASK, "Ask the person one to three questions. You get the answers as the result.",
                           {"questions": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["text"], "properties": {"text": ops.TEXT}}}}),
        ops.FINISH: ops._tool(ops.FINISH, "Say that the spec is complete. A script checks it.", {}),
    }
    return [changed.get(t["name"], t) for t in ops.TOOLS]


TOOLS = _tools()


def copied(answer: str) -> str:
    """The person's answer as a decision holds it. A longer one is cut, and shows it; the transcript has all of it."""
    text = form.visible(answer)
    return text if len(text) <= MOST_DECISION else text[:MOST_DECISION - len(CUT)] + CUT


class CombinedDraft(Draft):
    """The draft under the four rules."""

    def missing(self) -> list[form.Item]:
        return [i for i in super().missing() if i.code != form.CASE_UNCONFIRMED]

    def assumptions(self) -> list[dict]:
        """Every case the agent ruled out by itself."""
        return [{"clause": c["id"], "case": n["case"], "reason": n["reason"]} for c in self.clauses for n in c.get("not_applicable", [])]

    def apply(self, name: str, given: dict) -> str:
        """As in `Draft`, with the tools of this module."""
        if self.closed:
            return str(Refused(ops.CLOSED))
        tool = next((t for t in TOOLS if t["name"] == name), {})
        if not tool:
            return str(Refused(ops.UNKNOWN_OPERATION, name))
        problem = ops._shape(given, tool["input_schema"])
        if problem:
            return str(Refused(ops.BAD_INPUT, problem))
        try:
            return getattr(self, "_" + name)(given) or ops.OK
        except Refused as refusal:
            return str(refusal)

    def _not_applicable(self, given: dict) -> str:
        super()._not_applicable(given)
        return ops.OK

    def _record_decision(self, given: dict) -> None:
        question = self.transcript.questions().get(given["question"])
        if question is None:
            raise Refused(ops.UNKNOWN_QUESTION, given["question"])
        if question.answer in ("", NO_PREFERENCE):
            raise Refused(ops.NOT_ANSWERED, "choose yourself, and mark the clause `proposed`" if question.answer else "")
        entry = {"question": form.visible(question.text)[:MOST_DECISION], "answer": copied(question.answer), "how": ops.ANSWERED}
        self.decisions = [*(d for d in self.decisions if d["question"] != entry["question"]), entry]


def load_draft(idea: Idea, row: dict) -> CombinedDraft:
    """The draft of a stored session, open again."""
    old = chat.load_draft(idea, row)
    return CombinedDraft(idea, old.transcript, title=old.title, goal=old.goal, non_goals=old.non_goals, irreversible=old.irreversible, clauses=old.clauses,
                         decisions=old.decisions, open_questions=old.open_questions)


def missing_text(items: list[form.Item]) -> str:
    return "\n".join([TOO_EARLY, chat.LIST_HEAD, *(f"- {i.line()}" for i in items)])


def _talk(models: Models, draft: CombinedDraft, person, *, step: str, unit: str, system: str, opening: str, most_turns: int, most_calls: int) -> Outcome:
    """P22's loop with one difference: the script looks at the draft when the agent calls `finish`, and only then says what is missing."""
    meter = Meter()
    out = Outcome(draft, chat.END_CALLS, meter)
    messages = [{"role": "user", "content": [text_block(opening)]}]
    broken = idle = 0
    for _ in range(most_calls):
        reply, blocks = models.converse(meter, step=step, unit=unit, model=T2, system=system, messages=messages, tools=TOOLS)
        if reply.outcome != OUTCOME_OK or not blocks:
            broken += 1
            if broken == 2:
                out.end = chat.END_BROKEN
                break
            continue
        uses = [b for b in blocks if b.get("type") == "tool_use"]
        idle = 0 if uses else idle + 1
        results = {b["id"]: draft.apply(b["name"], b.get("input") or {}) for b in uses}
        items = draft.missing()
        out.steps.append({"missing": len(items), "codes": sorted({i.code for i in items}), "operations": len(uses), "finish": draft.finished,
                          "refused": [r.removeprefix("refused: ").split(":")[0] for r in results.values() if not r.startswith(ops.OK)]})
        if draft.finished and not items:
            out.end = WELL_FORMED
            out.unasked, draft.waiting = len(draft.waiting), []
            draft.close()
            break
        if idle == chat.MOST_IDLE:
            out.end = chat.END_STUCK
            break
        if draft.finished:
            draft.finished = False
            results |= {b["id"]: missing_text(items) for b in uses if b["name"] == ops.FINISH}
        messages.append({"role": "assistant", "content": blocks})
        if draft.waiting:
            if out.turns == most_turns:
                out.end, out.unasked, draft.waiting = chat.END_TURNS, len(draft.waiting), []
                break
            asked = list(draft.waiting)
            turn = draft.answer(person(asked, {c["id"]: c["text"] for c in draft.clauses}))
            out.turns += 1
            heard = "\n".join(f"{q.id}: {q.answer}" + (f"\n(pasted by the person: {q.pasted})" if q.pasted else "") for q in asked)
            results |= {b["id"]: f"{turn.id}. The person answered:\n{heard}" for b in uses if b["name"] == ops.ASK and results[b["id"]] == ops.OK}
        content: list[dict] = [{"type": "tool_result", "tool_use_id": key, "content": text} for key, text in results.items()]
        messages.append({"role": "user", "content": content or [text_block(chat.NUDGE)]})
    return out


def form_then_chat(models: Models, idea: Idea, person, *, unit: str) -> Outcome:
    """Steps 1 to 3. The form is the second turn of the transcript, after the opening message."""
    draft = CombinedDraft(idea, Transcript(idea.opening))
    draft.waiting = chat.form_questions()
    turn = draft.answer(person(draft.waiting))
    text = "\n".join(f"{q.id}, asked: {q.text}\n{q.id}, answered: {q.answer}" for q in turn.questions)
    return _talk(models, draft, person, step=CHAT, unit=unit, system=RULES + ASKING + AFTER_FORM + ENDING,
                 opening=f"{chat.first_message(idea)}\n\nThen the person filled in a form ({turn.id}):\n{text}",
                 most_turns=chat.MOST_TURNS, most_calls=chat.MOST_CALLS)


def follow_up(models: Models, draft: CombinedDraft, person, questions: list[str], *, unit: str) -> Outcome:
    """Step 5: a new session with the draft, the person's words so far, and what the critic asked."""
    listed = "\n".join(f"{n}. {q}" for n, q in enumerate(questions, 1))
    opening = (f"{chat.briefing(draft.idea)}\n\nWhat the person said so far:\n{draft.transcript.said()}\n\nThe draft:\n{json.dumps(draft.spec(), ensure_ascii=False)}\n\n"
               f"The questions of the check:\n{listed}")
    return _talk(models, draft, person, step=FOLLOW_UP, unit=unit, system=RULES + ASKING + chat.AFTER_CHECK + ENDING, opening=opening,
                 most_turns=chat.FOLLOW_UP_TURNS, most_calls=chat.FOLLOW_UP_CALLS)
