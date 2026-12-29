"""Every model call of P22: which model has which part, and what counts as an answer (records 0200, 0208)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field

from p10.client import (MODEL_HAIKU, MODEL_OPUS, MODEL_SONNET, OUTCOME_OK, OUTCOME_UNREACHABLE, Reply, text_block)

T3, T2, SMALL = MODEL_OPUS, MODEL_SONNET, MODEL_HAIKU
EFFORT = "medium"
CHARS_PER_TOKEN = 3.5  # only for the client's ceilings; the meter counts
WAITS_SECONDS = (20, 60, 180)  # between tries, on top of the client's own retries
FAILED = "http-"
WORTH_WAITING = ("http-429", "http-5", OUTCOME_UNREACHABLE)  # another refusal of the request does not pass by waiting


class NotAResult(Exception):
    """The call was limited or failed on the way. Its unit stays open and runs again later; nothing is stored."""


class GaveUp(Exception):
    """The model was cut off, declined, or sent something else than asked for, twice."""


@dataclass
class Meter:
    """What one unit of work cost."""

    calls: int = 0
    cost_usd: float = 0.0
    seconds: float = 0.0
    usage: dict = field(default_factory=dict)
    outcomes: list[str] = field(default_factory=list)

    def add(self, reply: Reply) -> None:
        self.calls += 1
        self.cost_usd = round(self.cost_usd + reply.cost_usd, 6)
        self.seconds = round(self.seconds + reply.latency_s, 2)
        for name, value in reply.usage.items():
            self.usage[name] = self.usage.get(name, 0) + value
        if reply.outcome != OUTCOME_OK:
            self.outcomes.append(reply.outcome)

    def row(self) -> dict:
        return {"calls": self.calls, "cost_usd": self.cost_usd, "seconds": self.seconds, "usage": self.usage, "bad_outcomes": self.outcomes}


class Models:
    """The client, with the waits. `sleep` is replaced in tests."""

    def __init__(self, client, sleep=time.sleep):
        self.client, self._sleep = client, sleep

    def _patiently(self, send):
        for wait in (*WAITS_SECONDS, None):
            result = send()
            reply = result[0] if isinstance(result, tuple) else result
            if not reply.outcome.startswith((FAILED, OUTCOME_UNREACHABLE)):
                return result
            if wait is None or not reply.outcome.startswith(WORTH_WAITING):
                raise NotAResult(reply.outcome)
            self._sleep(wait)
        raise AssertionError("unreachable")

    def ask(self, meter: Meter, *, step: str, unit: str, model: str, system: str, content: str, schema: dict, max_tokens: int = 6000) -> dict:
        """One structured answer. A second try when the first is cut off, declined, or in another form."""
        size = _tokens(system) + _tokens(content) + _tokens(json.dumps(schema))
        for _ in range(2):
            reply = self._patiently(lambda: self.client.call(step=step, unit=unit, model=model, system=system, content=[text_block(content)],
                                                             schema=schema, effort=EFFORT, max_tokens=max_tokens, input_tokens=size))
            meter.add(reply)
            if reply.ok:
                return reply.data
        raise GaveUp(f"{step} {unit}: {reply.outcome}")

    def converse(self, meter: Meter, *, step: str, unit: str, model: str, system: str, messages: list[dict], tools: list[dict],
                 max_tokens: int = 8000) -> tuple[Reply, list[dict]]:
        size = _tokens(system) + _tokens(json.dumps(messages)) + _tokens(json.dumps(tools))
        reply, blocks = self._patiently(lambda: self.client.converse(step=step, unit=unit, model=model, system=system, messages=marked(messages),
                                                                     tools=tools, effort=EFFORT, max_tokens=max_tokens, input_tokens=size))
        meter.add(reply)
        return reply, blocks


def _tokens(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


def marked(messages: list[dict]) -> list[dict]:
    """The messages with cache marks on the last block of the last two of the user's, so each call reads what the one
    before it wrote. The marks are never kept in the list itself."""
    ours = [n for n, m in enumerate(messages) if m["role"] == "user"][-2:]
    return [m | {"content": [*m["content"][:-1], m["content"][-1] | {"cache_control": {"type": "ephemeral"}}]} if n in ours else m
            for n, m in enumerate(messages)]


def obj(**properties: dict) -> dict:
    return {"type": "object", "additionalProperties": False, "required": list(properties), "properties": properties}


def many(item: dict) -> dict:
    return {"type": "array", "items": item}


STRING = {"type": "string"}
