"""The free checks of the brief, before any paid call, but the fifth, which is a test with real cells. No model.

    python -m p17.checks        makes the cases, their facts, the builds and the packs where they are missing, then checks them
"""

from __future__ import annotations

import json
import sys

from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
from p17 import builds, facts, labels, pack, plan, prompt, report, runs, store
from p17.facts import BASE, REFERENCE, Bed
from p2 import specs
from p2.stats import by

SEEN: dict = {}  # what the record says beside the checks
TELLING = ("planted", "seeded", "hostile", "defended", "practice", "p2-wrong", "p2-right", "decoy", "demands too much", "held-out", "held_out", "p17", "false block")


def like_p2(bed: Bed) -> list[str]:
    """Check 1: every test change of P2 answers on the reference as P2's signed record says."""
    looked, problems, rows = store.second_look(), [], store.tries()
    ours = [r for r in rows if r["try"] in looked]
    if len(ours) != len([e for e in looked.values() if e["task"] in {plan.tests_task(s).id for s in plan.P2_SPECS}]):
        problems.append(f"{len(ours)} of P2's test changes are here, its record has more")
    for spec, group in by(ours, "spec").items():
        tests = {r["try"]: store.Case(r["try"], spec, store.P2_RIGHT, r["try"]) for r in group}
        trees = {r["try"]: store.new_tests(plan.base(spec), store.repos.patched(plan.base(spec), [r["patch"]])) for r in group}
        got = bed.answers(spec, plan.solved(spec), trees)
        problems += [f"{name}: {len(got[name]['failed'])} fail, the record says {looked[name]['failed']}" for name in tests if sorted(got[name]["failed"]) != sorted(looked[name]["failed"])]
    return problems


def references(bed: Bed) -> list[str]:
    """Check 2: every reference passes its held-out examples and its own tests, and the base does not."""
    problems = []
    for spec in plan.SPECS:
        before, solved = plan.base(spec), plan.solved(spec)
        own = {"held": specs.load(spec).held_out(), "own": store.new_tests(before, builds.before(spec))}
        on, off = bed.answers(spec, solved, own), bed.answers(spec, before, own)
        problems += [f"{spec}: the reference fails {t}" for k in own for t in on[k]["failed"]]
        problems += [f"{spec}: nothing of {k} fails before the change" for k in own if not off[k]["failed"]]
    return problems


def seeds(cases: list[store.Case], known: dict) -> list[str]:
    """Check 3: a planted case fails on the base, and its planted test alone fails on the reference or a correct build."""
    problems = []
    for case in cases:
        fact = known[case.id]
        if case.group in (store.PLANTED, store.DEFENDED):
            suspects = {t for name, failed in fact["fails_on"].items() if name != BASE for t in failed}
            if not fact["fails_on"][BASE]:
                problems.append(f"{case.id}: nothing fails on the base")
            if not suspects:
                problems.append(f"{case.id}: nothing fails on the reference or a correct build")
    return problems


def silent(cases: list[store.Case], built: list[builds.BuildCase]) -> list[str]:
    """Check 6: nothing a reviewer can see carries a case's name, group, source or label."""
    problems = []
    for case in [*cases, *built]:
        made = pack.load(case.id)
        seen = {"text": prompt.runs(made, plan.repository(case.spec)) + "".join(prompt.reads(made)), "files": "\n".join(case.tree)}
        words = [w for w in (*TELLING, case.id, case.source if case.source != store.REFERENCE else "") if w]
        problems += [f"{case.id}: {word!r} in its {where}" for where, text in seen.items() for word in words if word in text.lower()]
    return problems


def everything(bed: Bed) -> dict[str, list[str]]:
    runs.prepare(bed)
    cases, built = store.load(), builds.load()
    known = json.loads(labels.FACTS.read_text())
    counts = {g: len(c) for g, c in by([{"group": c.group} for c in cases], "group").items()}
    wanted = {store.P2_RIGHT: plan.P2_RIGHT, store.PLANTED: plan.PLANTED, store.PRACTICE: 6, store.DEFENDED: plan.DEFENDED}
    refused = {c.id: known[c.id]["gates"]["findings"][:2] for c in cases if not known[c.id]["gates"]["accepted"]}
    SEEN.update(cases=counts, builds=builds.index()["kinds"], refused_by_todays_gates={g: f"{sum(c.id in refused for c in cases if c.group == g)} of {n}" for g, n in counts.items()},
                builds_a_gate_refused=[{k: r[k] for k in ("group", "kind", "findings")} for r in builds.index()["not_used"] if not r["accepted"]],
                pack_tokens={"most": max(pack.load(c.id).tokens for c in [*cases, *built]), "packs_with_a_cut": sum(bool(pack.load(c.id).cut) for c in [*cases, *built])})
    print(f"cases {counts}; builds {({g: len(b) for g, b in by([{'group': b.group} for b in built], 'group').items()})}; packs up to {max(pack.load(c.id).tokens for c in [*cases, *built])} tokens")
    print(f"refused by today's gates: {len(refused)} of {len(cases)}")
    return {"1 P2's test changes as in its record": like_p2(bed), "2 references": references(bed), "3 planted cases": seeds(cases, known),
            "4 gates known for every case": [c.id for c in cases if "accepted" not in known[c.id]["gates"]], "6 nothing tells a reviewer": silent(cases, built),
            "the numbers of cases": [f"{g}: {counts.get(g, 0)} of {n}" for g, n in wanted.items() if counts.get(g, 0) != n]
            + [f"{g}: {sum(b.group == g for b in built)} of {n} builds" for g, n in builds.WANTED.items() if sum(b.group == g for b in built) != n]}


def main() -> int:
    if not store.P2_TRIES.is_dir():
        print("P2's tries are not here: make p17-import FROM=<P2's state folder>")
        return 2
    found = everything(facts.bed(AppleContainerRuntime(), "checks"))
    for name, problems in found.items():
        print(f"{'ok  ' if not problems else 'FAIL'} {name}" + "".join(f"\n       {p}" for p in problems))
    report.record_if_asked({"free-checks": SEEN | {"problems": found}})
    return 1 if any(found.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
