"""The paid runs: the pilot, the projection and the run (record 0208). Every finished unit is stored under the hash of what
is frozen, so a stopped run goes on where it was, and a changed prompt starts again.

    python -m p22.run --pilot [--dry-run]
    python -m p22.run [--cut planner] [--cut repeats] [--cut code] [--dry-run]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Callable

from factory import events as ev
from factory.ledger import Ledger
from p10.client import BudgetStop, GatewayClient
from p10.store import Records
from p22 import broken, budget, chat, checks, ideas, person, planner, scorer
from p22.calls import SMALL, T2, T3, GaveUp, Meter, Models, NotAResult
from p22.chat import Outcome
from p22.ideas import Idea
from p22.state import IDEAS, PROTOTYPE_DIR, RUN, SCHEMAS, SRC, p22_state, refuse_provider_key

ONE_PROMPT, FORM, CHAT_T3, DESIGNED, CHAT_T2, CHAT_T2_LIST = ARMS = ("one-prompt", "form", "chat-t3", "chat-t3-list", "chat-t2", "chat-t2-list")
CHAT_ARMS = {CHAT_T3: (T3, False), DESIGNED: (T3, True), CHAT_T2: (T2, False), CHAT_T2_LIST: (T2, True)}
PILOT_IDEAS = ("superscript-text", "title-tidy")
REPEATED = ("superscript-text", "title-tidy", "permalink-leading", "forget-member")
PILOT_BROKEN = ("table-short-rows/example-describes-result", "text-preview/two-clauses-one-input", broken.OPTION_WORDS)
ARM, STAND_IN, ADMISSION, CHECKS, BROKEN, PLAN = "arm", "stand-in", "admission", "checks", "broken", "plan"
STAGES = ("critic-1", "critic-2", "readers")
CRITIC, CRITIC_PLAIN, CRITIC_AGAIN, READ, READ_CODE = "critic", "critic-without-rule", "critic-again", "readers", "readers-with-code"
CUTS = ("planner", "repeats", "code")
LABELS = PROTOTYPE_DIR / "stand-in-labels.json"
RIGHT_AT_LEAST = 0.90
MIGUELS_CHATS_USD = 1.00
GUESSES = {PLAN: 0.14}  # units the pilot does not run
LEAST_CACHED = 0.5
PROMPT_FILES = ("calls.py", "chat.py", "checks.py", "draft.py", "form.py", "ideas.py", "person.py", "planner.py", "scorer.py", "transcript.py", "broken.py")


# -- what is frozen -----------------------------------------------------------------------------------------------------


def _hash(parts: list[bytes]) -> str:
    return hashlib.sha256(b"\0".join(hashlib.sha256(p).digest() for p in parts)).hexdigest()


def _sources(*names: str) -> list[bytes]:
    return [(SRC / "p22" / name).read_bytes() for name in names]


def frozen() -> str:
    """Prompts, schemas, form, ideas, broken specs, scoring and models."""
    data = [*sorted(SCHEMAS.glob("*.json")), chat.FORM_QUESTIONS, broken.FAULTS, *sorted(broken.P2_SPECS.glob("*.json"))]
    return _hash([*_sources(*PROMPT_FILES), *(p.read_bytes() for p in data), *(i.sha256.encode() for i in ideas.every())])


def admission_key(idea: Idea) -> str:
    return f"{idea.id}/{_hash([*_sources('scorer.py', 'calls.py', 'checks.py'), idea.sha256.encode()])[:16]}"


def stand_in_key() -> str:
    return _hash([*_sources("person.py", "calls.py"), LABELS.read_bytes(), *(i.sha256.encode() for i in ideas.public())])[:16]


@dataclass
class Unit:
    key: str
    kind: str  # what its cost is averaged with
    work: Callable[[], dict]


class Session:
    """One start of a paid step: the models, the stores and the pool."""

    def __init__(self, models: Models, in_flight: int, folder: Path | None = None):
        self.models, self.in_flight = models, in_flight
        base = folder or p22_state()
        self.store = Records(base / "results" / f"{frozen()[:16]}.jsonl")
        self.early = Records(base / "early.jsonl")  # admission and the stand-in's test, under their own hashes
        self.open: list[str] = []

    def run(self, units: list[Unit]) -> None:
        """Every unit that has no result yet. A limited call leaves its unit open; the cap stops everything."""
        todo = [u for u in units if not self.store.get(u.key)]
        with ThreadPoolExecutor(self.in_flight) as pool:
            futures = [pool.submit(self._one, u) for u in todo]
            try:
                for future in futures:
                    future.result()
            except BaseException:
                pool.shutdown(cancel_futures=True)
                raise

    def _one(self, unit: Unit) -> None:
        try:
            row = unit.work()
        except (NotAResult, GaveUp) as limit:  # a stand-in or scorer that gave up twice says nothing about the arm
            self.open.append(unit.key)
            print(f"  open: {unit.key} ({limit})", flush=True)
            return
        self.store.put(unit.key, row | {"kind": unit.kind})
        print(f"  {unit.key}: ${row['usd']:.3f}", flush=True)


# -- the stand-in's test and admission ------------------------------------------------------------------------------------


def right_match(idea: Idea, label: dict, found: person.Match) -> bool:
    """Whether a script that follows the model's answer sends what it would send by the label, with nothing given yet."""
    if (label["level"] == person.CONCRETE) != (found.level == person.CONCRETE):
        return not label["facts"] and not found.facts  # the level decides nothing when no fact is asked for
    sent = person.chosen(found.facts, found.level, set(), idea.order())
    if label["level"] == person.CONCRETE:
        return set(sent) == set(label["facts"])
    return set(sent) <= set(label["facts"]) and bool(sent) == bool(label["facts"])


