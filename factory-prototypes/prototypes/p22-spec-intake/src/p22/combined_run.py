"""The paid steps of the new order (records 0219, 0220): two ideas and a projection, then the other ten.

    python -m p22.combined_run --pilot [--dry-run]
    python -m p22.combined_run [--dry-run]

Results lie apart from those of the first run, under a hash of their own. The stand-in's test and the ideas' admission are
read from the first run.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from statistics import mean
from typing import Callable

from p10.client import BudgetStop
from p10.store import Records
from p22 import budget, checks, combined, ideas, run
from p22.calls import GaveUp, Meter, Models
from p22.ideas import Idea
from p22.run import Unit
from p22.state import p22_state, refuse_provider_key

PATH, CHAT, CRITIC = "combined", "chat", "critic"
STEPS = (CHAT, CRITIC)
FOLDER = "combined"
DONE, LIMITED, LOOK, AT_THE_CAP = 0, 3, 4, 5


def frozen() -> str:
    """Everything the first run froze, and the module of the new order."""
    return run._hash([run.frozen().encode(), *run._sources("combined.py")])


def store_path(base: Path) -> Path:
    return base / FOLDER / "results" / f"{frozen()[:16]}.jsonl"


class Session(run.Session):
    def __init__(self, models: Models, in_flight: int, folder: Path | None = None):
        super().__init__(models, in_flight, folder)
        self.store = Records(store_path(folder or p22_state()))


def key(idea: str, step: str) -> str:
    return f"{PATH}/{idea}/{step}"


def kind(step: str) -> str:
    return f"{PATH}/{step}"


def _finished(session: Session, idea: Idea, unit: str, out: combined.Outcome, stand_in, small: Meter) -> dict:
    return run._finished(session, idea, unit, out, stand_in, small) | {"assumptions": out.draft.assumptions()}


def _chat(session: Session, idea: Idea) -> dict:
    """Steps 1 to 3, and the first score."""
    unit, small = key(idea.id, CHAT), Meter()
    stand_in = run._stand_in(session, idea, small, unit)
    out = combined.form_then_chat(session.models, idea, stand_in, unit=unit)
    return {"step": CHAT, **_finished(session, idea, unit, out, stand_in, small)}


def _critic(session: Session, idea: Idea) -> dict:
    """Steps 4 and 5, and the second score."""
    unit, meter, small = key(idea.id, CRITIC), Meter(), Meter()
    before = session.store.get(key(idea.id, CHAT))
    try:
        found = checks.critic(session.models, meter, before["spec"], idea.accepted, unit=unit)
    except GaveUp as reason:
        found = {"questions": [], "gave_up": str(reason)}
    asked = checks.as_questions(found["questions"])
    row = {"step": CRITIC, "idea": idea.id, "group": idea.group, "found": found, "asked": asked, "check": meter.row()}
    if not asked:  # nothing changed, so nothing is scored again
        return row | {k: before[k] for k in ("end", "spec", "transcript", "scores", "missing", "assumptions")} | {"changed": [], "usd": meter.cost_usd}
    stand_in = run._stand_in(session, idea, small, unit)
    stand_in.given = set(before["stand_in"]["given"])
    out = combined.follow_up(session.models, combined.load_draft(idea, before), stand_in, asked, unit=unit)
    done = _finished(session, idea, unit, out, stand_in, small)
    return row | done | {"changed": run.changed(before["spec"], done["spec"]), "usd": round(done["usd"] + meter.cost_usd, 6)}


def units(session: Session, chosen: list[Idea], step: str) -> list[Unit]:
    work = {CHAT: _chat, CRITIC: _critic}[step]
    return [Unit(key(i.id, step), kind(step), lambda i=i: work(session, i)) for i in chosen if step == CHAT or session.store.get(key(i.id, CHAT))]


def walk(session: Session, chosen: list[Idea]) -> None:
    for step in STEPS:
        session.run(units(session, chosen, step))


def left(store: Records, names: list[str]) -> list[str]:
    return [key(n, s) for n in names for s in STEPS if not store.get(key(n, s))]


def projection(store: Records, spent: float) -> dict:
    """What P22 has spent plus the mean price of each step times what is left of it."""
    rows, parts = list(store.items().values()), {}
    for step in STEPS:
        costs = [r["usd"] for r in rows if r["kind"] == kind(step)]
        open_ones = [k for k in left(store, [i.id for i in ideas.every()]) if k.endswith(f"/{step}")]
        parts[step] = {"left": len(open_ones), "each_usd": round(mean(costs), 4) if costs else 0.0, "usd": round(len(open_ones) * mean(costs), 2) if costs else 0.0}
    total = round(spent + sum(p["usd"] for p in parts.values()), 2)
    priced = all(p["each_usd"] or not p["left"] for p in parts.values())
    return {"spent_usd": round(spent, 2), "parts": parts, "total_usd": total, "priced": priced, "may_run": priced and total <= budget.GO_ON_USD}


def show(found: dict) -> None:
    print(f"\nall of P22 has spent ${found['spent_usd']:.2f}; left of the new order:")
    for step, part in found["parts"].items():
        print(f"  {step:<8} {part['left']:>3} x ${part['each_usd']:.3f} = ${part['usd']:.2f}")
    if not found["priced"]:
        print("no projection yet: the pilot has not run")
        return
    print(f"projected total ${found['total_usd']:.2f}, limit ${budget.GO_ON_USD:.0f}: {'the run may start' if found['may_run'] else 'THE RUN MAY NOT START'}")


def cached_share(store: Records) -> float:
    """The share of the T2 sessions' input that came from the cache."""
    usage = [r["meter"]["usage"] for r in store.items().values() if "meter" in r]
    everything = sum(v for u in usage for k, v in u.items() if k != "output_tokens")
    return sum(u.get("cache_read_input_tokens", 0) for u in usage) / everything if everything else 0.0


