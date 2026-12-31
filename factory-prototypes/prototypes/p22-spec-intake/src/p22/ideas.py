"""The twelve ideas: opening message, hidden facts, probes, and the full hidden spec (record 0203).

An idea is one JSON file. Eight are in the repository. Four are held out: they lie in `.factory/p22/private/ideas/`, and
only their hashes are in git (`ideas/held-out.json`).

    python -m p22.ideas            # the list, with what the form script says about each full spec
    python -m p22.ideas --pin      # write the hashes of the held-out ideas
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import sys
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from p22 import form, releases
from p22.state import IDEAS, private
from p22.transcript import OPENING, TURN, YES, Question, Transcript

SEED = "p22-facts-1"
HELD_OUT = "held-out.json"
REAL, P2, WRITTEN = "real-change", "p2", "written"
FROM_OPENING, FROM_PROPOSAL = "opening", "proposed"
OBSERVED = "observed"
MAX_CONTEXT_CHARS = 28_000  # about 8,000 tokens
BUDGET_CENTS = {"XS": 300, "S": 600, "M": 1500, "L": 5000}
PRIORITY = "normal"


class IdeaInvalid(ValueError):
    pass


@dataclass(frozen=True)
class Fact:
    id: str
    case: str
    source: str
    where: str
    answer: str


@dataclass(frozen=True)
class Probe:
    id: str
    fact: str
    ask: str
    expected: str
    accept: tuple[str, ...] = ()
    observe: dict = field(default_factory=dict)


class Idea:
    def __init__(self, raw: dict):
        self.raw = raw
        self.id, self.group, self.held_out, self.opening = raw["id"], raw["group"], raw["held_out"], raw["opening"]
        self.product, self.component, self.title = raw["product"], raw["component"], raw["title"]
        self.accepted: dict[str, str] = {name: text for name, text in raw["accepted"]}
        self.facts = [Fact(**f) for f in raw["facts"]]
        self.probes = [Probe(f"P{n}", p["fact"], p["ask"], p["expected"], tuple(p.get("accept", ())), p.get("observe", {}))
                       for n, p in enumerate(raw["probes"], 1)]

    @property
    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.raw, sort_keys=True, ensure_ascii=True).encode()).hexdigest()

    def order(self) -> list[str]:
        """The order in which the person comes up with facts, shuffled once with a fixed seed (0204)."""
        names = [f.id for f in self.facts]
        random.Random(f"{SEED}:{self.id}").shuffle(names)
        return names

    def fact(self, name: str) -> Fact:
        return next(f for f in self.facts if f.id == name)

    @cached_property
    def context(self) -> str:
        """The module and the page from before the change: what a scout would bring."""
        parts = []
        for entry in self.raw["context"]:
            path = entry.get("inline") or entry["path"]
            parts.append(f"=== {path}\n{_excerpt(_source(entry), entry)}")
        text = "\n".join(parts)
        if len(text) > MAX_CONTEXT_CHARS:
            raise IdeaInvalid(f"{self.id}: {len(text)} characters of context, at most {MAX_CONTEXT_CHARS}")
        return text

    def sources(self) -> list[dict]:
        return [{"id": f"context-{n}", "label": "repository", "handle": e.get("inline") or e["path"]} for n, e in enumerate(self.raw["context"], 1)]

    # -- the full hidden spec -------------------------------------------------------------------------------------

    def transcript(self) -> Transcript:
        """The chat in which the person says everything: the opening, one fact a turn, and one yes to all `does not apply`."""
        found = Transcript(self.opening)
        for fact in self.facts:
            found.add([Question(f"q{fact.id[1:]}", f"{self.id} {fact.id}", answer=fact.answer)])
        pairs = [[c["id"], case] for c in self.raw["clauses"] for case in _unshown(c)]
        found.add([Question(f"q{len(self.facts) + 1}", "Is it right that these do not apply?", confirm=pairs, answer=YES)])
        return found

    def full_spec(self) -> dict:
        last = TURN.format(len(self.facts) + 2)
        clauses = []
        for c in self.raw["clauses"]:
            clause = {"id": c["id"], "op": c["op"], "text": c["text"],
                      "examples": [{"id": "abcdefgh"[n], **e} for n, e in enumerate(c["examples"])],
                      "not_applicable": [{"case": case, "reason": (self.raw["na"] | c.get("na", {}))[case], "confirmed": last} for case in _unshown(c)],
                      "verify": c["verify"], "origin": self._origin(c)}
            if c["op"] != form.ADD:
                clause |= {"was": form.clause_hash(c["id"], self.accepted[c["id"]])}
            if "reason" in c:
                clause |= {"reason": c["reason"]}
            clauses.append(clause)
        return assemble(self, title=self.title, kind=self.raw["kind"], goal=self.raw["goal"], clauses=clauses,
                        non_goals=self.raw["non_goals"], irreversible=self.raw.get("irreversible", ""))

    def _origin(self, clause: dict) -> dict:
        source = clause["from"]
        if source == FROM_PROPOSAL:
            return {"how": form.PROPOSED, "ref": OPENING}
        if source == FROM_OPENING:
            return {"how": form.SAID, "ref": OPENING, "quote": clause["quote"]}
        return {"how": form.SAID, "ref": TURN.format(int(source[1:]) + 1), "quote": clause.get("quote") or self.fact(source).answer}


def assemble(idea: Idea, *, title: str, kind: str, goal: dict, clauses: list[dict], non_goals: list[str], irreversible: str = "",
             decisions: list[dict] | None = None, open_questions: list[dict] | None = None, touches: list[str] | None = None) -> dict:
    """A spec in the real format. Schema, id, product, size, budget, priority and version are the script's, never the agent's."""
    size = form.size_of(len(clauses))
    risk = {"irreversible": True, "reason": irreversible} if irreversible else {"irreversible": False}
    return {"schema": form.SCHEMA_ID, "id": idea.id, "title": title, "product": idea.product, "kind": kind, "goal": goal,
            "components": {"touches": touches or [idea.component], "new": []}, "non_goals": non_goals, "clauses": clauses, "contracts": [],
            "decisions": decisions or [], "open_questions": open_questions or [], "sources": idea.sources(), "risk": risk, "size": size,
            "budget_cents": BUDGET_CENTS[size], "priority": PRIORITY, "version": 1}


def _unshown(clause: dict) -> list[str]:
    shown = {e["case"] for e in clause["examples"]}
    return [case for case in form.CASES if case not in shown]


def _source(entry: dict) -> str:
    if "inline" in entry:
        return entry["text"]
    if "release" in entry:
        return releases.text(entry["release"], entry["path"])
    from p15 import fixture

    return fixture.FILES[entry["repository"]][entry["path"]]


def _excerpt(text: str, entry: dict) -> str:
    lines = text.splitlines()
    if "from" in entry:
        start = next(n for n, line in enumerate(lines) if entry["from"] in line)
        lines = lines[start:]
    if "lines" in entry:
        first, last = entry["lines"]
        lines = lines[first - 1:last]
    return "\n".join(lines) + "\n"


# -- loading ----------------------------------------------------------------------------------------------------------


def held_out_hashes() -> dict[str, str]:
    path = IDEAS / HELD_OUT
    return json.loads(path.read_text()) if path.exists() else {}


def public() -> list[Idea]:
    return [Idea(json.loads(p.read_text())) for p in sorted(IDEAS.glob("*.json")) if p.name != HELD_OUT]


def held_out() -> list[Idea]:
    """The held-out ideas, checked against their hashes; empty on a machine that does not have them."""
    found = [Idea(json.loads(p.read_text())) for p in sorted((private() / "ideas").glob("*.json"))]
    pinned = held_out_hashes()
    for idea in found:
        if pinned and pinned.get(idea.id) != idea.sha256:
            raise IdeaInvalid(f"{idea.id} is not the held-out idea that was pinned")
    return found


def every() -> list[Idea]:
    return [*public(), *held_out()]


def by_id() -> dict[str, Idea]:
    return {idea.id: idea for idea in every()}


# -- the observed values ----------------------------------------------------------------------------------------------


def seen(probe: Probe, texts: list[str]) -> str:
    """What a probe's observation says about the HTML the release wrote."""
    rule = probe.observe
    text = texts[rule["text"]] if len(texts) > 1 else texts[0]
    found = re.findall(rule["find"], text, re.S)
    if rule.get("count"):
        return str(len(found))
    if not found:
        return rule.get("absent", "")
    value = found[rule.get("nth", 0)].replace(rule.get("strip", "\0"), "")
    value = rule.get("map", {}).get(value, value)
    return str(len(value)) if rule.get("length") else value