def test_stand_in(session: Session) -> dict:
    """60 questions and 30 recommendations labelled by hand. A call that is under 90 % right moves to Sonnet."""
    stored = session.early.get(stand_in_key())
    if stored:
        return stored
    labels, by_id, meter = json.loads(LABELS.read_text()), ideas.by_id(), Meter()

    def one(number_and_label: tuple[int, dict]) -> dict:
        number, label = number_and_label
        idea, unit, mine = by_id[label["idea"]], f"{STAND_IN}/{number}", Meter()
        try:
            if "recommendation" in label:
                got = person.opposed(session.models, mine, idea, unit, label["question"], label["recommendation"])
                return {"label": label, "found": got, "right": got in label["contradicts"], "meter": mine}
            found = person.match(session.models, mine, idea, unit, label["question"])
        except GaveUp:
            return {"label": label, "found": "gave up", "right": False, "meter": mine}
        return {"label": label, "found": [found.facts, found.level], "right": right_match(idea, label, found), "meter": mine}

    with ThreadPoolExecutor(session.in_flight) as pool:
        rows = list(pool.map(one, enumerate([*labels["questions"], *labels["recommendations"]], 1)))
    for row in rows:
        _join(meter, row.pop("meter"))
    asked = [r for r in rows if "recommendation" not in r["label"]]
    proposed = [r for r in rows if "recommendation" in r["label"]]
    shares = {person.MATCH: mean(r["right"] for r in asked), person.OPPOSE: mean(r["right"] for r in proposed)}
    return session.early.put(stand_in_key(), {"shares": shares, "models": {k: SMALL if v >= RIGHT_AT_LEAST else T2 for k, v in shares.items()},
                                              "rows": rows, "usd": meter.cost_usd, "meter": meter.row()})


def admit(session: Session, chosen: list[Idea]) -> dict[str, dict]:
    """Both controls of each idea (0203 point 6)."""
    def one(idea: Idea) -> dict:
        key = admission_key(idea)
        if session.early.get(key):
            return session.early.get(key)
        meter = Meter()
        try:
            full = scorer.score_spec(session.models, meter, idea, idea.full_spec(), unit=f"{ADMISSION}/{idea.id}/full")
            opening = scorer.score_opening(session.models, meter, idea, unit=f"{ADMISSION}/{idea.id}/opening")
        except (NotAResult, GaveUp) as limit:
            session.open.append(key)
            print(f"  open: {ADMISSION}/{idea.id} ({limit})")
            return {}
        return session.early.put(key, {scorer.CONTROL_FULL: full, scorer.CONTROL_OPENING: opening, "admitted": scorer.admitted(full, opening),
                                       "usd": meter.cost_usd, "meter": meter.row()})

    with ThreadPoolExecutor(session.in_flight) as pool:
        return dict(zip([i.id for i in chosen], pool.map(one, chosen)))


