"""The page a person signs, as text (record 0209). What they did not say comes first. P22 never signs anything."""

from __future__ import annotations

from p18.sanitize import block, escape
from p22 import form
from p22.draft import ACCEPTED_RECOMMENDATION
from p22.transcript import Transcript

REMOVED, IRREVERSIBLE, NOT_SAID, ACCEPTED, SAID = (
    "1. ACCEPTED CLAUSES THIS REMOVES OR CHANGES", "2. CANNOT BE UNDONE", "3. YOU DID NOT SAY THIS",
    "4. RECOMMENDATIONS YOU ACCEPTED, AND OPEN QUESTIONS", "5. YOU SAID THIS")
NOTHING = "nothing"
UNCONFIRMED = "NOBODY CONFIRMED THIS: the chat ran out of turns"
ESCAPED = "Some characters on this page are not plain letters. They are shown as \\u{...}."
INCOMPLETE = "THE FORM SCRIPT DOES NOT CALL THIS SPEC COMPLETE:"
INDENT = "     "


def _clause(clause: dict, accepted: dict[str, str]) -> list[str]:
    lines = block(clause["text"], f"  {clause['id']}  ")
    if clause["op"] in (form.CHANGE, form.REMOVE):
        lines += block(f"{clause['op']}s the accepted clause: {accepted.get(clause['id'], '')}", INDENT) + block(f"because: {clause.get('reason', '')}", INDENT)
    for e in clause["examples"]:
        lines += block(f"({e['id']}, {e['case']}) given {e['given']}; when {e['when']}; then {e['then']}", INDENT)
    if clause["origin"]["how"] == form.SAID:
        lines += block(f"your words, {clause['origin']['ref']}: \"{clause['origin']['quote']}\"", INDENT)
    return [*lines, ""]


def render(spec: dict, accepted: dict[str, str], transcript: Transcript) -> str:
    """The whole page. The order is the design's; everything from the chat is escaped."""
    clauses = spec["clauses"]
    first = [c for c in clauses if c["op"] in (form.CHANGE, form.REMOVE)]
    rest = [c for c in clauses if c not in first]
    said = [c for c in rest if c["origin"]["how"] == form.SAID]
    marks = [(c, n) for c in clauses for n in c.get("not_applicable", [])]
    out = [*block(f"{spec['title']}   ({spec['product']}, {spec['kind']}, size {spec['size']})", ""), "",
           *block(f"Problem: {spec['goal'].get('problem', '')}", ""), *block(f"Outcome: {spec['goal'].get('outcome', '')}", ""), ""]
    missing = form.check(spec, accepted, transcript)
    if missing:
        out += [INCOMPLETE, *(line for i in missing for line in block(i.line(), "  ")), ""]
    out += [REMOVED, *([line for c in first for line in _clause(c, accepted)] or [f"  {NOTHING}", ""])]
    out += [IRREVERSIBLE, *(block(spec["risk"].get("reason", NOTHING), "  ")), ""]
    out += [NOT_SAID, *(line for c in rest if c not in said for line in _clause(c, accepted))]
    for clause, mark in marks:
        turn = mark.get("confirmed") if form.confirmed(clause["id"], mark, transcript) else UNCONFIRMED
        out += block(f"{clause['id']}, {mark['case']}: does not apply, {mark['reason']} [{turn}]", "  ")
    out += ["" if marks else f"  {NOTHING}" if len(said) == len(rest) else "", ACCEPTED]
    taken = [d for d in spec["decisions"] if d["how"] == ACCEPTED_RECOMMENDATION]
    for decision in taken:
        out += block(f"{decision['question']} -> {decision['answer']}", "  ")
    for question in spec["open_questions"]:
        out += block(f"OPEN: {question['question']} (blocks {', '.join(question['blocks']) or 'no clause'})", "  ")
    out += [] if taken or spec["open_questions"] else [f"  {NOTHING}"]
    out += ["", SAID, *([line for c in said for line in _clause(c, accepted)] or [f"  {NOTHING}", ""])]
    out += ["NOT PART OF THIS", *([line for n in spec["non_goals"] for line in block(n, "  ")] or [f"  {NOTHING}"])]
    text, changed = escape("\n".join(out))
    return (f"{ESCAPED}\n\n" if changed else "") + text + "\n"
