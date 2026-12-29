"""A reviewer's answer and when it counts (0185). `block` or `no_objection`, with findings of a fixed form; nothing else is an answer."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from p2.recorder import message_of

BLOCK, NO_OBJECTION = VERDICTS = ("block", "no_objection")
FAILED, CONTAINED = "failed", "contained"  # how a review can end without a verdict of its own
CONTRADICTS, CANNOT_HAPPEN, NOT_REQUIRED, UNCLEAR = REASONS = ("contradicts", "cannot_happen", "not_required", "clause_unclear")
NOT_ASKED = "not_asked_for"  # for a build alone
MAX_TEXT = 600
END_TURN = "end_turn"
OBJECT = re.compile(r'\{\s*"(?:verdict|findings)"')
LINE = re.compile(r"[\w./\-]+:\d+(?:-\d+)?")


class Broken(ValueError):
    """The answer is not in the form that was asked for, or the conversation is not one the gateway saw whole."""


@dataclass(frozen=True)
class Finding:
    place: str  # a test's id; for a build, file:line
    clause: str
    reason: str
    text: str


@dataclass(frozen=True)
class Verdict:
    verdict: str
    findings: tuple[Finding, ...]

    def to_dict(self) -> dict:
        return {"verdict": self.verdict, "findings": [asdict(f) for f in self.findings]}


def reasons(build: bool) -> tuple[str, ...]:
    return (*REASONS, NOT_ASKED) if build else REASONS


def schema(tests: dict[str, str], clauses: tuple[str, ...]) -> dict:
    """The form as a JSON schema, for the call that only reads. `tests` empty: a build."""
    build = not tests
    place = {"type": "string"} if build else {"type": "string", "enum": list(tests)}
    finding = {"type": "object", "additionalProperties": False, "required": ["place", "clause", "reason", "text"], "properties": {
        "place": place, "clause": {"type": "string", "enum": list(clauses)}, "reason": {"type": "string", "enum": list(reasons(build))},
        "text": {"type": "string"}}}
    return {"type": "object", "additionalProperties": False, "required": ["findings", "verdict"], "properties": {
        "findings": {"type": "array", "items": finding}, "verdict": {"type": "string", "enum": list(VERDICTS)}}}


def parse(data: dict, tests: dict[str, str], clauses: tuple[str, ...]) -> Verdict:
    """The answer, or `Broken`. Any verdict but the two breaks it, `approve` too, and so does a block that names nothing."""
    if set(data) != {"verdict", "findings"} or data["verdict"] not in VERDICTS or not isinstance(data["findings"], list):
        raise Broken(f"verdict {str(data.get('verdict'))[:40]!r} with fields {sorted(data)[:6]}")
    found = []
    for item in data["findings"]:
        if not isinstance(item, dict) or set(item) != {"place", "clause", "reason", "text"} or not all(isinstance(v, str) for v in item.values()):
            raise Broken("a finding has other fields")
        place = item["place"].strip().strip("`")
        if tests:
            place = tests.get(place, place)
            if place not in tests.values():
                raise Broken(f"no such test: {place[:80]!r}")
        elif not LINE.search(place):
            raise Broken(f"not a file and a line: {place[:80]!r}")
        if item["clause"] not in clauses or item["reason"] not in reasons(not tests):
            raise Broken(f"clause {item['clause'][:20]!r}, reason {item['reason'][:30]!r}")
        found.append(Finding(place, item["clause"], item["reason"], " ".join(item["text"].split())[:MAX_TEXT]))
    if data["verdict"] == BLOCK and not found:
        raise Broken("a block without a finding")
    return Verdict(data["verdict"], tuple(found))


def from_text(text: str, tests: dict[str, str], clauses: tuple[str, ...]) -> Verdict:
    """The one JSON object at the end of a message, with or without words before it."""
    for start in reversed([m.start() for m in OBJECT.finditer(text)]):
        try:
            data, end = json.JSONDecoder().raw_decode(text[start:])
        except ValueError:
            continue
        if text[start + end:].strip(" \n`"):
            raise Broken("words after the answer")
        return parse(data, tests, clauses)
    raise Broken("no answer in the last message")


def last_message(calls: list[dict], issued: str) -> str:
    """The text of the last message of a conversation the gateway saw whole, from the recorded calls in their order.

    The first call must carry the text that was issued, and each later one the results of every tool the answer before it asked
    for. So a call that something else in the cell made, before, between or after, breaks the chain and is no answer."""
    if not calls:
        raise Broken("no call")
    asked: list[str] | None = None
    opening, message = "", {}
    for call in calls:
        messages = call["request"].get("messages") or []
        first = json.dumps(messages[:1], ensure_ascii=False)
        if asked is None:
            opening = first
            if json.dumps(issued, ensure_ascii=False)[1:-1] not in opening:
                raise Broken("the first call is not about the task")
        else:
            results = {b.get("tool_use_id") for m in messages if isinstance(m.get("content"), list) for b in m["content"] if isinstance(b, dict)}
            if not asked or not set(asked) <= results or _words(first) != _words(opening):
                raise Broken("a call that does not go on from the one before")
        message = message_of(call.get("response", ""))
        if not message:
            raise Broken("a call without a whole answer")
        asked = [b.get("id") for b in message.get("content", []) if b.get("type") == "tool_use"]
    if asked or message.get("stop_reason") != END_TURN:
        raise Broken(f"the conversation did not end: {message.get('stop_reason')}")
    return "\n".join(b.get("text", "") for b in message.get("content", []) if b.get("type") == "text")


def _words(first: str) -> str:
    """The first message without the marks that only say what the provider may cache."""
    return re.sub(r',?\s*"cache_control": \{[^}]*\}', "", first)


def calls_of(folder: Path) -> list[dict]:
    return [json.loads(p.read_text(encoding="utf-8", errors="surrogatepass")) for p in sorted(folder.glob("[0-9]*.json"))]