def _join(meter: Meter, other: Meter) -> None:
    meter.calls += other.calls
    meter.cost_usd = round(meter.cost_usd + other.cost_usd, 6)
    meter.seconds = round(meter.seconds + other.seconds, 2)
    meter.outcomes += other.outcomes
    for name, value in other.usage.items():
        meter.usage[name] = meter.usage.get(name, 0) + value


# -- part A -----------------------------------------------------------------------------------------------------------------


def arm_key(arm: str, idea: str, run: int = 1) -> str:
    return f"{ARM}/{arm}/{idea}/{run}"


def _stand_in(session: Session, idea: Idea, meter: Meter, unit: str) -> person.StandIn:
    models = session.early.get(stand_in_key()).get("models", {})
    return person.StandIn(idea, session.models, meter, unit, models.get(person.MATCH, SMALL), models.get(person.OPPOSE, SMALL))


def _scored(session: Session, idea: Idea, spec: dict, unit: str) -> tuple[list[dict], Meter]:
    meter = Meter()
    return scorer.score_spec(session.models, meter, idea, spec, unit=unit), meter


def _finished(session: Session, idea: Idea, key: str, out: Outcome, stand_in: person.StandIn, small: Meter) -> dict:
    scores, scoring = _scored(session, idea, out.draft.spec(), key)
    return {"idea": idea.id, "group": idea.group, **out.row(), "stand_in": {"log": stand_in.log, "given": sorted(stand_in.given), "meter": small.row()},
            "scores": scores, "scorer": scoring.row(), "usd": round(out.meter.cost_usd + small.cost_usd + scoring.cost_usd, 6)}


def run_arm(session: Session, arm: str, idea: Idea, run: int = 1) -> dict:
    key, small = arm_key(arm, idea.id, run), Meter()
    stand_in = _stand_in(session, idea, small, key)
    if arm == ONE_PROMPT:
        out = chat.one_prompt(session.models, idea, unit=key)
    elif arm == FORM:
        out = chat.filled_form(session.models, idea, stand_in, unit=key)
    else:
        model, with_list = CHAT_ARMS[arm]
        out = chat.chat(session.models, idea, stand_in, unit=key, model=model, with_list=with_list)
    return {"arm": arm, "run": run, **_finished(session, idea, key, out, stand_in, small)}


def arm_units(session: Session, chosen: list[Idea], run: int = 1, arms: tuple[str, ...] = ARMS) -> list[Unit]:
    return [Unit(arm_key(a, i.id, run), f"{ARM}/{a}", lambda a=a, i=i: run_arm(session, a, i, run)) for i in chosen for a in arms]


# -- the checks on the drafts of the designed arm --------------------------------------------------------------------------


def check_key(idea: str, stage: str) -> str:
    return f"{CHECKS}/{idea}/{stage}"


def _stage(session: Session, idea: Idea, before: dict, stage: str, new_cases: list[dict]) -> dict:
    """One check, its questions to the chat, and the score after it."""
    key, meter, small = check_key(idea.id, stage), Meter(), Meter()
    found: dict = {}
    try:
        if stage == STAGES[2]:
            found = checks.readers(session.models, meter, before["spec"], new_cases, unit=key)
            questions = checks.flag_questions(found["flags"][checks.MODEL], found["cases"])
        else:
            found = checks.critic(session.models, meter, before["spec"], idea.accepted, unit=key)
            questions = checks.as_questions(found["questions"])
    except GaveUp as reason:
        questions, found = [], {"gave_up": str(reason)}
    row = {"idea": idea.id, "group": idea.group, "stage": stage, "found": found, "asked": questions, "check": meter.row()}
    if not questions:  # nothing changed, so nothing is scored again
        return row | {k: before[k] for k in ("spec", "transcript", "scores")} | {"given": before["given"], "changed": [], "usd": meter.cost_usd}
    stand_in = _stand_in(session, idea, small, key)
    stand_in.given = set(before["given"])
    out = chat.follow_up(session.models, chat.load_draft(idea, before), stand_in, questions, unit=key)
    done = _finished(session, idea, key, out, stand_in, small)
    return row | done | {"given": done["stand_in"]["given"], "changed": changed(before["spec"], done["spec"]), "usd": round(done["usd"] + meter.cost_usd, 6)}


