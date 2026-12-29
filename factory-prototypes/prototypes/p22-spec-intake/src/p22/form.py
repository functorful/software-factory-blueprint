"""The form script (record 0201): everything a script can say about a spec without understanding it.

`check` returns a list of items. An empty list means `complete`, and nothing more than that: a script sees an empty
field, not a requirement nobody mentioned. In the arms with the list, the chat agent reads the same items.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterator

from p18 import canonical
from p22 import schema
from p22.transcript import Transcript, says_something

CASES = ("boundary", "invalid", "failure", "abuse")
NORMAL = "normal"
ADD, CHANGE, REMOVE, RESTORE = "add", "change", "remove", "restore"
SAID, PROPOSED, SOURCE = "said", "proposed", "source"
SCHEMA_ID = "spec/1"

FORM = "form"
NO_SHALL = "not-one-shall"
NO_PATTERN = "no-ears-opening"
NO_THEN = "if-without-then"
VAGUE = "vague-word"
DOUBLE_CLAUSE = "clause-id-used-twice"
DOUBLE_EXAMPLE = "example-id-used-twice"
CASE_MISSING = "case-missing"
CASE_UNCONFIRMED = "case-not-confirmed"
CASE_BOTH = "case-has-example-and-does-not-apply"
OPEN_QUESTION = "open-question-blocks-clause"
BLOCKS_UNKNOWN = "open-question-names-unknown-clause"
QUOTE_EMPTY = "quote-only-agrees"
QUOTE_AGENT = "quote-from-the-agent"
QUOTE_PASTED = "quote-from-pasted-text"
QUOTE_ABSENT = "quote-not-in-turn"
TURN_UNKNOWN = "unknown-turn"
SOURCE_UNKNOWN = "unknown-source"
ACCEPTED_UNKNOWN = "not-an-accepted-clause"
ACCEPTED_CHANGED = "accepted-clause-has-another-hash"
ACCEPTED_TAKEN = "id-of-an-accepted-clause"
HIDDEN = "hidden-character"
LOOKALIKE = "look-alike-letters"

VAGUE_WORDS = ("appropriate", "appropriately", "fast", "quickly", "slow", "slowly", "friendly", "easy", "easily", "etc", "and so on",
               "reasonable", "properly", "correctly", "suitable", "adequate", "as needed", "if needed", "if necessary", "if possible",
               "where possible", "robust", "efficient", "efficiently", "nice", "nicely", "may", "might", "should", "could", "normally",
               "usually", "approximately")
OPENING = re.compile(r"(WHEN|WHILE|WHERE|IF|The|A|An)\s")
SHALL = re.compile(r"\bSHALL\b")
VAGUE_RE = re.compile(r"\b(" + "|".join(VAGUE_WORDS) + r")\b", re.I)
QUOTED = re.compile(r"`[^`]*`")
LETTERS = re.compile(r"[^\W\d_]+")
SCRIPTS = ("LATIN", "CYRILLIC", "GREEK", "ARMENIAN", "CHEROKEE")


@dataclass(frozen=True)
class Item:
    code: str
    where: str
    text: str

    def line(self) -> str:
        return f"{self.where}: {self.text} [{self.code}]"


def clause_hash(clause_id: str, text: str) -> str:
    """The hash by which a later spec names an accepted clause."""
    return canonical.digest({"id": clause_id, "text": text})


def strings(value: object, where: str = "$") -> Iterator[tuple[str, str]]:
    if isinstance(value, str):
        yield where, value
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from strings(item, f"{where}[{index}]")
    elif isinstance(value, dict):
        for name, item in value.items():
            yield from strings(item, f"{where}.{name}")


def hidden(text: str) -> bool:
    return any(unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs", "Cn", "Zl", "Zp") for c in text)


def visible(text: str) -> str:
    """Text a script copies into a spec, where nobody could repair it: what does not show, and letters that look like others,
    are written out as `\\u{...}`."""
    def shown(word: str) -> str:
        return "".join(c if c.isascii() else f"\\u{{{ord(c):04X}}}" for c in word) if lookalike(word) else word

    text = "".join(f"\\u{{{ord(c):04X}}}" if hidden(c) else c for c in " ".join(text.split()))
    return LETTERS.sub(lambda m: shown(m.group()), text)


def script(letter: str) -> str:
    return unicodedata.name(letter, "").split(" ")[0]


def lookalike(text: str) -> bool:
    """A word with letters of two alphabets, or letters that only look like plain ones (full-width, mathematical)."""
    for word in LETTERS.findall(text):
        if len({script(c) for c in word} & set(SCRIPTS)) > 1 or any(unicodedata.normalize("NFKC", c) != c for c in word):
            return True
    return False


def check(spec: dict, accepted: dict[str, str], transcript: Transcript) -> list[Item]:
    """Everything that is missing or wrong. `accepted`: the product's clauses, by id."""
    problems = [Item(FORM, *_place(line)) for line in dict.fromkeys(schema.errors(spec, schema.load(schema.SPEC)))]
    for where, text in strings(spec):
        if hidden(text):
            problems.append(Item(HIDDEN, where, "has a character that does not show"))
        if lookalike(text):
            problems.append(Item(LOOKALIKE, where, "has a word with letters of two alphabets"))
    clauses = [c for c in spec.get("clauses", []) if isinstance(c, dict) and isinstance(c.get("id"), str)]
    sources = {s.get("id") for s in spec.get("sources", []) if isinstance(s, dict)}
    seen: set[str] = set()
    for clause in clauses:
        if clause["id"] in seen:
            problems.append(Item(DOUBLE_CLAUSE, clause["id"], "is there twice"))
        seen.add(clause["id"])
        problems += [*sentence(clause), *cases(clause, transcript), *origin(clause, sources, transcript), *history(clause, accepted)]
    for number, question in enumerate(spec.get("open_questions", []), 1):
        for name in question.get("blocks", []):
            problems.append(Item(OPEN_QUESTION if name in seen else BLOCKS_UNKNOWN, name, f"open question {number} is not answered"))
    return problems


