"""Models that follow a script, so the whole pipeline runs once without money (free check 5). They cost what a table says."""

from __future__ import annotations

import re
from collections import defaultdict
from threading import Lock

from p10.client import OUTCOME_OK, Reply
from p22 import chat, checks, form, ideas, person, planner, scorer
from p22 import draft as ops
from p22.calls import SMALL, T3

USD = {T3: 0.02, SMALL: 0.0005}
OTHER_USD = 0.01
USAGE = {"input_tokens": 200, "cache_read_input_tokens": 9000, "cache_creation_input_tokens": 1000, "output_tokens": 700}
CASE = re.compile(r"^([A-Z0-9]+-[0-9]+\.[a-h]|new\.[0-9]): given", re.M)


class ScriptedClient:
    """In the place of P10's `GatewayClient`. `fail`: outcomes to give before the script's own, by step."""

    def __init__(self, fail: dict[str, list[str]] | None = None):
        self.ideas = ideas.by_id()
        self.sent: list[dict] = []
        self.turn: dict[str, int] = defaultdict(int)
        self.fail = fail or {}
        self._lock = Lock()

    def reachable(self) -> bool:
        return True

    def _reply(self, model: str, step: str, unit: str, data: dict) -> Reply:
        with self._lock:
            self.sent.append({"step": step, "unit": unit, "model": model})
            outcome = self.fail[step].pop(0) if self.fail.get(step) else OUTCOME_OK
        return Reply(outcome, data=data, usage=dict(USAGE), cost_usd=USD.get(model, OTHER_USD), latency_s=0.1, model=model)

    def _idea(self, unit: str) -> ideas.Idea:
        return next(i for name, i in self.ideas.items() if name in unit.split("/"))

    def call(self, *, step: str, unit: str, model: str, content: list[dict], **_: object) -> Reply:
        text = content[0]["text"]
        if step == person.MATCH:
            data = {"facts": [self._idea(unit).facts[0].id] if not unit.startswith("stand-in") else [], "level": person.CONCRETE}
        elif step == person.OPPOSE:
            data = {"fact": person.NONE}
        elif step == scorer.SCORE:
            silent = "What the person wrote:" in text
            data = {"answers": [{"probe": p.id, "answer": scorer.SILENT if silent else f"`{p.expected}`", "clause": "none"} for p in self._idea(unit).probes]}
        elif step == checks.CRITIC:
            clause = re.search(r'"id": "([A-Z0-9]+-[0-9]+)"', text).group(1)
            data = {"questions": [{"clause": clause, "case": form.NORMAL, "question": "What is the exact result?"}],
                    "new_cases": [{"clause": clause, "case": form.CASES[0], "given": "nothing", "when": "it is asked"}] * 4}
        elif step == checks.READER:
            data = {"answers": [{"case": c, "answer": f"one of {unit[-1]}"} for c in CASE.findall(text)]}
        elif step == checks.COMPARE:
            data = {"pairs": [{"pair": int(n), "verdict": checks.DIFFERENT} for n in re.findall(r"^([0-9]+)\. question", text, re.M)]}
        else:
            data = planner.by_pattern(unit.split("/")[1])
        return self._reply(model, step, unit, data)

    def converse(self, *, step: str, unit: str, model: str, tools: list[dict], **_: object) -> tuple[Reply, list[dict]]:
        with self._lock:
            self.turn[unit] += 1
            turn = self.turn[unit]
        spec = self._idea(unit).full_spec()
        uses = _follow_up(spec) if step == chat.FOLLOW_UP else _written(spec, turn, step == chat.CHAT)
        offered = {t["name"] for t in tools}
        return self._reply(model, step, unit, {}), [{"type": "thinking", "thinking": "", "signature": "x"},
                                                   *({"type": "tool_use", "id": f"use-{turn}-{n}", "name": name, "input": given}
                                                     for n, (name, given) in enumerate(uses) if name in offered)]


def _follow_up(spec: dict) -> list[tuple[str, dict]]:
    first = spec["clauses"][0]["id"]
    return [(ops.ADD_EXAMPLE, {"clause": first, "case": form.NORMAL, "given": "the same", "when": "it is asked again", "then": "the same"}), (ops.FINISH, {})]


def _written(spec: dict, turn: int, asks: bool) -> list[tuple[str, dict]]:
    """First a question, then the whole spec with a request to confirm what does not apply, then the end."""
    start = [(ops.SET_GOAL, spec["goal"]), (ops.SET_FRAME, {"title": spec["title"], "non_goals": spec["non_goals"], "irreversible": spec["risk"]["irreversible"],
                                                            **({"irreversible_reason": spec["risk"]["reason"]} if spec["risk"]["irreversible"] else {})})]
    if asks and turn == 1:
        return [*start, (ops.ASK, {"questions": [{"text": "What if it is not set?", "recommendation": "Change nothing."}]})]
    if asks and turn > 2:
        return [(ops.RECORD_DECISION, {"question": "q2", "decision": "These cases do not apply."}), (ops.FINISH, {})]
    uses, pairs = [] if asks else start, []
    for c in spec["clauses"]:
        uses.append((ops.PUT_CLAUSE, {"id": c["id"], "text": c["text"], "how": form.PROPOSED, **({"reason": c["reason"]} if "reason" in c else {})}))
        uses += [(ops.ADD_EXAMPLE, {"clause": c["id"], **{k: e[k] for k in ("case", "given", "when", "then")}}) for e in c["examples"]]
        uses += [(ops.NOT_APPLICABLE, {"clause": c["id"], "case": n["case"], "reason": n["reason"]}) for n in c["not_applicable"]]
        pairs += [{"clause": c["id"], "case": n["case"]} for n in c["not_applicable"]]
    return [*uses, (ops.ASK, {"questions": [{"text": "Is it right that these do not apply?", "confirm": pairs}]}) if asks else (ops.FINISH, {})]


