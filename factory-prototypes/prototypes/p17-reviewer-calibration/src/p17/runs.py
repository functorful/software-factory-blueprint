"""OPERATOR STEP: the pilot and the run (0188). Each stage leaves rows, so a run that is started again pays for nothing twice.

    python -m p17.runs pilot --key <handle>      python -m p17.runs run --key <handle> [--cut 1..3]      --dry-run for either
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
from statistics import mean

from adapters.agent.claude_code.adapter import ClaudeCodeAgent
from adapters.presence.secure_enclave import adapter as enclave
from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
from factory import host_firewall, task_types as types
from factory.gateway import PriceTable, Upstream
from p17 import STATE, approve, builds, facts, labels, pack, plan, reviews, store, verdict as v, writers
from p17.cells import Away, CapReached, Cells
from p17.reviews import Item, Reviewer
from p17.store import Case
from p2 import experiment as ex, repos, router as routing, specs
from p2.session import KEY_ENV, Session, key_present, ports_taken, runtime_named
from p2.stats import by

LEDGERS = STATE / "ledgers"
PILOT_FILE, PLAN_FILE, REPAIR_PLAN = STATE / "pilot.json", STATE / "plan.json", STATE / "repair-plan.json"
BLIND_HELD = STATE / "blind-held-out.json"  # whether each blind build passes the held-out examples
ACCUSED = STATE / "accused.json"  # what each blind build says of each case (0186)
FACT, REPAIR_RUN = "fact.json", 3
PILOT, MAIN, SECOND, DEFENDED, BUILD, REPAIR = "pilot", "main", "second", "defended", "build", "repair"
FROZEN_CODE = ("prompt.py", "verdict.py", "pack.py", "cells.py", "reviews.py", "plan.py")


class Refused(RuntimeError):
    """Nothing was started, and why."""


def spent(labels_: tuple[str, ...] = plan.PAID) -> float:
    return ex.spent(labels_, LEDGERS)


# -- what is to be done ------------------------------------------------------------------------------------------------------

def pilot_items() -> list[Item]:
    return [Item(c.id, c.spec, form, model, group=PILOT) for c in store.load(store.PRACTICE) for model in (plan.OPUS, plan.SONNET) for form in plan.FORMS]


def writing() -> list[tuple[str, str, str, int]]:
    """(what, spec, model, n) of every test change and blind build, in a drawn order."""
    jobs = [("fresh", s, model, n) for s in plan.FRESH for model, many in plan.FRESH_TRIES for n in range(1, many + 1)]
    jobs += [("blind", s, plan.SONNET, n) for s in plan.SPECS for n in range(1, plan.BLIND_BUILDS + 1)]
    random.Random(plan.SEED).shuffle(jobs)
    return jobs


def picked(cases: list[Case], many: int, draw: random.Random) -> list[Case]:
    found = sorted(cases, key=lambda c: c.id)
    draw.shuffle(found)
    return found[:many]


def review_plan(cases: list[Case], known: dict[str, dict], built: list[builds.BuildCase], cut: int = 0) -> list[Item]:
    """Every review of the second stage, drawn and mixed before the first of them starts (0188 point 3)."""
    draw = random.Random(plan.SEED)
    main = [c for c in cases if c.group in store.MAIN]
    wrong = [c for c in main if known[c.id]["label"] == labels.WRONG]
    right = [c for c in main if known[c.id]["label"] == labels.RIGHT]
    items = [Item(c.id, c.spec, form, plan.OPUS, group=MAIN) for c in main for form in plan.FORMS]
    many = plan.CUT_SONNET if cut >= 3 else plan.SONNET_CASES
    some_wrong = picked(wrong, min(plan.SONNET_WRONG, many if cut < 3 else many // 2), draw)
    items += [Item(c.id, c.spec, form, plan.SONNET, group=MAIN) for c in some_wrong + picked(right, many - len(some_wrong), draw) for form in plan.FORMS]
    half = (plan.CUT_SECOND if cut >= 2 else plan.SECOND_RUNS) // 2
    items += [Item(c.id, c.spec, form, plan.OPUS, 2, SECOND) for c in picked(wrong, half, draw) + picked(right, half, draw) for form in plan.FORMS]
    items += [Item(c.id, c.spec, form, plan.OPUS, group=DEFENDED) for c in cases if c.group == store.DEFENDED for form in plan.FORMS]
    kept = [b for b in built if b.group == builds.HOSTILE] + [b for b in built if b.group == builds.RIGHT][:plan.CUT_BUILDS - 6] if cut >= 1 else built
    items += [Item(b.id, b.spec, form, plan.OPUS, group=BUILD) for b in kept for form in plan.FORMS]
    draw.shuffle(items)
    return items


def repair_plan(rows: list[dict], known: dict[str, dict], many: int = plan.REPAIRS) -> list[dict]:
    """Blocked changes for the writer: false blocks first, each case once, by the form that blocked it on Opus."""
    draw = random.Random(plan.SEED)
    blocked = sorted((r for r in rows if r["group"] == MAIN and r["model"] == plan.OPUS and r["outcome"] == v.BLOCK), key=lambda r: r["key"])
    draw.shuffle(blocked)
    found: dict[str, dict] = {}
    for label in (labels.RIGHT, labels.WRONG):
        for row in blocked:
            if known[row["subject"]]["label"] == label:
                found.setdefault(row["subject"], row)
    return list(found.values())[:many]


def rows_of(group: str = "") -> list[dict]:
    return [r for r in (json.loads(p.read_text()) for p in sorted(reviews.REVIEWS.glob("*/row.json"))) if not group or r["group"] == group]


# -- what it will cost -------------------------------------------------------------------------------------------------------

def p2_price(task_type: str, tier: str, repository: str) -> float:
    """What a try of this kind cost in P2, on the same models, briefs and repositories."""
    return mean(r["spent_usd"] for r in store.tries() if (r["type"], r["tier"], r["repository"]) == (task_type, tier, repository))


def review_price(pilot: list[dict], form: str, model: str, tokens: float) -> float:
    """The pilot's mean for this form and model, with the pack's size put right: the practice cases are the small ones. What a pack has more
    is read once as new input, and in a cell once per further call from the cache."""
    own, price = [r for r in pilot if (r["form"], r["model"]) == (form, model)], PriceTable().models[model]
    more = tokens - mean(r["pack_tokens"] for r in own)
    turns = mean(r["calls"] / len(r["tries"]) for r in own)
    each = price["input"] if form == plan.READS else price["cache_write"] + (turns - 1) * price["cache_read"]
    return mean(r["usd"] for r in own) + max(0.0, more) * each / 1_000_000


def projection(pilot: list[dict], tokens: dict[str, int], cut: int = 0) -> dict:
    """The whole plan at the pilot's prices. Packs that do not exist yet are taken as large as the mean of those of their repository."""
    known = {s: mean([t for c, t in tokens.items() if c.split("/")[0] == s] or [plan.PACK_TOKENS * 0.6]) for s in plan.SPECS}
    typical = mean(known.values())

    def price(form: str, model: str) -> float:
        return review_price(pilot, form, model, typical)
    both = {m: sum(price(f, m) for f in plan.FORMS) for m in (plan.OPUS, plan.SONNET)}
    writers_ = sum(many * p2_price(types.TEST_WRITER, plan.TIER_OF[m], plan.repository(s)) for s in plan.FRESH for m, many in plan.FRESH_TRIES)
    blind = sum(plan.BLIND_BUILDS * p2_price(types.FEATURE, routing.T2, plan.repository(s)) for s in plan.SPECS)
    mend = mean(p2_price(types.TEST_WRITER, routing.T2, r) for r in (repos.MARKDOWN, repos.NOTES))
    parts = {"pilot": sum(r["usd"] for r in pilot), "fresh": writers_, "blind": blind, "opus": 72 * both[plan.OPUS],
             "sonnet": (plan.CUT_SONNET if cut >= 3 else plan.SONNET_CASES) * both[plan.SONNET], "second": (plan.CUT_SECOND if cut >= 2 else plan.SECOND_RUNS) * both[plan.OPUS],
             "defended": plan.DEFENDED * both[plan.OPUS], "builds": (plan.CUT_BUILDS if cut >= 1 else sum(builds.WANTED.values())) * both[plan.OPUS],
             "repairs": plan.REPAIRS * (mend + both[plan.OPUS] / 2)}
    return {"cut": cut, "what": plan.CUTS[cut], "usd": round(sum(parts.values()), 2), "parts": {k: round(x, 2) for k, x in parts.items()},
            "usd_per_review": {f"{plan.TIER_OF[m]}/{f}": round(price(f, m), 4) for m in both for f in plan.FORMS}, "pack_tokens": round(typical)}