def ready(session: Session) -> bool:
    """The first run's test of the stand-in and admission of every idea, unchanged since."""
    return bool(session.early.get(run.stand_in_key())) and all(session.early.get(run.admission_key(i)).get("admitted") for i in ideas.every())


def _open(session: Session) -> int:
    print(f"{len(session.open)} units are open after limited calls: start this step again; what is done is kept")
    return LIMITED


def pilot(session: Session, spent: Callable[[], float]) -> int:
    if not ready(session):
        print("refused: the stand-in's test or an idea's admission from the first run is not here")
        return LOOK
    by_id = ideas.by_id()
    walk(session, [by_id[n] for n in run.PILOT_IDEAS])
    for name in run.PILOT_IDEAS:
        for step in STEPS:
            row = session.store.get(key(name, step))
            print(f"  {name}, after the {step}: {row.get('end', 'open')}, {len(row.get('missing', []))} missing")
    found = projection(session.store, spent())
    show(found)
    if session.open:
        return _open(session)
    share = cached_share(session.store)
    print(f"input read from the cache: {share:.0%}{'' if share >= run.LEAST_CACHED else '   ERROR: under half'}")
    return DONE if found["may_run"] and share >= run.LEAST_CACHED else LOOK


def full(session: Session, spent: Callable[[], float]) -> int:
    found = projection(session.store, spent())
    show(found)
    if left(session.store, list(run.PILOT_IDEAS)) or not found["may_run"] or not ready(session):
        print("refused: the pilot of this version is not finished, or the projection is over the limit")
        return LOOK
    walk(session, ideas.every())
    print(f"\nall of P22 has spent ${spent():.2f}; {len(left(session.store, [i.id for i in ideas.every()]))} units left")
    return _open(session) if session.open else DONE


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--pilot", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="say what would run and what it would cost, and exit")
    args = parser.parse_args(argv)
    refuse_provider_key()
    if len(ideas.every()) != 12:
        print("refused: the four held-out ideas are not on this machine")
        return 2
    cap, in_flight = budget.HARD_CAP_USD, budget.COMBINED_IN_FLIGHT
    if args.dry_run:
        store, names = Records(store_path(p22_state())), run.PILOT_IDEAS if args.pilot else tuple(i.id for i in ideas.every())
        print(f"cap ${cap:.0f}, {in_flight} calls at a time, gateway {budget.GATEWAY_URL}; frozen {frozen()[:16]} on top of {run.frozen()[:16]}")
        print(f"to do: {len(left(store, list(names)))} of {len(names) * len(STEPS)} units, form and chat, then critic and follow-up, for {len(names)} ideas")
        print(f"the first run's test of the stand-in and admission: {'here' if ready(Session(Models(None), in_flight)) else 'MISSING'}")
        show(projection(store, budget.spend().total()))
        print("dry run: no call was made.")
        return DONE
    models = run.gateway_models(cap, in_flight)
    if not models.client.reachable():
        print(f"no gateway on {budget.GATEWAY_URL}: start it with `make p22-gateway` in a shell of its own")
        return 2
    session, total = Session(models, in_flight), budget.spend()
    try:
        return pilot(session, total.total) if args.pilot else full(session, total.total)
    except BudgetStop:
        print(f"\nstopped at the cap: spent ${total.total():.2f} of ${cap:.0f}. What is done is kept.")
        return AT_THE_CAP


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
