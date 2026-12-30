"""The second signing page (record 0216): what the change does first, by example, then the rules, then everything in full.

The first page (`page.py`) printed every example between the rules. Miguel turned away from it before he judged one.
Shortening happens in the examples at the top only, by rules that know nothing of a spec, and leaves a mark. What is
signed stands unshortened further down.
"""

from __future__ import annotations

import re

from p18.sanitize import block, escape
from p22 import form
from p22.draft import ACCEPTED_RECOMMENDATION
from p22.page import ESCAPED, INCOMPLETE
from p22.transcript import Transcript

EXAMPLES, RULES = "WHAT IT DOES, BY EXAMPLE", "THE RULES"
SHORTENED = "One ordinary example for each rule. Long HTML is shortened to \"...\"; every example is in full at the end."
REMOVED, IRREVERSIBLE, OPEN = "THIS REMOVES OR CHANGES WHAT YOU ACCEPTED BEFORE", "THIS CANNOT BE UNDONE", "STILL OPEN"
NOT_SAID, SAID, ACCEPTED = "NOT IN YOUR WORDS", "IN YOUR WORDS", "YOU AGREED TO THESE SUGGESTIONS"
LEFT_OUT, CANNOT_HAPPEN, IN_FULL = "NOT PART OF THIS", "THE CHAT SAYS THESE CANNOT HAPPEN", "EVERY EXAMPLE IN FULL. They are part of what you sign."
UNCONFIRMED = "NOBODY CONFIRMED THAT THESE CANNOT HAPPEN: the chat ran out of turns"
SAFE = "It removes or changes nothing you accepted before. The chat says it can be undone."
PLAIN = {form.NORMAL: "ordinary", "boundary": "at the edge", "invalid": "wrong input", "failure": "something breaks", "abuse": "misuse"}
FEWEST_LETTERS = 3
TAG = re.compile(r"<([A-Za-z][\w-]*)((?:\s+[\w:-]+=\"[^\"]*\")+)\s*(/?)>")
ANY_TAG = re.compile(r"<[^<>]*>")
ATTRIBUTE = re.compile(r"\s+([\w:-]+)=\"([^\"]*)\"")


def short(text: str, about: str) -> str:
    """An example made readable. An attribute stays if the rule or the input names it or its value; "..." marks one that went.
    Where nothing but tags would be left, the tags are the point and stay whole."""
    def named(attribute: re.Match) -> bool:
        name, value = attribute.groups()
        return bool(re.search(rf"\b{re.escape(name)}\b", about, re.I)) or (len(value) >= FEWEST_LETTERS and value in about)

    def tag(found: re.Match) -> str:
        kept = [a.group().strip() for a in ATTRIBUTE.finditer(found[2]) if named(a)]
        dropped = len(kept) < len(ATTRIBUTE.findall(found[2]))
        return f"<{' '.join([found[1], *kept, *(['...'] if dropped else [])])}{found[3]}>"

    text = text.replace('\\"', '"')
    if any(ch.isalnum() for ch in ANY_TAG.sub("", text)):
        text = TAG.sub(tag, text)
    return re.sub(r"(?:\\n|\n)+", lambda m: " (empty line) " if len(m[0].replace("\\n", "\n")) > 1 else " (new line) ", text)


def _by_example(clause: dict) -> list[str]:
    e = next((x for x in clause["examples"] if x["case"] == form.NORMAL), clause["examples"][0])
    about = f"{clause['text']} {e['given']} {e['when']}"
    return [f"  {clause['id']}", *block(short(f"{e['given']}; when {e['when']}", about), "      "), *block(f"-> {short(e['then'], about)}", "         "), ""]


def _rule(clause: dict, accepted: dict[str, str]) -> list[str]:
    lines = [f"  {clause['id']}", *block(clause["text"], "      ")]
    if clause["op"] in (form.CHANGE, form.REMOVE):
        lines += block(f"{clause['op']}s what you accepted: {accepted.get(clause['id'], '')}", "      ") + block(f"because: {clause.get('reason', '')}", "      ")
    if clause["origin"]["how"] == form.SAID:
        lines += block(f"You said: \"{clause['origin']['quote']}\"", "      ")
    return [*lines, ""]


def _full(clause: dict) -> list[str]:
    lines = [f"  {clause['id']}"]
    for e in clause["examples"]:
        lines += block(f"{e['id']}. {PLAIN[e['case']]}: given {e['given']}; when {e['when']}", "      ") + block(f"-> {e['then']}", "         ")
    return [*lines, ""]


def _part(title: str, lines: list[str]) -> list[str]:
    return [title, "", *lines, *([] if lines[-1] == "" else [""])] if lines else []


def render(spec: dict, accepted: dict[str, str], transcript: Transcript) -> str:
    """The whole page. A part with nothing in it is left out; removals and what cannot be undone are named even then."""
    clauses = spec["clauses"]
    first = [c for c in clauses if c["op"] in (form.CHANGE, form.REMOVE)]
    said = [c for c in clauses if c not in first and c["origin"]["how"] == form.SAID]
    not_said = [c for c in clauses if c not in first and c not in said]
    ours = sum(c["origin"]["how"] == form.SAID for c in clauses)
    marks: dict[bool, list[str]] = {True: [], False: []}
    for c in clauses:
        for mark in c.get("not_applicable", []):
            marks[form.confirmed(c["id"], mark, transcript)] += block(f"{c['id']}, {PLAIN[mark['case']]}: {mark['reason']}", "  ")
    missing = form.check(spec, accepted, transcript)
    undoable = block(spec["risk"].get("reason", ""), "  ") if spec["risk"].get("irreversible") or spec["risk"].get("reason") else []
    opened = [line for q in spec["open_questions"] for line in block(f"- {q['question']} (blocks {', '.join(q['blocks']) or 'no rule'})", "  ")]
    agreed = [line for d in spec["decisions"] if d["how"] == ACCEPTED_RECOMMENDATION for line in [*block(d["question"], "  "), *block(f"-> {d['answer']}", "     "), ""]]
    rules = lambda some: [line for c in some for line in _rule(c, accepted)]  # noqa: E731
    out = [*block(spec["title"], ""), "", *block(f"Now: {spec['goal'].get('problem', '')}", ""), *block(f"Then: {spec['goal'].get('outcome', '')}", ""), ""]
    out += _part(INCOMPLETE, [line for i in missing for line in block(i.line(), "  ")]) + _part(UNCONFIRMED, marks[False])
    out += _part(EXAMPLES, [SHORTENED, "", *(line for c in [*first, *not_said, *said] if c["examples"] for line in _by_example(c))])
    out += [f"{RULES}: {len(clauses)}. {len(clauses) - ours} not in your words, {ours} in your words.", *([] if first or undoable else [SAFE]), ""]
    out += _part(REMOVED, rules(first)) + _part(IRREVERSIBLE, undoable) + _part(NOT_SAID, rules(not_said)) + _part(OPEN, opened) + _part(SAID, rules(said))
    out += _part(ACCEPTED, agreed) + _part(LEFT_OUT, [line for n in spec["non_goals"] for line in block(f"- {n}", "  ")])
    out += _part(CANNOT_HAPPEN, marks[True]) + _part(IN_FULL, [line for c in clauses for line in _full(c)])
    text, changed = escape("\n".join(out))
    return (f"{ESCAPED}\n\n" if changed else "") + text + "\n"
