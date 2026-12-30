"""The operator's two chats with the designed arm (record 0209).

    python -m p22.live 1 [--dry-run]                  # `superscript-text`, with the card
    python -m p22.live 2 FILE [FILE ...] [--dry-run]  # a change he wants himself; the files are what the agent gets to read

The second chat stays in `.factory/p22/operator/`: its files and words go to the model and nowhere else. Text between `<<<`
and `>>>` counts as pasted, not said.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from p10.client import BudgetStop
from p22 import budget, chat, checks, page, run, scorer
from p22.calls import GaveUp, Meter, NotAResult
from p22.ideas import MAX_CONTEXT_CHARS, WRITTEN, Idea, by_id
from p22.state import PROTOTYPE_DIR, p22_state, refuse_provider_key
from p22.transcript import Question

FIRST_IDEA = "superscript-text"
CARD = PROTOTYPE_DIR / "card.md"
PASTE_OPENS, PASTE_CLOSES = "<<<", ">>>"
AFTERWARDS = ("What did the chat miss?", "Which questions were a waste?", "Were three questions at a time too many?")
OPERATOR = "operator"


def result_path(number: int) -> Path:
    return p22_state() / OPERATOR / f"chat-{number}.json"


def card(idea: Idea) -> str:
    """Half a page: what the operator knows and wants."""
    facts = "\n".join(f"- {f.answer}" for f in idea.facts)
    return (f"# Your card for the first chat\n\nYou want this change. The chat has already got your opening message:\n\n> {idea.opening}\n\n"
            f"This is what you know and have not said yet:\n\n{facts}\n\nAnswer as you normally would, in your own words. If you are asked something that is "
            f"not on the card, say what you like. You don't have to bring up anything by yourself, and you may.\n")


def typed(prompt: str, read=input) -> tuple[str, str]:
    """One answer: (what he typed, what he pasted). An empty answer is asked for again."""
    said: list[str] = []
    pasted: list[str] = []
    inside = False
    while True:
        line = read(prompt if not said and not pasted else "  ")
        if line.strip() == PASTE_OPENS:
            inside = True
        elif line.strip() == PASTE_CLOSES:
            inside = False
        elif inside:
            pasted.append(line)
        elif line.strip():
            said.append(line.strip())
        if not inside and line.strip() and line.strip() not in (PASTE_OPENS,):
            if line.strip() != PASTE_CLOSES or said:
                return " ".join(said), "\n".join(pasted)
            prompt = "and in your words> "


class Operator:
    """The person at the keyboard, in the place of the stand-in."""

    def __init__(self, read=input, clock=time.monotonic):
        self._read, self._clock = read, clock
        self.seconds: list[float] = []

    def __call__(self, questions: list[Question], clauses: dict[str, str] | None = None) -> list[tuple[str, str]]:
        started, given = self._clock(), []
        print()
        for q in questions:
            print("\n".join(page.block(q.text, "  ")))
            for name, case in q.confirm:
                print("\n".join(page.block(f"- {case} does not apply to: {(clauses or {}).get(name, name)}", "    ")))
            if q.recommendation:
                print("\n".join(page.block(f"I recommend: {q.recommendation}", "  ")))
            given.append(typed("you> ", self._read))
        self.seconds.append(round(self._clock() - started, 1))
        return given


def own_idea(files: list[Path], opening: str) -> Idea:
    context = [{"inline": f.name, "text": f.read_text()} for f in files]
    return Idea({"id": "own-change", "group": WRITTEN, "held_out": True, "opening": opening, "product": "prototypes", "component": "own", "title": "",
                 "accepted": [], "facts": [], "probes": [], "context": context})


def talk(models, idea: Idea, person: Operator, number: int) -> dict:
    """The chat, one critic round and the readers, their questions in one follow-up, and the page as it would be signed."""
    unit = f"{OPERATOR}/{number}"
    out = chat.chat(models, idea, person, unit=unit)
    before, first_seconds = out.row(), list(person.seconds)
    print(f"\nThe chat is over ({out.end}). Now the checks read the draft; this takes a few minutes.")
    meter = Meter()
    found = checks.critic(models, meter, before["spec"], idea.accepted, unit=unit)
    read = checks.readers(models, meter, before["spec"], found["new_cases"], unit=unit)
    questions = checks.as_questions(found["questions"]) + checks.flag_questions(read["flags"][checks.MODEL], read["cases"])
    after = before
    if questions:
        print(f"The checks have {len(questions)} questions. The chat settles them with you.")
        after = chat.follow_up(models, chat.load_draft(idea, before), person, questions, unit=unit).row()
    print("\n" + page.render(after["spec"], idea.accepted, chat.load_draft(idea, after).transcript))
    row = {"idea": idea.id, "chat": before, "critic": found, "readers": read, "check_meter": meter.row(), "after": after,
           "seconds": first_seconds, "seconds_after": person.seconds[len(first_seconds):]}
    if idea.probes:
        scoring = Meter()
        row["scores"] = scorer.score_spec(models, scoring, idea, before["spec"], unit=unit)
        row["scores_after"] = scorer.score_spec(models, scoring, idea, after["spec"], unit=f"{unit}/after")
        row["scorer"] = scoring.row()
    return row


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    rest = [a for a in argv if a != "--dry-run"]
    if not rest or rest[0] not in ("1", "2"):
        print(__doc__)
        return 2
    refuse_provider_key()
    number, files = int(rest[0]), [Path(f) for f in rest[1:]]
    print("Lines you type are your words. Text between <<< and >>>, each on a line of its own, counts as pasted. Enter ends an answer.")
    if number == 1:
        idea = by_id()[FIRST_IDEA]
        print(f"\n{card(idea)}")
    else:
        size = sum(len(f.read_text()) for f in files)
        print(f"\nAny small change you really want. The agent gets to read {', '.join(f.name for f in files) or 'no file: name one to three'} ({size} characters). "
              "Nothing is built from it, and what you say stays in .factory/p22.")
        if size > MAX_CONTEXT_CHARS:
            print(f"refused: at most {MAX_CONTEXT_CHARS} characters of files")
            return 2
    if dry:
        print("dry run: no call was made.")
        return 0
    if result_path(number).exists():
        print("This chat is done already.")
        return 2
    models = run.gateway_models(budget.HARD_CAP_USD, budget.PILOT_IN_FLIGHT)
    if not models.client.reachable():
        print(f"no gateway on {budget.GATEWAY_URL}: start it with `make p22-gateway` in a shell of its own")
        return 2
    if number == 2:
        idea = own_idea(files, typed("What do you want? Two or three sentences> ")[0])
    person = Operator()
    try:
        row = talk(models, idea, person, number)
    except (BudgetStop, NotAResult, GaveUp) as reason:
        print(f"stopped: {reason}. Nothing is kept of this chat; start it again.")
        return 3
    row["afterwards"] = {q: typed(f"{q} ")[0] for q in AFTERWARDS}
    result_path(number).parent.mkdir(parents=True, exist_ok=True)
    result_path(number).write_text(json.dumps(row, ensure_ascii=False, indent=1))
    print("Kept. Thank you.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