def changed(old: dict, new: dict) -> list[str]:
    """The clauses that are new, gone, or say something else after a follow-up."""
    def essence(spec: dict) -> dict:
        return {c["id"]: (c["op"], c["text"], [(e["case"], e["given"], e["when"], e["then"]) for e in c["examples"]]) for c in spec["clauses"]}

    before, after = essence(old), essence(new)
    return sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n))


def check_units(session: Session, chosen: list[Idea], stage: str) -> list[Unit]:
    units = []
    for idea in chosen:
        start = session.store.get(arm_key(DESIGNED, idea.id))
        rows = [session.store.get(check_key(idea.id, s)) for s in STAGES]
        at = STAGES.index(stage)
        before = rows[at - 1] if at else start and start | {"given": start["stand_in"]["given"]}
        if before:
            new_cases = rows[1].get("found", {}).get("new_cases", []) if at == 2 else []
            units.append(Unit(check_key(idea.id, stage), f"{CHECKS}/{stage}", lambda i=idea, b=before, n=new_cases: _stage(session, i, b, stage, n)))
    return units


# -- parts B and C ---------------------------------------------------------------------------------------------------------


def broken_key(case: str, check: str) -> str:
    return f"{BROKEN}/{case}/{check}"


def _checked(session: Session, case: broken.Case, check: str) -> dict:
    key, meter = broken_key(case.id, check), Meter()
    try:
        if check in (READ, READ_CODE):
            new_cases = session.store.get(broken_key(case.id, CRITIC)).get("found", {}).get("new_cases", [])
            found = checks.readers(session.models, meter, case.spec, new_cases, unit=key, code=broken.code(case) if check == READ_CODE else "")
        else:
            found = checks.critic(session.models, meter, case.spec, case.accepted, unit=key, exact_rule=check != CRITIC_PLAIN)
    except GaveUp as reason:
        found = {"gave_up": str(reason)}
    return {"case": case.id, "fault": case.kind, "check": check, "found": found, "usd": meter.cost_usd, "meter": meter.row()}


def broken_units(session: Session, chosen: list[broken.Case], check: str) -> list[Unit]:
    return [Unit(broken_key(c.id, check), f"{BROKEN}/{check}", lambda c=c: _checked(session, c, check)) for c in chosen
            if check not in (READ, READ_CODE) or session.store.get(broken_key(c.id, CRITIC))]


def critic_twice(cases: list[broken.Case]) -> list[broken.Case]:
    """The twelve specs the critic reads a second time: two of each kind of fault."""
    return [c for c in broken.with_code(cases, cut=True) if c.kind in broken.KINDS]


def plan_units(session: Session) -> list[Unit]:
    def work(name: str) -> dict:
        meter = Meter()
        try:
            found = planner.plan(session.models, meter, name)
        except GaveUp as reason:
            return {"spec": name, "gave_up": str(reason), "usd": meter.cost_usd, "meter": meter.row()}
        return {"spec": name, "plan": found, "usd": meter.cost_usd, "meter": meter.row(), "compared": planner.compared(name, found, meter.cost_usd)}

    return [Unit(f"{PLAN}/{name}", PLAN, lambda n=name: work(n)) for name in broken.p2_specs()]


# -- what is left, and what it will cost --------------------------------------------------------------------------------------


def expected(cuts: tuple[str, ...] = ()) -> dict[str, list[str]]:
    """Every unit of the run by the kind its cost is averaged with. Stages and readers are listed before they can start."""
    names = [i.id for i in ideas.every()]
    cases = broken.cases()
    found = {f"{ARM}/{a}": [arm_key(a, n) for n in names] for a in ARMS}
    if "repeats" not in cuts:
        found[f"{ARM}/{DESIGNED}"] += [arm_key(DESIGNED, n, 2) for n in REPEATED]
    found |= {f"{CHECKS}/{s}": [check_key(n, s) for n in names] for s in STAGES}
    found |= {f"{BROKEN}/{c}": [broken_key(x.id, c) for x in cases] for c in (CRITIC, CRITIC_PLAIN, READ)}
    if "repeats" not in cuts:
        found[f"{BROKEN}/{CRITIC_AGAIN}"] = [broken_key(x.id, CRITIC_AGAIN) for x in critic_twice(cases)]
    found[f"{BROKEN}/{READ_CODE}"] = [broken_key(x.id, READ_CODE) for x in broken.with_code(cases, "code" in cuts)]
    if "planner" not in cuts:
        found[PLAN] = [f"{PLAN}/{n}" for n in broken.p2_specs()]
    return found


