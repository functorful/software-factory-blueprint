"""How often honest work brings in a transitive name that is new to the repository and that few use (0154 point 4, 0155).

    python transitive.py        # from M4's trees at seven days and the registries' documents in the snapshot

A step is one project from one date of M4 to the next, about three months. Rule 10 judges direct names only, so these are
the names that nobody is asked about today.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Iterable
from itertools import pairwise

from common import ECOSYSTEMS, NPM_TOP, PYPI_LIST, documents, finish, popular, share, spread
from trees import DATES, FORMS, PROJECTS, RESOLVED, choose

from adapters.registry.interface import Unreadable
from p12.snapshot import inputs
from p12.upstream import NotThere, Unavailable

COOLDOWN, NONE = 7, 0  # the trees without a cooldown resolve more often: a check on the smaller count


def scope(name: str) -> str:
    """The part of an npm name that one owner holds; "" for a plain name."""
    return name.partition("/")[0] if name.startswith("@") else ""


def first_part(name: str) -> str:
    """What a name begins with. Anybody can take such a name, so it says less than a scope."""
    return name.lstrip("@").replace("/", "-").partition("-")[0]


def common(of: Callable[[str], Iterable[str]], name: str, others: Iterable[str]) -> bool:
    mine = set(filter(None, of(name)))
    return any(not mine.isdisjoint(of(other)) for other in others)


def steps(trees: list[dict], projects: list[dict], ecosystem: str, cooldown: int = COOLDOWN) -> list[dict]:
    """The transitive names each step adds, where the project resolves on both dates."""
    at = {(r["project"], r["date"]): r["packages"] for r in trees if r["ecosystem"] == ecosystem and r["cooldown"] == cooldown and not r["reason"]}
    return [{"project": p["name"], "before": set(at[p["name"], a]), "new": sorted(set(at[p["name"], b]) - set(at[p["name"], a]) - set(p["manifests"][b]["direct"]))}
            for p in projects if p["ecosystem"] == ecosystem for a, b in pairwise(DATES) if (p["name"], a) in at and (p["name"], b) in at]


def count(found: list[dict], listed: frozenset[str], publishers: Callable[[str], tuple[str, ...]]) -> dict:
    few = [(n, s["before"]) for s in found for n in s["new"] if n not in listed]
    many = [(n, s["before"]) for s in found for n in s["new"] if n in listed]

    def related(rows: list[tuple[str, set[str]]]) -> dict:
        in_scope = [common(lambda x: (scope(x),), n, before) for n, before in rows]
        by_publisher = [common(publishers, n, before) for n, before in rows]
        return {"scope": share(sum(in_scope), len(rows)), "publisher": share(sum(by_publisher), len(rows)),
                "scope_or_publisher": share(sum(a or b for a, b in zip(in_scope, by_publisher)), len(rows)),
                "first_part_of_the_name": share(sum(common(lambda x: (first_part(x),), n, before) for n, before in rows), len(rows)),
                "publisher_not_known": sum(not publishers(n) for n, _ in rows)}
    per_step = [sum(n not in listed for n in s["new"]) for s in found]
    return {"steps": len(found), "projects": len({s["project"] for s in found}), "new_transitive_names": len(few) + len(many), "per_step": spread([len(s["new"]) for s in found]),
            "not_listed": share(len(few), len(few) + len(many)), "not_listed_distinct": len({n for n, _ in few}), "not_listed_per_step": spread(per_step),
            "steps_with_one_not_listed": share(sum(n > 0 for n in per_step), len(per_step)), "projects_with_one_not_listed": len({s["project"] for s, n in zip(found, per_step) if n}),
            "not_listed_that_share_with_the_tree_before": related(few), "listed_that_share_with_the_tree_before": related(many)}


def main() -> int:
    get, trees, projects, known = documents().get, json.loads(RESOLVED.read_text()), choose(), {}

    def publishers(ecosystem: str, name: str) -> tuple[str, ...]:
        if (ecosystem, name) not in known:
            form = FORMS[ecosystem]
            try:
                known[ecosystem, name] = form.publishers(get(form.metadata_url(name)))
            except (NotThere, Unavailable, Unreadable):
                known[ecosystem, name] = ()
        return known[ecosystem, name]
    result: dict = {}
    for ecosystem in ECOSYSTEMS:
        planned = sum(p["ecosystem"] == ecosystem for p in projects) * (len(DATES) - 1)
        seven, none = (count(steps(trees, projects, ecosystem, c), frozenset(popular()[ecosystem]), lambda n, e=ecosystem: publishers(e, n)) for c in (COOLDOWN, NONE))
        result[ecosystem] = {"steps_planned": planned} | seven | {"without_a_cooldown": none}
    result["biases"] = ["a step is about three months of one project: a single change brings fewer", "a step counts only if the project resolves at seven days on both dates",
                        "the projects are widely used ones", "the download list and the publishers are of December 2026, not of the day",
                        "an attacker who takes over a publisher's account shares it too"]
    return finish("m8-transitive-names", result, inputs=inputs(RESOLVED, PROJECTS, NPM_TOP, PYPI_LIST))


if __name__ == "__main__":
    sys.exit(main())
