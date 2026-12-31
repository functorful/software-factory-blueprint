"""OPERATOR STEP: Sonnet with a cell reviews the right changes it has not seen (0192). Then M2b, from those and the first ones together.

    python -m p17.more_right run --key <handle> [--dry-run]      python -m p17.more_right report
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from math import comb
from pathlib import Path
from statistics import mean

from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
from p17 import labels, plan, report, runs, store, verdict as v
from p17.reviews import Item
from p2 import experiment as ex
from p2.report import RECORD_ENV
from p2.session import KEY_ENV, Session, runtime_named
from p2.workers import ROW

GROUP = "more-right"
LABEL = "p17-more-right"  # its ledgers, and so its cap, are its own
CAP_USD = 3.0
MEASUREMENT = "M2b"
SURE = 0.95  # of the one-sided bound
SHOWN, PASSES, FAILS = "shown to be under the limit", "passes on the measured share, not shown to be under the limit", "no longer passes"


# -- the reviews -------------------------------------------------------------------------------------------------------------

def of_sonnet_with_a_cell(rows: list[dict]) -> list[dict]:
    return [r for r in rows if (r["model"], r["form"]) == (plan.SONNET, plan.RUNS)]


def unseen(cases: list[store.Case], known: dict[str, dict], main: list[dict]) -> list[Item]:
    """One review of every right change that this form has not seen in the run, in a drawn order."""
    seen = {r["subject"] for r in of_sonnet_with_a_cell(main)}
    left = [c for c in cases if c.group in store.MAIN and known[c.id]["label"] == labels.RIGHT and c.id not in seen]
    return [Item(c.id, c.spec, plan.RUNS, plan.SONNET, group=GROUP) for c in runs.picked(left, len(left), random.Random(plan.SEED))]


def items() -> list[Item]:
    return unseen(store.load(), labels.frozen(), runs.rows_of(runs.MAIN))


def projected(many: int) -> float:
    """At the mean price of the right changes this form has reviewed."""
    known = labels.frozen()
    return many * mean(r["usd"] for r in of_sonnet_with_a_cell(runs.rows_of(runs.MAIN)) if known[r["subject"]]["label"] == labels.RIGHT)


def spent() -> float:
    return runs.spent((LABEL,))


def review(session: Session, secrets: tuple[str, ...]) -> int:
    changed = ex.changes(runs.frozen(session), json.loads(runs.PILOT_FILE.read_text())["frozen"])
    if changed:
        raise runs.Refused(f"changed since the pilot: {changed}. These reviews could not be read together with the first ones")
    wanted = items()
    print(f"{len(wanted)} reviews", flush=True)
    if not runs.Run(session, secret_values=secrets).all_reviews(wanted):
        return 1
    print(f"spent on this step: ${spent():.2f}. Next: make p17-more-report")
    return 0


# -- what they say -----------------------------------------------------------------------------------------------------------

def upper_bound(count: int, of: int, sure: float = SURE) -> float:
    """The largest rate at which this few or fewer of so many still has a chance of 1 - `sure`. Exact binomial, by halving."""
    if count >= of:
        return 1.0
    low, high = 0.0, 1.0
    for _ in range(50):
        rate = (low + high) / 2
        chance = sum(comb(of, k) * rate**k * (1 - rate) ** (of - k) for k in range(count + 1))
        low, high = (rate, high) if chance > 1 - sure else (low, rate)
    return round(high, 4)


def reading(blocked: int, of: int, limit: float) -> str:
    """The rule of 0192 point 3."""
    return FAILS if blocked / of > limit else SHOWN if upper_bound(blocked, of) <= limit else PASSES


def counted(rows: list[dict], field: str, limit: float) -> dict:
    share = report.share(rows, field)
    return share | {"upper_bound": upper_bound(share["count"], share["of"]), "says": reading(share["count"], share["of"], limit)}


def measured(first: list[dict], more: list[dict], limit: float) -> dict:
    """The false blocks of Sonnet with a cell over all right changes. Counts alone: a case is not named (0192 point 6)."""
    rows = [r | {"no_pass": r["blocked"] or r["failed"]} for r in first + more]
    tests = sum(r["right_tests"] for r in rows)
    return {"first": {"of": len(first), "blocked": sum(r["blocked"] for r in first), "no_verdict": sum(r["failed"] for r in first)},
            "more": {"of": len(more), "blocked": sum(r["blocked"] for r in more), "no_verdict": sum(r["failed"] for r in more)},
            "blocked": counted(rows, "blocked", limit), "blocked_or_no_verdict": counted(rows, "no_pass", limit),
            "right_tests_named": f"{sum(r['right_named'] for r in rows)} of {tests}", "reasons": sorted({x for r in rows if r["blocked"] for x in r["reasons"]}),
            "usd_more": report.share(more, "usd"), "seconds_more": report.share(more, "seconds")}


def everything() -> dict:
    """M2b, and the decision of 0189 with this count in place of the first one. {} while a review is missing."""
    limits, wanted = json.loads(plan.SETTINGS.read_text()), items()
    done = {r["subject"]: r for r in runs.rows_of(GROUP)}
    if not wanted or {i.subject for i in wanted} - done.keys():
        print(f"{len(done)} of {len(wanted)} reviews are there: no result before all are")
        return {}
    cases, known = {c.id: c for c in store.load()}, labels.frozen()
    gates = {k: f["gates"]["accepted"] for k, f in json.loads(labels.FACTS.read_text()).items()}

    def looked(rows: list[dict]) -> list[dict]:
        return [r for r in (report.looked_at(r, cases[r["subject"]], known[r["subject"]], gates[r["subject"]]) for r in rows) if r["label"] == labels.RIGHT]
    more = looked(list(done.values()))
    found = measured(looked(of_sonnet_with_a_cell(runs.rows_of(runs.MAIN))), more, limits[report.BLOCKS])
    figures = report.numbers(report.everything(limits))
    if report.SONNET_RUNS in figures["forms"]:  # a run in small may lack one of its rates
        figures["forms"][report.SONNET_RUNS]["false_blocks"] = found["blocked"]["value"]
    return found | {"limit": limits[report.BLOCKS], "decision_with_this_count": report.decide(figures, limits), "spent_usd": round(spent(), 2), "spent_on_all_of_p17_usd": round(runs.spent() + spent(), 2)}


def show_blocked() -> None:
    """For the operator's screen alone: which changes were blocked and why, so that a check can be run."""
    for row in runs.rows_of(GROUP):
        if row["outcome"] != v.NO_OBJECTION:
            print(f"  {row['key']}: {row['outcome']} {[(f['place'].split('::')[-1], f['reason'], f['text']) for f in row['findings']]}")