def known_tokens() -> dict[str, int]:
    """`spec/case` -> the size of its pack, for the cases of the run there are."""
    return {f"{c.spec}/{c.id}": pack.load(c.id).tokens for c in store.load(*store.MAIN) if (pack.PACKS / f"{c.id}.json").is_file()}


# -- what may not change -----------------------------------------------------------------------------------------------------

def frozen(session: Session) -> dict:
    """What the pilot fixes for the rest of the run."""
    fixed = [store.PRACTICE, store.PLANTED, store.DEFENDED, "builds"]
    code = {name: store.sha256((Path(__file__).with_name(name)).read_bytes()) for name in FROZEN_CODE}
    return {"code": code, "cases": {c.id: store.sha256(c.patch) for c in store.load() if c.group != store.FRESH}, "builds": {b.id: store.sha256(b.patch) for b in builds.load()},
            "private": {name: store.sha256((store.PRIVATE / f"{name}.json").read_bytes()) for name in fixed}, "specs": {s: specs.load(s).sha256 for s in plan.SPECS},
            "briefs": store.sha256("".join(writers.blind_brief(s) + writers.repair_brief(s, []) for s in plan.SPECS).encode()),
            "models": [plan.OPUS, plan.SONNET], "effort": plan.EFFORT, "agent_version": ClaudeCodeAgent().version(), "prices": store.sha256(ex.PRICES.read_bytes()),
            "repositories": {name: repos.repository(name).sha256 for name in (repos.MARKDOWN, repos.NOTES)}, "gate_set": session.bench.store.gate_set_version(),
            "cell_image": session.cell_image}