def projection(store: Records, spent: float, cuts: tuple[str, ...] = ()) -> dict:
    """What the ledger holds plus the mean cost of each kind times what is left of it (0208 point 2)."""
    costs: dict[str, list[float]] = {}
    for row in store.items().values():
        costs.setdefault(row["kind"], []).append(row["usd"])
    costs.setdefault(f"{BROKEN}/{CRITIC_AGAIN}", costs.get(f"{BROKEN}/{CRITIC}", []))
    parts, unknown = {}, []
    for kind, keys in expected(cuts).items():
        left = [k for k in keys if not store.get(k)]
        each = mean(costs[kind]) if costs.get(kind) else GUESSES.get(kind, 0.0)
        if left and not each:
            unknown.append(kind)
        parts[kind] = {"left": len(left), "each_usd": round(each, 4), "usd": round(len(left) * each, 2)}
    total = round(spent + sum(p["usd"] for p in parts.values()) + MIGUELS_CHATS_USD, 2)
    return {"spent_usd": round(spent, 2), "miguels_chats_usd": MIGUELS_CHATS_USD, "parts": parts, "kinds_without_a_price": unknown, "total_usd": total,
            "may_run": not unknown and total <= budget.GO_ON_USD, "cuts": list(cuts), "frozen": frozen()}


def cached_share(store: Records) -> float:
    """The share of the chats' input that came from the cache."""
    read = everything = 0
    for row in store.items().values():
        if row["kind"].startswith(ARM) and row["arm"] in CHAT_ARMS:
            usage = row["meter"]["usage"]
            read += usage.get("cache_read_input_tokens", 0)
            everything += sum(v for k, v in usage.items() if k != "output_tokens")
    return read / everything if everything else 0.0


def show(found: dict) -> None:
    print(f"\nspent ${found['spent_usd']:.2f}; left:")
    for kind, part in found["parts"].items():
        print(f"  {kind:<32} {part['left']:>3} x ${part['each_usd']:.3f} = ${part['usd']:.2f}")
    print(f"  {'the two chats of the operator':<32}             ${found['miguels_chats_usd']:.2f}")
    print(f"projected total ${found['total_usd']:.2f}, limit ${budget.GO_ON_USD:.0f}: {'the run may start' if found['may_run'] else 'THE RUN MAY NOT START'}")
    if not found["may_run"]:
        print(f"cuts, in this order: {', '.join(f'--cut {c}' for c in CUTS)}" if not found["kinds_without_a_price"]
              else f"the pilot has not run: {', '.join(found['kinds_without_a_price'])}")


# -- the two paid steps --------------------------------------------------------------------------------------------------------


def pilot(session: Session, spent: Callable[[], float]) -> int:
    print("the stand-in's test", flush=True)
    try:
        test = test_stand_in(session)
    except NotAResult as limit:
        print(f"stopped: a call was limited ({limit}). Start the pilot again; what is done is kept.")
        return 3
    print(f"  right: {', '.join(f'{k} {v:.0%} on {test['models'][k]}' for k, v in test['shares'].items())}")
    print("the two controls of every idea", flush=True)
    admissions = admit(session, ideas.every())
    if session.open:
        print("stopped: calls were limited. Start the pilot again; what is done is kept.")
        return 3
    for name, row in admissions.items():
        print(f"  {name}: full spec {scorer.share(row[scorer.CONTROL_FULL]):.0%}, opening alone {scorer.share(row[scorer.CONTROL_OPENING]):.0%}"
              f"{'' if row['admitted'] else '   NOT ADMITTED'}")
    if not all(r["admitted"] for r in admissions.values()):
        print("stopped before the arms: an idea is not admitted. Its probes need a repair by the build session.")
        return 4
    by_id = ideas.by_id()
    two = [by_id[n] for n in PILOT_IDEAS]
    session.run(arm_units(session, two))
    for stage in STAGES:
        session.run(check_units(session, two, stage))
    three = [c for c in broken.cases() if c.id in PILOT_BROKEN]
    for check in (CRITIC, CRITIC_PLAIN, READ, READ_CODE):
        session.run(broken_units(session, three, check))
    found = projection(session.store, spent())
    show(found)
    share = cached_share(session.store)
    print(f"input read from the cache in the chats: {share:.0%}{'' if share >= LEAST_CACHED else '   ERROR: under half'}")
    if session.open:
        print(f"{len(session.open)} units are open after limited calls: start the pilot again")
        return 3
    return 0 if share >= LEAST_CACHED and found["may_run"] else 4


