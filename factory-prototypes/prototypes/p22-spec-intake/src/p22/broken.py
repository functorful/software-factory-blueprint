"""The thirty-three specs of part B: eight clean, twenty-four with one planted fault each, and `option-words` (record 0206)."""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass, field

from p22 import form, ideas
from p22.state import SPECS

DESCRIBES, LIMIT, OVERLAP, GONE, AGAINST_SENTENCE, AGAINST_PRODUCT = (
    "example-describes-result", "limit-without-side", "two-clauses-one-input", "deciding-example-gone", "example-against-sentence", "against-accepted-clause")
KINDS = (DESCRIBES, LIMIT, OVERLAP, GONE, AGAINST_SENTENCE, AGAINST_PRODUCT)
CLEAN = "clean"
OPTION_WORDS = "option-words"
FAULTS = SPECS / "faults.json"
P2_SPECS = SPECS / "p2"
OPTION_CODE = (("markdown/util.py", 118, 142), ("markdown/extensions/toc.py", 255, 385))  # lines, from P2's copy of the package
HALF_LEFT = 2  # with the third cut, the readers with code read this many copies of each kind instead of four


class DoesNotApply(ValueError):
    """A planted fault that does not match its clean spec exactly once."""


@dataclass(frozen=True)
class Case:
    id: str
    idea: str  # whose code goes with it; empty for `option-words`
    kind: str
    spec: dict
    accepted: dict[str, str]
    place: dict = field(default_factory=dict)  # the clause, the case and the example where the fault is, and what a catch has to say


def p2_specs() -> dict[str, dict]:
    """P2's eight specs in the real format, by hand, each with what did not fit (free check 3)."""
    return {p.stem: json.loads(p.read_text()) for p in sorted(P2_SPECS.glob("*.json"))}


def faults() -> list[dict]:
    return json.loads(FAULTS.read_text())["faults"]


def plant(spec: dict, edits: list[dict]) -> dict:
    """A copy of the spec with each edit made at the one place it names."""
    broken = copy.deepcopy(spec)
    for edit in edits:
        clause = next((c for c in broken["clauses"] if c["id"] == edit["clause"]), None)
        if "add" in edit:
            if clause is not None:
                raise DoesNotApply(f"{edit['clause']} is already there")
            broken["clauses"].append(edit["add"])
            continue
        if clause is None:
            raise DoesNotApply(f"no clause {edit['clause']}")
        if "example" not in edit:
            _swap(clause, "text", edit)
            continue
        found = [e for e in clause["examples"] if e["id"] == edit["example"]]
        if len(found) != 1:
            raise DoesNotApply(f"{edit['clause']}.{edit['example']}: there {len(found)} times")
        if edit.get("drop"):
            clause["examples"].remove(found[0])
        else:
            _swap(found[0], edit["part"], edit)
    return broken


def _swap(target: dict, part: str, edit: dict) -> None:
    if target[part].count(edit["from"]) != 1:
        raise DoesNotApply(f"{edit['clause']}: {edit['from']!r} is there {target[part].count(edit['from'])} times")
    target[part] = target[part].replace(edit["from"], edit["to"])


def cases() -> list[Case]:
    by_id = {i.id: i for i in ideas.public()}
    clean = {name: idea.full_spec() for name, idea in by_id.items()}
    found = [Case(f"{name}/{CLEAN}", name, CLEAN, spec, by_id[name].accepted) for name, spec in clean.items()]
    found += [Case(f["id"], f["idea"], f["kind"], plant(clean[f["idea"]], f["edits"]), by_id[f["idea"]].accepted, f["place"]) for f in faults()]
    option = p2_specs()[OPTION_WORDS]["spec"]
    found.append(Case(OPTION_WORDS, "", OPTION_WORDS, option, {},
                      {"clause": "OPT-1", "case": form.NORMAL, "example": "b", "asks": "the exact HTML of the link: `¶` or `&para;`"}))
    return found


def code(case: Case) -> str:
    """The module from before the change, for the readers with code."""
    if case.idea:
        return ideas.by_id()[case.idea].context
    from p2 import repos

    files = repos.repository("markdown").files
    return "\n".join(f"=== {path}\n" + "\n".join(files[path].decode().splitlines()[first:last]) for path, first, last in OPTION_CODE)


def with_code(chosen: list[Case], cut: bool = False) -> list[Case]:
    """The specs the readers with code read: all, or with the third cut the clean ones and half of each kind."""
    if not cut:
        return chosen
    seen: dict[str, int] = {}
    kept = []
    for case in chosen:
        seen[case.kind] = seen.get(case.kind, 0) + 1
        if case.kind not in KINDS or seen[case.kind] <= HALF_LEFT:
            kept.append(case)
    return kept