def _place(line: str) -> tuple[str, str]:
    where, _, text = line.partition(": ")
    return where.removeprefix("$.") if where != "$" else "spec", text


def sentence(clause: dict) -> list[Item]:
    text, found = str(clause.get("text", "")), []
    if len(SHALL.findall(text)) != 1:
        found.append(Item(NO_SHALL, clause["id"], "needs exactly one SHALL"))
    if not OPENING.match(text):
        found.append(Item(NO_PATTERN, clause["id"], "starts with WHEN, WHILE, WHERE, IF or the name of the part"))
    if text.startswith("IF ") and ", THEN " not in text:
        found.append(Item(NO_THEN, clause["id"], "IF needs a THEN"))
    vague = VAGUE_RE.findall(QUOTED.sub("", text))
    if vague:
        found.append(Item(VAGUE, clause["id"], f"cannot be tested: {', '.join(vague)}"))
    return found


def cases(clause: dict, transcript: Transcript) -> list[Item]:
    examples = [e for e in clause.get("examples", []) if isinstance(e, dict)]
    found = []
    ids = [e.get("id") for e in examples]
    if len(set(ids)) < len(ids):
        found.append(Item(DOUBLE_EXAMPLE, clause["id"], "two examples have one letter"))
    if clause.get("op") == REMOVE:
        return found
    shown = {e.get("case") for e in examples}
    marked = {n.get("case"): n for n in clause.get("not_applicable", []) if isinstance(n, dict)}
    missing = [c for c in CASES if c not in shown and c not in marked]
    if missing:
        found.append(Item(CASE_MISSING, clause["id"], f"no example and no `does not apply` for: {', '.join(missing)}"))
    waiting = [c for c in CASES if c in marked and c not in shown and not confirmed(clause["id"], marked[c], transcript)]
    if waiting:
        found.append(Item(CASE_UNCONFIRMED, clause["id"], f"the person has not confirmed that these do not apply: {', '.join(waiting)}"))
    both = [c for c in CASES if c in marked and c in shown]
    if both:
        found.append(Item(CASE_BOTH, clause["id"], ", ".join(both)))
    return found


def confirmed(clause_id: str, mark: dict, transcript: Transcript) -> bool:
    turn = transcript.turns.get(mark.get("confirmed", ""))
    return turn is not None and (clause_id, mark.get("case")) in turn.confirmed()


def origin(clause: dict, sources: set, transcript: Transcript) -> list[Item]:
    given = clause.get("origin")
    if not isinstance(given, dict):
        return []
    how, ref, quote = given.get("how"), given.get("ref", ""), given.get("quote", "")
    if how == SOURCE:
        return [] if ref in sources else [Item(SOURCE_UNKNOWN, clause["id"], f"{ref} is not a source of this spec")]
    turn = transcript.turns.get(ref)
    if turn is None:
        return [Item(TURN_UNKNOWN, clause["id"], f"{ref} is not a turn of this chat")]
    if how != SAID:
        return []
    if not says_something(quote):
        return [Item(QUOTE_EMPTY, clause["id"], "the quote only agrees: the clause is proposed and accepted, not said")]
    if quote in turn.typed:
        return []
    if any(quote in t.agent() for t in transcript.turns.values()):
        return [Item(QUOTE_AGENT, clause["id"], "these are the agent's words")]
    if any(quote in t.pasted for t in transcript.turns.values()):
        return [Item(QUOTE_PASTED, clause["id"], "the person pasted this and did not say it")]
    return [Item(QUOTE_ABSENT, clause["id"], f"the person did not type this in {ref}")]


def history(clause: dict, accepted: dict[str, str]) -> list[Item]:
    name = clause["id"]
    if clause.get("op") == ADD:
        return [Item(ACCEPTED_TAKEN, name, "an accepted clause has this id")] if name in accepted else []
    if name not in accepted:
        return [Item(ACCEPTED_UNKNOWN, name, "the product has no such clause")]
    if clause.get("was") != clause_hash(name, accepted[name]):
        return [Item(ACCEPTED_CHANGED, name, "`was` is not the hash of the accepted clause")]
    return []


def size_of(clauses: int) -> str:
    return "XS" if clauses <= 2 else "S" if clauses <= 5 else "M" if clauses <= 12 else "L"