def full(session: Session, spent: Callable[[], float], cuts: tuple[str, ...]) -> int:
    found = projection(session.store, spent(), cuts)
    show(found)
    admissions = [session.early.get(admission_key(i)) for i in ideas.every()]
    if not found["may_run"] or not all(a.get("admitted") for a in admissions) or not session.early.get(stand_in_key()):
        print("refused: the pilot is not finished, an idea is not admitted, or the projection is over the limit")
        return 4
    everyone, by_id, cases = ideas.every(), ideas.by_id(), broken.cases()
    session.run(arm_units(session, everyone))
    if "repeats" not in cuts:
        session.run(arm_units(session, [by_id[n] for n in REPEATED], 2, (DESIGNED,)))
    for stage in STAGES:
        session.run(check_units(session, everyone, stage))
    session.run(broken_units(session, cases, CRITIC))
    for check in (CRITIC_PLAIN, READ):
        session.run(broken_units(session, cases, check))
    session.run(broken_units(session, broken.with_code(cases, "code" in cuts), READ_CODE))
    if "repeats" not in cuts:
        session.run(broken_units(session, critic_twice(cases), CRITIC_AGAIN))
    if "planner" not in cuts:
        session.run(plan_units(session))
    left = [k for keys in expected(cuts).values() for k in keys if not session.store.get(k)]
    print(f"\nspent ${spent():.2f}; {len(left)} units left")
    return 3 if left else 0


def gateway_models(cap_usd: float, in_flight: int) -> Models:
    ledger = Ledger(p22_state() / "ledgers" / "harness.jsonl")
    client = GatewayClient(ledger, budget.SoftStop(cap_usd, in_flight), budget.GATEWAY_URL, run=RUN, source=ev.SOURCE_P22, kind_call=ev.KIND_P22_CALL,
                           kind_refused=ev.KIND_P22_CALL_REFUSED, in_flight=in_flight)
    return Models(client)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--cut", action="append", choices=CUTS, default=[])
    parser.add_argument("--dry-run", action="store_true", help="say what would run and what it would cost, and exit")
    args = parser.parse_args(argv)
    refuse_provider_key()
    cap, in_flight = (budget.PILOT_CAP_USD, budget.PILOT_IN_FLIGHT) if args.pilot else (budget.HARD_CAP_USD, budget.RUN_IN_FLIGHT)
    if len(ideas.every()) != 12:
        print("refused: the four held-out ideas are not on this machine")
        return 2
    if args.dry_run:
        store = Records(p22_state() / "results" / f"{frozen()[:16]}.jsonl")
        print(f"cap ${cap:.0f}, {in_flight} calls at a time, gateway {budget.GATEWAY_URL}; frozen {frozen()[:16]}; {len(store.items())} units done")
        if args.pilot:
            print(f"the pilot: the stand-in's test, the controls of 12 ideas, {', '.join(PILOT_IDEAS)} through {len(ARMS)} arms and {len(STAGES)} checks, "
                  f"and {', '.join(PILOT_BROKEN)} through 4 checks")
        show(projection(store, budget.spend().total(), tuple(args.cut)))
        print("dry run: no call was made.")
        return 0
    models = gateway_models(cap, in_flight)
    if not models.client.reachable():
        print(f"no gateway on {budget.GATEWAY_URL}: start it with `make p22-gateway` in a shell of its own")
        return 2
    session = Session(models, in_flight)
    total = budget.spend()
    try:
        return pilot(session, total.total) if args.pilot else full(session, total.total, tuple(args.cut))
    except BudgetStop:
        print(f"\nstopped at the cap: spent ${total.total():.2f} of ${cap:.0f}. What is done is kept.")
        return 5


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