def check_observed(ideas: list[Idea] | None = None) -> list[str]:
    """Run every observation in the sandbox. One line for each value that is not what the idea says."""
    jobs: dict[str, list[dict]] = {}
    for idea in ideas if ideas is not None else every():
        version = idea.raw.get("change", {}).get("after", releases.P2_VERSION)
        for probe in idea.probes:
            if probe.observe:
                jobs.setdefault(version, []).append(
                    {"id": f"{idea.id}/{probe.id}", "texts": probe.observe["texts"], "extensions": probe.observe["extensions"],
                     "reset": probe.observe.get("reset", False), "probe": probe})
    wrong = []
    for version, wanted in jobs.items():
        results = releases.render(version, [{k: v for k, v in job.items() if k != "probe"} for job in wanted])
        for job in wanted:
            probe = job["probe"]
            value, right = seen(probe, results[job["id"]]), probe.observe.get("equals", probe.expected)
            if value != right:
                wrong.append(f"{job['id']}: Markdown {version} gives {value!r}, the idea says {right!r}")
    return wrong


def main(argv: list[str]) -> int:
    if argv == ["--pin"]:
        (IDEAS / HELD_OUT).write_text(json.dumps({i.id: Idea(i.raw).sha256 for i in
                                                  (Idea(json.loads(p.read_text())) for p in sorted((private() / "ideas").glob("*.json")))}, indent=1) + "\n")
        return 0
    bad = 0
    for idea in every():
        problems = form.check(idea.full_spec(), idea.accepted, idea.transcript())
        bad += len(problems)
        print(f"{idea.id}: {idea.group}{', held out' if idea.held_out else ''}, {len(idea.facts)} facts, {len(idea.raw['clauses'])} clauses, "
              f"{len(idea.context)} characters of context, {len(problems)} problems")
        for item in problems:
            print(f"   {item.line()}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