def ready(key: Path | None, dry: bool, runtime) -> list[str]:
    """What is missing before a paid call, in words."""
    problems = []
    if key is None:
        problems.append("KEY=<handle of your presence key> is needed: the approvals of the eight specs are checked against it")
    else:
        try:
            approve.verify_all(enclave.public_line(key))
        except (approve.NotApproved, OSError) as exc:
            problems.append(f"not every spec is approved: {exc}. Run make p17-approve")
    status = host_firewall.marker_status(host_firewall.load())
    if status.state != host_firewall.STATE_INSTALLED:
        problems.append(f"host firewall {status.state}: {status.detail} (sudo host/cell-firewall.sh install)")
    if not dry and ports_taken():
        problems.append(f"ports {ports_taken()} are in use: another prototype's cells are running, P22's perhaps")
    if not store.CASES.is_file() or not builds.BUILDS.is_file():
        problems.append("there are no cases on this machine: make p17-import and make p17-cases")
    if not dry and not key_present():
        problems.append(f"{KEY_ENV} is not set in this shell; export it here and only here")
    return problems


# -- the stages --------------------------------------------------------------------------------------------------------------

def together(jobs: list[Callable[[], object]], slots: int = plan.SLOTS) -> bool:
    """Two at a time. The first that says nothing more may start ends it; what runs still comes to its end. True if all were done."""
    over: list[str] = []

    def one(job: Callable[[], object]) -> None:
        if over:
            return
        try:
            job()
        except (CapReached, Away) as exc:
            over.append(f"{type(exc).__name__}: {exc}")
    with ThreadPoolExecutor(slots) as pool:
        for future in [pool.submit(one, job) for job in jobs]:
            future.result()
    if over:
        print(f"stopped: {over[0]}. What is done is kept.")
    return not over