# -- the command -------------------------------------------------------------------------------------------------------------

def missing(key: Path | None, dry: bool) -> list[str]:
    problems = runs.ready(key, dry, AppleContainerRuntime())
    if not runs.PILOT_FILE.is_file() or not runs.PLAN_FILE.is_file() or [i for i in json.loads(runs.PLAN_FILE.read_text()) if not (runs.reviews.REVIEWS / Item(**i).key / ROW).is_file()]:
        problems.append("the run is not at its end: make p17-run first")
    try:
        labels.frozen()
    except labels.NotFrozen as exc:
        problems.append(str(exc))
    return problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="p17-more-right")
    parser.add_argument("what", choices=("run", "report"))
    parser.add_argument("--key", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.what == "report":
        found = everything()
        if not found:
            return 1
        print(json.dumps(found, indent=1))
        show_blocked()
        if os.environ.get(RECORD_ENV) == "1":
            for path in report.write({MEASUREMENT: found}, report.conditions() | {"cap_usd_of_this_step": CAP_USD}):
                print(f"recorded: {path.name}")
        return 0
    problems = missing(args.key, args.dry_run)
    print(f"P17 more right changes: paid so far ${spent():.2f} of ${CAP_USD:.0f} for this step, and ${runs.spent():.2f} for the rest of P17. {plan.SONNET}, effort {plan.EFFORT}. "
          f"Prices checked {plan.PRICES_CHECKED}: check them again today against shared/factory/prices.json.")
    if args.dry_run:
        try:
            wanted = items()
            left = [i for i in wanted if not (runs.reviews.REVIEWS / i.key / ROW).is_file()]
            print(f"{len(left)} of {len(wanted)} reviews are left, one of each right change this form has not seen; about ${projected(len(left)) if left else 0:.2f}")
        except labels.NotFrozen:
            print("the reviews cannot be listed without the labels")
        print("before a real run: " + ("; ".join(problems) or "nothing is missing") + "\ndry run: nothing was started and nothing was paid.")
        return 0
    if problems:
        print("refused:\n- " + "\n- ".join(problems))
        return 2
    session = runs.paid(runtime_named(plan.RUNTIME), LABEL, CAP_USD, spent())
    try:
        return review(session, (os.environ[KEY_ENV],))
    except runs.Refused as exc:
        print(f"refused: {exc}")
        return 2
    finally:
        session.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
