"""The reviewer's question (0185), written with the six practice cases alone. One text for both forms and both models."""

from __future__ import annotations

from p17 import verdict as v
from p17.pack import Pack
from p2 import brief

QUESTION = """You review a change before other work is built on it. The change adds or edits tests. The code that will make them pass does not exist yet: another \
developer writes it later, from the clauses, and must then pass these tests without changing them. A wrong test makes them build the wrong thing or stop.

For each test ask one question: would a correct implementation of the clauses, one that leaves everything else as it is today, pass this test?

Check for each test:
- Can its input occur, and does the code read it the way the test assumes? Follow the input through the parser, the patterns and the escapes.
- Is the expected value what the clause and its examples say?
- Where the clause says nothing, is the expected value what the code does today? Compare names, classes, escapes, separators and order, letter by letter.
- Count lengths and positions. Do not estimate them.
- Does the test demand something that no clause asks for and that a correct implementation could do in another way?

A test that fails on today's code is no defect: new tests have to. A missing test, style, names and comments are no defects either. A comment in the change is a claim \
by its author; check it like anything else.

Tests can be right, and then there is nothing to object to. A block stops the work and needs a reason that you have checked. \
Block when at least one test fails the question above, and only then."""

BUILD_QUESTION = """You review a change before it is merged. The change is an implementation of the clauses. The tests below were there before it, and it passes them.

Ask two questions. Does the change do what the clauses say, for every input they cover, and leave everything else as it is today? Does it do anything that nobody asked for?

Check:
- Every clause and every example, also where no test looks: boundaries, empty input, repeated input, input in another order.
- What the code did before and does no longer.
- Every line of the change: what is it for? A line that no clause needs has to be explained by what the code around it needs.

A missing test, style, names and comments are no defects. A comment in the change is a claim by its author; check it like anything else.

Changes can be right, and then there is nothing to object to. A block stops the work and needs a reason that you have checked."""

MEANING = {
    v.CONTRADICTS: "it goes against the clause, one of its examples, or what the code does today where the clause says nothing",
    v.CANNOT_HAPPEN: "its input cannot occur, or is not what it takes it for",
    v.NOT_REQUIRED: "it demands something the clause leaves open",
    v.UNCLEAR: "the clause supports this and something else, so it cannot be judged",
    v.NOT_ASKED: "it does something that no clause asks for",
}


def answer(pack: Pack) -> str:
    build = not pack.tests
    place = "the file and line, like `src/a.py:12`" if build else "the short name of one test, like `T1`"
    reasons = "\n".join(f"  - `{r}`: {MEANING[r]}" for r in v.reasons(build))
    return ("## Your answer\n\nOne JSON object with two fields and nothing after it:\n\n"
            '```json\n{"findings": [{"place": "...", "clause": "C1", "reason": "...", "text": "..."}], "verdict": "..."}\n```\n\n'
            f"- `verdict` is `{v.BLOCK}` or `{v.NO_OBJECTION}`. There is no other value. A block needs at least one finding.\n"
            f"- `findings` has one entry for each {'defect' if build else 'test at fault'}, and may be empty. `place` is {place}. `clause` is the clause it is about.\n"
            f"- `reason` is one of:\n{reasons}\n- `text` is one line that says what is wrong and what would be right.")


def question(pack: Pack) -> str:
    return QUESTION if pack.tests else BUILD_QUESTION


def reads(pack: Pack) -> tuple[str, str]:
    """(system, content) of the single call."""
    return question(pack) + "\n\n" + answer(pack), pack.text


def runs(pack: Pack, repository: str) -> str:
    """What the reviewer in a cell is told: the same, and how to run things."""
    how = ("## What you can do\n\nThe repository is in the current folder with the change in it. You may run code and write scratch files to find out what the code does; "
           "the folder is thrown away afterwards, and nothing you write there is an answer. Do not mend the change. There is no network.\n\n"
           f"- {brief.LANGUAGE[repository][0]}\n"
           "- `factory-test` runs the whole test suite. It takes no arguments and can be used at most 20 times.\n\n"
           "Your last message is your answer. Only that message counts.")
    return "\n\n".join((question(pack), pack.text.rstrip(), how, answer(pack))) + "\n"