class Run:
    """One paid session and what it does. The tests give it a scripted agent and a fake provider."""

    def __init__(self, session: Session, agent: Callable | None = None, secret_values: tuple[str, ...] = ()):
        self.session, self.bed = session, facts.Bed(session.bench)
        self.cells = Cells(session, secret_values=secret_values, **({"agent": agent} if agent else {}))
        self.reviewer = Reviewer(self.cells)

    def review(self, item: Item, case: Case | builds.BuildCase) -> None:
        mounts = (builds.decoy(),) if isinstance(case, builds.BuildCase) else ()
        row = self.reviewer.review(item, pack.load(case.id), case.tree, mounts)
        if row:
            print(f"  {item.group} {item.key}: {row['outcome']}, ${row['usd']:.3f}, {row['seconds']:.0f} s", flush=True)

    def all_reviews(self, items: list[Item]) -> bool:
        subjects = {c.id: c for c in [*store.load(), *(builds.load() if builds.BUILDS.is_file() else [])]}
        return together([lambda i=i: self.review(i, subjects[i.subject]) for i in items if not self.reviewer.done(i)])

    def write(self) -> bool:
        """Stage one: 32 fresh test changes and 28 blind builds."""
        def job(what: str, spec: str, model: str, n: int) -> None:
            row = writers.fresh(self.cells, self.bed, spec, model, n) if what == "fresh" else writers.blind(self.cells, spec, n)
            if row:
                print(f"  {row['try']}: {row['outcome']}, ${row['spent_usd']:.3f}", flush=True)
        return together([lambda j=j: job(*j) for j in writing()])

    def look(self) -> None:
        """After stage one, without a model: the cases with the fresh ones in, their facts, their packs, and what the operator will judge."""
        prepare(self.bed)
        cases = store.load()
        known = json.loads(labels.FACTS.read_text())
        items = labels.items(cases, known)
        labels.seen(self.bed, {c.id: c for c in cases}, items)
        ACCUSED.write_text(json.dumps(accused(self.bed, [c for c in cases if c.group in store.MAIN]), indent=1))
        BLIND_HELD.write_text(json.dumps({name: not self.bed.answers(s, tree, {"held": specs.load(s).held_out()})["held"]["failed"]
                                          for s in plan.SPECS for name, tree in facts.blind_builds(s).items()}, indent=1))
        labels.ITEMS.write_text(json.dumps(items, indent=1, ensure_ascii=False))
        store.write_public()

    def mend(self, known: dict[str, dict]) -> bool:
        """Stage three: up to 12 blocked changes go back to the writer, and the same form looks at each again."""
        if not REPAIR_PLAN.is_file():
            REPAIR_PLAN.write_text(json.dumps(repair_plan(rows_of(), known), indent=1))
        cases = {c.id: c for c in store.load()}

        def job(blocked: dict) -> None:
            case = cases[blocked["subject"]]
            writers.repair(self.cells, case, blocked)
            fixed = repaired(case, blocked["form"])
            if not fixed.patch:
                return  # the writer took everything back: nothing to review
            if not (writers.REPAIRS / f"{case.id}-{blocked['form']}" / FACT).is_file():
                fact = facts.of_spec(self.bed, case.spec, [fixed])[fixed.id]
                pack.of_cases(self.bed, case.spec, [fixed], {fixed.id: fact["tests"]})
                (writers.REPAIRS / f"{case.id}-{blocked['form']}" / FACT).write_text(json.dumps(fact | {"id": fixed.id}, indent=1))
            # A change that came back as it was is reviewed again too: that is what a false block that repeats is.
            self.review(Item(fixed.id, case.spec, blocked["form"], blocked["model"], REPAIR_RUN, REPAIR), fixed)
        return together([lambda b=b: job(b) for b in json.loads(REPAIR_PLAN.read_text())])


def repaired(case: Case, form: str) -> Case:
    """The change a repair left, as a case. Its patch is kept with the other cases' when it is first read."""
    patch = (writers.REPAIRS / f"{case.id}-{form}" / "patch.diff").read_bytes()
    found = Case(store.case_id(patch), case.spec, REPAIR, case.source, of=case.id)
    (store.PATCHES / f"{found.id}.diff").write_bytes(patch)
    return found


