"""What was said in a chat, turn by turn, with the person's typed words apart from everything else (records 0201, 0202)."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

OPENING = "turn-1"
TURN = "turn-{}"
YES = "Yes."
NO_PREFERENCE = "I don't mind. What do you suggest?"
# Words that agree and say nothing else. A quote needs one word that is not among them (0201).
AGREEMENT = frozenset("""yes yeah yep y ok okay sure fine good great right correct agreed exactly perfect alright please do so go ahead
sounds that thats it is works for me i agree with you your all of them both to confirm confirmed as suggested suggest recommended the
by means and thanks thank indeed of course absolutely definitely""".split())
REFUSAL = frozenset("no nope not n dont don't never none".split())
WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?")


@dataclass
class Question:
    id: str
    text: str
    recommendation: str = ""
    confirm: list[list[str]] = field(default_factory=list)  # [clause, case] pairs the person is asked to confirm as not applicable
    answer: str = ""
    pasted: str = ""

    def accepted(self) -> bool:
        """The person agreed to what the question put forward, and said nothing else."""
        return bool(self.recommendation or self.confirm) and agrees(self.answer)

    def answered(self) -> bool:
        return bool(self.answer) and self.answer != NO_PREFERENCE and not agrees(self.answer)


@dataclass
class Turn:
    id: str
    typed: str = ""  # the person's own words of the turn
    pasted: str = ""  # text the person pasted: never the person's words
    questions: list[Question] = field(default_factory=list)

    def agent(self) -> str:
        return "\n".join(f"{q.text}\n{q.recommendation}" for q in self.questions)

    def confirmed(self) -> set[tuple[str, str]]:
        return {(pair[0], pair[1]) for q in self.questions if q.confirm and agrees(q.answer) for pair in q.confirm}


class Transcript:
    def __init__(self, opening: str = "", pasted: str = ""):
        self.turns: dict[str, Turn] = {}
        if opening or pasted:
            self.turns[OPENING] = Turn(OPENING, opening, pasted)

    def add(self, questions: list[Question]) -> Turn:
        """One turn: what was asked and, in each question, what came back."""
        turn = Turn(TURN.format(len(self.turns) + 1), "\n".join(q.answer for q in questions),
                    "\n".join(q.pasted for q in questions if q.pasted), questions)
        self.turns[turn.id] = turn
        return turn

    def questions(self) -> dict[str, Question]:
        return {q.id: q for turn in self.turns.values() for q in turn.questions}

    def said(self) -> str:
        """The person's words so far, for a session that starts from the draft (0202)."""
        lines = []
        for turn in self.turns.values():
            if not turn.questions:
                lines.append(f"{turn.id}, the person: {turn.typed}")
            for q in turn.questions:
                put = f" (recommended: {q.recommendation})" if q.recommendation else ""
                lines.append(f"{turn.id}, {q.id}, asked: {q.text}{put}\n{turn.id}, the person: {q.answer}")
        return "\n".join(lines)

    def to_json(self) -> list[dict]:
        return [asdict(turn) for turn in self.turns.values()]

    @classmethod
    def from_json(cls, turns: list[dict]) -> "Transcript":
        found = cls()
        for turn in turns:
            found.turns[turn["id"]] = Turn(turn["id"], turn["typed"], turn["pasted"], [Question(**q) for q in turn["questions"]])
        return found


def words(text: str) -> list[str]:
    return [w.lower() for w in WORD.findall(text.replace("\u2019", "'"))]


def agrees(text: str) -> bool:
    """A short agreement and nothing more: `yes`, `sounds good`. `Yes, but not on Sundays` is an answer of its own."""
    found = words(text)
    return bool(found) and all(w.replace("'", "") in AGREEMENT for w in found)


def says_something(quote: str) -> bool:
    """Whether a quote can carry a clause: more than an agreement or a refusal."""
    return any(w.replace("'", "") not in AGREEMENT and w not in REFUSAL for w in words(quote))