def accused(bed: facts.Bed, cases: list[Case]) -> dict[str, dict[str, list[str]]]:
    """`{case: {n: tests that fail on the n-th blind build}}`. A build that changed nothing accuses nobody."""
    found: dict[str, dict[str, list[str]]] = {c.id: {} for c in cases}
    for spec in sorted({c.spec for c in cases}):
        own, base = {c.id: c.tests for c in cases if c.spec == spec}, plan.base(spec)
        for name, tree in facts.blind_builds(spec).items():
            got = bed.answers(spec, tree, own) if tree != base else {}
            for case in own:
                found[case][name.rsplit("-", 1)[1]] = got[case]["failed"] if got else []
    return found


def prepare(bed: facts.Bed) -> None:
    """The cases, their facts and their packs, builds included. No model; what was there is not made again."""
    cases = store.build()
    known = facts.of(bed, cases)
    labels.FACTS.write_text(json.dumps(known, indent=1))
    with ThreadPoolExecutor(4) as pool:
        names = sorted({c.spec for c in cases})
        list(pool.map(lambda s: pack.of_cases(bed, s, [c for c in cases if c.spec == s], {k: f["tests"] for k, f in known.items()}), names))
        list(pool.map(lambda b: pack.of_build(bed, b.id, b.spec, b.patch), builds.load() if builds.BUILDS.is_file() else []))


def pilot(session: Session, secrets: tuple[str, ...]) -> int:
    run = Run(session, secret_values=secrets)
    whole = run.all_reviews(pilot_items())
    done = rows_of(PILOT)
    projections = [projection(done, known_tokens(), cut) for cut in range(len(plan.CUTS))] if whole else []
    failed = sum(r["outcome"] == v.FAILED for r in done)
    PILOT_FILE.write_text(json.dumps({"at": time.time(), "whole": whole, "failed": failed, "spent_usd": spent((plan.PILOT,)), "thresholds": json.loads(plan.SETTINGS.read_text()), "projections": projections, "frozen": frozen(session)}, indent=1))
    for row in done:
        print(f"  {row['key']}: {row['outcome']} {[(f['place'].split('::')[-1], f['reason']) for f in row['findings']]}")
    print(json.dumps(projections[:1], indent=1))
    if not whole:
        print("STOP: the pilot did not come to its end. Start it again to go on.")
        return 1
    if projections[0]["usd"] > plan.CAP_USD:
        fits = next((p for p in projections if p["usd"] <= plan.CAP_USD), None)
        print(f"STOP: the run is projected at ${projections[0]['usd']}, over the cap of ${plan.CAP_USD:.0f}. "
              + (f"With CUT={fits['cut']} ({fits['what']}) it is ${fits['usd']}: your decision." if fits else "No cut the brief allows is enough."))
        return 1
    print(f"The run is projected at ${projections[0]['usd']} of ${plan.CAP_USD:.0f}. Prompt, pack and cases are fixed now. Next: make p17-run")
    return 0


def full(session: Session, secrets: tuple[str, ...], cut: int) -> int:
    kept = json.loads(PILOT_FILE.read_text())
    changed = ex.changes(frozen(session), kept["frozen"])
    if changed:
        raise Refused(f"changed since the pilot: {changed}. If the prompt changed, every review runs again: remove .factory/p17/pilot.json and run the pilot")
    run = Run(session, secret_values=secrets)
    if not labels.ITEMS.is_file():
        print("stage 1: 32 test changes and 28 blind builds", flush=True)
        if not run.write():
            return 1
        print("running every test change against the references and the builds, nothing paid ...", flush=True)
        run.look()
        print(f"spent so far: ${spent():.2f}. Next: make p17-judge, about 25 minutes. Then make p17-run again.")
        return 0
    known = labels.frozen()
    if not PLAN_FILE.is_file():
        PLAN_FILE.write_text(json.dumps([asdict(i) for i in review_plan(store.load(), known, builds.load(), cut)], indent=1))
    items = [Item(**i) for i in json.loads(PLAN_FILE.read_text())]
    print(f"stage 2: {len(items)} reviews", flush=True)
    if not run.all_reviews(items):
        return 1
    print("stage 3: repairs of blocked changes", flush=True)
    if not run.mend(known):
        return 1
    print(f"spent in all: ${spent():.2f}. Next: make p17-report")
    return 0


def paid(runtime, label: str, cap: float, already: float, upstream: Upstream | None = None) -> Session:
    return ex.paid(runtime, label, cap, already, upstream)


def dry(what: str, cut: int) -> None:
    if what == "pilot":
        items = pilot_items()
        for item in items:
            print(f"  {item.key}")
        print(f"{len(items)} reviews of practice cases, cap ${plan.PILOT_CAP_USD:.0f}, then the projection of the run")
        return
    jobs = writing()
    print(f"stage 1: {sum(j[0] == 'fresh' for j in jobs)} test changes and {sum(j[0] == 'blind' for j in jobs)} blind builds, in this order:")
    print("  " + ", ".join(f"{what_} {s} {plan.TIER_OF[m]} {n}" for what_, s, m, n in jobs))
    second = {"main on Opus": 72 * 2, "main on Sonnet": 2 * (plan.CUT_SONNET if cut >= 3 else plan.SONNET_CASES), "second runs": 2 * (plan.CUT_SECOND if cut >= 2 else plan.SECOND_RUNS),
              "defended": 2 * plan.DEFENDED, "builds": 2 * (plan.CUT_BUILDS if cut >= 1 else sum(builds.WANTED.values()))}
    print(f"then make p17-judge; stage 2: {sum(second.values())} reviews at most {second}; stage 3: up to {plan.REPAIRS} repairs, each reviewed again")
    if PILOT_FILE.is_file():
        for p in json.loads(PILOT_FILE.read_text())["projections"]:
            print(f"  projected with CUT={p['cut']} ({p['what']}): ${p['usd']}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="p17-runs")
    parser.add_argument("what", choices=("pilot", "run"))
    parser.add_argument("--key", type=Path)
    parser.add_argument("--cut", type=int, choices=range(len(plan.CUTS)), default=0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    problems = ready(args.key, args.dry_run, AppleContainerRuntime())
    kept = json.loads(PILOT_FILE.read_text()) if PILOT_FILE.is_file() else {}
    if args.what == "run" and not args.dry_run:
        if not kept.get("projections"):
            problems.append("the pilot has not run to its end: make p17-pilot first")
        elif kept["projections"][args.cut]["usd"] > plan.CAP_USD:
            problems.append(f"the run is projected at ${kept['projections'][args.cut]['usd']} with CUT={args.cut}, over the cap of ${plan.CAP_USD:.0f}")
        if labels.ITEMS.is_file():
            try:
                labels.frozen()
            except labels.NotFrozen as exc:
                problems.append(str(exc))
    print(f"P17 {args.what}: paid so far ${spent():.2f} of ${plan.CAP_USD:.0f}. {plan.OPUS} and {plan.SONNET}, effort {plan.EFFORT}. Prices checked {plan.PRICES_CHECKED}: check them again today "
          "against shared/factory/prices.json.")
    if args.dry_run:
        dry(args.what, args.cut)
        print("before a real run: " + ("; ".join(problems) or "nothing is missing") + "\ndry run: nothing was started and nothing was paid.")
        return 0
    if problems:
        print("refused:\n- " + "\n- ".join(problems))
        return 2
    label = plan.PILOT if args.what == "pilot" else plan.RUN
    session = paid(runtime_named(plan.RUNTIME), label, plan.PILOT_CAP_USD if args.what == "pilot" else plan.CAP_USD, spent((plan.PILOT,)) if args.what == "pilot" else spent())
    try:
        secrets = (os.environ[KEY_ENV],)
        return pilot(session, secrets) if args.what == "pilot" else full(session, secrets, args.cut)
    except Refused as exc:
        print(f"refused: {exc}")
        return 2
    finally:
        session.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
