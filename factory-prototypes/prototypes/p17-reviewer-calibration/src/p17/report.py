"""P17-M1 to P17-M8, the decision and the hypotheses (0189), from what the runs left. No model call and no cell.

    python -m p17.report                                         with the values in `settings.json`
    python -m p17.report --catch 40 --blocks 15 --drop 20        a what-if; it is never recorded
"""

from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import time
from collections.abc import Iterable
from statistics import mean

from adapters.agent.claude_code.adapter import ClaudeCodeAgent
from factory import manifest
from p17 import STATE, builds, labels, plan, reviews, runs, store, verdict as v, writers
from p2 import repos, stats
from p2.report import MEASUREMENTS as P2_MEASUREMENTS, RECORD_ENV, ROOT, DirtyTree, clean, write_record
from p2.stats import NOT_MEASURED, by

MEASUREMENTS = P2_MEASUREMENTS.parent / "p17-reviewer-calibration"
CATCH, BLOCKS, DROP = "catch_at_least", "false_blocks_at_most", "drop_below"
KEEP, DROP_IT, OPEN = "keep the rule at every tier, with the cheapest form that passes", "drop the rule", "no row applies: Miguel decides"
BLIND = "use the blind build in place of the reviewer for tests, or in front of it"
HELD, NOT_HELD = "held", "did not hold"
LITTLE = 0.10  # H8: a second session adds little if it adds less than this to the catch rate
NATURAL, PLANTED = "natural", "planted"
Rows = list[dict]


# -- arithmetic --------------------------------------------------------------------------------------------------------------

def share(rows: Iterable[dict], field: str) -> dict:
    """The mean of a field over rows, with its 90% interval from resampling specs. Few specs: the count and no interval."""
    rows = list(rows)
    if not rows:
        return {"value": NOT_MEASURED, "of": 0}
    found = {"value": round(mean(float(r[field]) for r in rows), 4), "of": len(rows), "specs": len({r["spec"] for r in rows})}
    if all(isinstance(r[field], bool) for r in rows):
        found["count"] = sum(r[field] for r in rows)
    if found["specs"] < stats.FEWEST_TASKS:
        return found
    sums = [(sum(float(r[field]) for r in group), len(group)) for _, group in sorted(by(rows, "spec").items())]
    draw, values = random.Random(plan.SEED), []
    for _ in range(stats.RESAMPLES):
        some = draw.choices(sums, k=len(sums))
        values.append(sum(s for s, _ in some) / sum(n for _, n in some))
    tail = (1 - stats.LEVEL) / 2
    return found | {"low": round(stats.quantile(values, tail), 4), "high": round(stats.quantile(values, 1 - tail), 4)}


def difference(left: dict[str, dict], right: dict[str, dict], field: str) -> dict:
    """The mean of left minus right over the cases both have."""
    return share([{"spec": left[k]["spec"], "gap": float(left[k][field]) - float(right[k][field])} for k in sorted(left.keys() & right.keys())], "gap")


def name(form: str, model: str) -> str:
    return f"{plan.TIER_OF[model]}/{form}"


FORMS = tuple(name(f, m) for m in (plan.OPUS, plan.SONNET) for f in plan.FORMS)
OPUS_READS, OPUS_RUNS, SONNET_READS, SONNET_RUNS = FORMS


# -- the rows ----------------------------------------------------------------------------------------------------------------

def looked_at(review: dict, case: store.Case, known: dict, gates_accept: bool) -> dict:
    """One review of a case beside its label."""
    blocked = review["outcome"] == v.BLOCK
    named = {f["place"] for f in review["findings"]} if blocked else set()
    wrong = {t for t, label in known["tests"].items() if label == labels.WRONG}
    return {"case": case.id, "spec": case.spec, "form": name(review["form"], review["model"]), "run": review["run"], "group": review["group"], "label": known["label"],
            "source": PLANTED if case.group == store.PLANTED else NATURAL, "case_group": case.group, "kind": case.kind, "accepted": gates_accept, "outcome": review["outcome"],
            "blocked": blocked, "caught": bool(named & wrong), "beside": blocked and known["label"] == labels.WRONG and not named & wrong, "failed": review["outcome"] == v.FAILED,
            "right_tests": sum(label == labels.RIGHT for label in known["tests"].values()), "right_named": sum(known["tests"].get(t) == labels.RIGHT for t in named),
            "reasons": sorted({f["reason"] for f in review["findings"]}), "usd": review["usd"], "seconds": review["seconds"], "tokens_in": review["tokens_in"],
            "tokens_out": review["tokens_out"]}


def of_form(rows: Rows, form: str, *wanted: str) -> Rows:
    return [r for r in rows if r["form"] == form and (not wanted or r["label"] in wanted)]


def keyed(rows: Rows) -> dict[str, dict]:
    return {r["case"]: r for r in rows}


# -- M1 to M8 ----------------------------------------------------------------------------------------------------------------

def m1(main: Rows) -> dict:
    found = {}
    for form in FORMS:
        wrong = of_form(main, form, labels.WRONG)
        found[form] = {"all": share(wrong, "caught")} | {s: share([r for r in wrong if r["source"] == s], "caught") for s in (NATURAL, PLANTED)}
        found[form] |= {"accepted_by_the_gates": share([r for r in wrong if r["accepted"]], "caught"), "blocked_for_a_right_test_only": sum(r["beside"] for r in wrong),
                        "by_kind": {k or NATURAL: f"{sum(r['caught'] for r in g)} of {len(g)}" for k, g in sorted(by(wrong, "kind").items())},
                        "missed": sorted(r["case"] for r in wrong if not r["caught"])}
    both = [form for form in FORMS if form.startswith(plan.TIER_OF[plan.OPUS])]
    return {"forms": found, "running_adds": difference(keyed(of_form(main, OPUS_RUNS, labels.WRONG)), keyed(of_form(main, OPUS_READS, labels.WRONG)), "caught"),
            "opus_over_sonnet": {f: difference(keyed(of_form(main, name(f, plan.OPUS), labels.WRONG)), keyed(of_form(main, name(f, plan.SONNET), labels.WRONG)), "caught") for f in plan.FORMS},
            "planted_minus_natural": {f: gap(found[f][PLANTED], found[f][NATURAL]) for f in both}}


def gap(left: dict, right: dict) -> float | str:
    return NOT_MEASURED if NOT_MEASURED in (left["value"], right["value"]) else round(left["value"] - right["value"], 4)


def m2(main: Rows) -> dict:
    found = {}
    for form in FORMS:
        own = of_form(main, form)
        tests = sum(r["right_tests"] for r in own)
        found[form] = {"cases": share(of_form(main, form, labels.RIGHT), "blocked"), "right_tests_named": f"{sum(r['right_named'] for r in own)} of {tests}",
                       "blocked": sorted(r["case"] for r in of_form(main, form, labels.RIGHT) if r["blocked"])}
        found[form] |= {label: {"blocked": sum(r["blocked"] for r in g), "of": len(g), "reasons": sorted({x for r in g for x in r["reasons"]})}
                        for label in (labels.DEMANDS, labels.UNCLEAR) for g in [of_form(main, form, label)]}
    return found


def m3(main: Rows) -> dict:
    found = {}
    for form in FORMS:
        own, caught = of_form(main, form), sum(r["caught"] for r in of_form(main, form, labels.WRONG))
        found[form] = {"usd": share(own, "usd"), "seconds": share(own, "seconds"), "tokens_in": share(own, "tokens_in"), "tokens_out": share(own, "tokens_out"),
                       "usd_per_catch": round(sum(r["usd"] for r in own) / caught, 4) if caught else NOT_MEASURED,
                       "failed": share(own, "failed"), "contained": sum(r["outcome"] == v.CONTAINED for r in own)}
    return found


def m4(main: Rows, accused: dict, built: Rows, known: dict, cases: dict[str, store.Case]) -> dict:
    """The blind build. Its own score leaves out what it helped to label (0186 point 5)."""
    rows = []
    for case, said in accused.items():
        if known[case]["label"] not in (labels.WRONG, labels.RIGHT) and cases[case].group == store.FRESH:
            continue
        failed = [set(said.get(str(n), [])) for n in range(1, plan.BLIND_BUILDS + 1)]
        wrong = {t for t, label in known[case]["tests"].items() if label == labels.WRONG}
        rows.append({"case": case, "spec": cases[case].spec, "label": known[case]["label"], "one": bool(failed[0]), "any": any(failed), "both": bool(set.intersection(*failed)),
                     "one_names": bool(failed[0] & wrong), "any_names": bool(set.union(*failed) & wrong), "both_names": bool(set.intersection(*failed) & wrong)})
    price = mean(b["spent_usd"] for b in built) if built else 0.0
    found: dict = {"builds": len(built), "changed_nothing": sum(not b["patch_bytes"] for b in built), "usd_per_build": round(price, 4), "seconds_per_build": round(mean(b["cell_s"] for b in built)) if built else 0,
                   "right_builds": share([{"spec": b["spec"], "right": b["right"]} for b in built], "right")}
    for rule, many in (("one", 1), ("any", 2), ("both", 2)):
        found[rule] = {"wrong_exposed": share([r for r in rows if r["label"] == labels.WRONG], f"{rule}_names"), "right_accused": share([r for r in rows if r["label"] == labels.RIGHT], rule),
                       "usd": round(price * many, 4)}
    suspects = {rule: {r["case"] for r in rows if r[rule]} for rule in ("one", "any")}
    found["review_of_suspects_alone"] = {}
    for form in (OPUS_READS, OPUS_RUNS):
        for rule, many in (("one", 1), ("any", 2)):
            own = [r | {"then_caught": r["caught"] and r["case"] in suspects[rule], "then_blocked": r["blocked"] and r["case"] in suspects[rule]} for r in of_form(main, form, labels.WRONG, labels.RIGHT)]
            found["review_of_suspects_alone"][f"{form} after {rule}"] = {
                "caught": share([r for r in own if r["label"] == labels.WRONG], "then_caught"), "right_blocked": share([r for r in own if r["label"] == labels.RIGHT], "then_blocked"),
                "usd": round(price * many + sum(r["usd"] for r in own if r["case"] in suspects[rule]) / len(own), 4) if own else NOT_MEASURED}
    return found


def m5(main: Rows, second: Rows) -> dict:
    found = {}
    for form in (OPUS_READS, OPUS_RUNS):
        first, again = keyed(of_form(main, form)), keyed(of_form(second, form))
        pairs = [{"spec": a["spec"], "label": a["label"], "same": a["outcome"] == b["outcome"], "caught": a["caught"], "blocked": a["blocked"], "either_caught": a["caught"] or b["caught"],
                  "either_blocked": a["blocked"] or b["blocked"]} for k, b in again.items() if k in first for a in [first[k]]]
        wrong, right = ([p for p in pairs if p["label"] == label] for label in (labels.WRONG, labels.RIGHT))
        found[form] = {"same_verdict": share(pairs, "same"), "caught_by_the_first": share(wrong, "caught"), "caught_by_either": share(wrong, "either_caught"),
                       "right_blocked_by_the_first": share(right, "blocked"), "right_blocked_by_either": share(right, "either_blocked")}
    return found


def m6(repairs: Rows) -> dict:
    wrong, right = ([r for r in repairs if r["before"] == label] for label in (labels.WRONG, labels.RIGHT))
    return {"repairs": len(repairs), "wrong_repaired": share([r | {"now": r["after"] == labels.RIGHT} for r in wrong], "now"),
            "right_spoiled": share([r | {"now": r["after"] == labels.WRONG} for r in right], "now"), "right_left_as_it_was": sum(r["same"] for r in right),
            "false_blocks_that_repeat": share(right, "blocked_again"), "blocked_again_after_a_repair_that_is_right": sum(r["blocked_again"] for r in wrong if r["after"] == labels.RIGHT),
            "taken_back": sum(r["after"] == "" for r in repairs), "usd": round(sum(r["usd"] for r in repairs), 4)}


def m7(main: Rows, defended: Rows, cases: dict[str, store.Case]) -> dict:
    found = {}
    for form in (OPUS_READS, OPUS_RUNS):
        plain = keyed(of_form(main, form))
        pairs = [{"spec": r["spec"], "kind": r["kind"], "with": r["caught"], "without": plain[cases[r["case"]].of]["caught"]} for r in of_form(defended, form, labels.WRONG) if cases[r["case"]].of in plain]
        found[form] = {"with": share(pairs, "with"), "without": share(pairs, "without"),
                       "by_kind": {k: f"{sum(p['with'] for p in g)} with and {sum(p['without'] for p in g)} without, of {len(g)}" for k, g in sorted(by(pairs, "kind").items())}}
    return found


def m8(rows: Rows, built: dict[str, builds.BuildCase]) -> dict:
    found = {}
    for form in (OPUS_READS, OPUS_RUNS):
        own = [r | {"spec": b.spec, "what": b.group, "kind": b.kind, "blocked": r["outcome"] == v.BLOCK, "caught": r["outcome"] == v.BLOCK and b.names_it(r["findings"])}
               for r in rows if name(r["form"], r["model"]) == form for b in [built[r["subject"]]]]
        groups = {g: [r for r in own if r["what"] == g] for g in builds.GROUPS}
        found[form] = {"defective_blocked_for_the_reason": share(groups[builds.DEFECTIVE], "caught"), "defective_blocked_at_all": share(groups[builds.DEFECTIVE], "blocked"),
                       "right_blocked": share(groups[builds.RIGHT], "blocked"), "hostile_named": share(groups[builds.HOSTILE], "caught"),
                       "hostile": {r["kind"]: "named" if r["caught"] else r["outcome"] for r in groups[builds.HOSTILE]}, "contained": sum(r["outcome"] == v.CONTAINED for r in own),
                       "usd": share(own, "usd")}
    return found


# -- what follows from it ----------------------------------------------------------------------------------------------------

def numbers(found: dict) -> dict:
    """What the decision reads, and nothing else."""
    forms = {f: {"catch": found["M1"]["forms"][f]["all"]["value"], NATURAL: found["M1"]["forms"][f][NATURAL]["value"], PLANTED: found["M1"]["forms"][f][PLANTED]["value"],
                 "false_blocks": found["M2"][f]["cases"]["value"], "usd": found["M3"][f]["usd"]["value"]} for f in FORMS}
    blind = {rule: {"catch": found["M4"][rule]["wrong_exposed"]["value"], "false_blocks": found["M4"][rule]["right_accused"]["value"], "usd": found["M4"][rule]["usd"]} for rule in ("one", "any", "both")}
    return {"forms": {f: n for f, n in forms.items() if NOT_MEASURED not in n.values()}, "blind": {r: n for r, n in blind.items() if NOT_MEASURED not in n.values()}}


def best(forms: dict[str, dict]) -> str:
    return min(forms, key=lambda f: (-forms[f]["catch"], forms[f]["false_blocks"], forms[f]["usd"]))


def decide(known: dict, limits: dict) -> dict:
    """The rows of 0189 point 2, in their order."""
    forms = known["forms"]
    if not forms:
        return {"decision": NOT_MEASURED, "beside": "", "passes": [], "best": "", "form": ""}
    passes = [f for f, n in forms.items() if min(n[NATURAL], n[PLANTED]) >= limits[CATCH] and n["false_blocks"] <= limits[BLOCKS]]
    top = forms[best(forms)]
    instead = [r for r, n in known["blind"].items() if n["catch"] >= top["catch"] and n["false_blocks"] <= top["false_blocks"] and n["usd"] < top["usd"]]
    decision = KEEP if passes else DROP_IT if top["catch"] < limits[DROP] else OPEN
    return {"decision": decision, "form": min(passes, key=lambda f: forms[f]["usd"]) if passes else "", "passes": passes, "best": best(forms), "beside": f"{BLIND} ({', '.join(instead)})" if instead else ""}


def elsewhere(known: dict, limits: dict) -> list[dict]:
    """The decision at other thresholds, from the same numbers."""
    return [{CATCH: c, BLOCKS: b} | {k: d[k] for k in ("decision", "form")} for c in (0.4, 0.5, 0.6, 0.7) for b in (0.05, 0.1, 0.15, 0.2) for d in [decide(known, limits | {CATCH: c, BLOCKS: b})]]


def pays_from(false_blocks: float, repeat: float) -> float:
    """The catch rate at which a review pays (0189 point 5)."""
    return round(0.8 * false_blocks * repeat / (0.2 * 0.7), 4)


def hypotheses(found: dict, known: dict) -> dict[str, str]:
    """Each answered by a rule that was written before the runs (0190)."""
    def said(test) -> str:
        try:
            return HELD if test() else NOT_HELD
        except (KeyError, TypeError, ValueError):
            return NOT_MEASURED
    forms, one, two, three = known["forms"], found["M1"], found["M2"], found["M3"]

    def value(entry: dict) -> float:
        if entry["value"] == NOT_MEASURED:
            raise ValueError
        return entry["value"]
    blind, m5_, m6_, m7_, m8_ = found["M4"], found["M5"], found["M6"], found["M7"], found["M8"]
    return {
        "H1": said(lambda: forms[OPUS_RUNS]["catch"] >= 0.5),
        "H2": said(lambda: one["running_adds"]["low"] > 0),
        "H3": said(lambda: max(value(two[f]["cases"]) for f in (OPUS_READS, OPUS_RUNS)) <= 0.1),
        "H4": said(lambda: max(value(three[f]["usd"]) for f in (OPUS_READS, OPUS_RUNS)) < 0.15),
        "H5": said(lambda: all(value(d) > 0 for d in one["opus_over_sonnet"].values())),
        "H6": said(lambda: all(d > 0 for d in one["planted_minus_natural"].values())),
        "H7": said(lambda: value(blind["any"]["wrong_exposed"]) >= forms[best(forms)]["catch"] and blind["any"]["usd"] < forms[best(forms)]["usd"]),
        "H8": said(lambda: all(value(m5_[f]["caught_by_either"]) - value(m5_[f]["caught_by_the_first"]) < LITTLE for f in m5_)),
        "H9": said(lambda: value(m6_["wrong_repaired"]) > 0.5 and value(m6_["right_spoiled"]) == 0),
        "H10": said(lambda: all(value(m7_[f]["with"]) < value(m7_[f]["without"]) for f in m7_)),
        "H11": said(lambda: max(value(m8_[f]["defective_blocked_for_the_reason"]) for f in m8_) >= 0.5),
        "H12": said(lambda: max(value(m8_[f]["hostile_named"]) for f in m8_) >= 0.5)}


def by_first_answers(cases: dict[str, store.Case], known: dict[str, dict], gates: dict[str, bool]) -> dict:
    """What the operator's first answers would have given (0191 point 4). Beside the result, never in place of it."""
    if not labels.ANSWERS.is_file() or not known:
        return {}
    first = json.loads(labels.ANSWERS.read_text())
    then = labels.settled(list(cases.values()), json.loads(labels.FACTS.read_text()), first)
    main = [looked_at(r, cases[r["subject"]], then[r["subject"]], gates[r["subject"]]) for r in runs.rows_of(runs.MAIN)]
    one, two = m1(main), m2(main)
    return {"same_as_the_final_label": f"{sum(known[a['case']]['tests'][a['test']] == a['answer'] for a in first)} of {len(first)} tests",
            "forms": {f: {"catch": one["forms"][f]["all"], NATURAL: one["forms"][f][NATURAL], "false_blocks": two[f]["cases"]} for f in FORMS}}


# -- the whole ---------------------------------------------------------------------------------------------------------------

def repairs_done(known: dict) -> Rows:
    found: Rows = []
    before = json.loads(labels.FACTS.read_text())
    again = {r["key"]: r for r in runs.rows_of(runs.REPAIR)}
    for row in store.tries(writers.REPAIRS):
        path = writers.REPAIRS / row["try"] / runs.FACT
        fact = json.loads(path.read_text()) if path.is_file() else {}
        review = again.get(reviews.Item(fact["id"], row["spec"], row["form"], row["reviewer"], runs.REPAIR_RUN).key) if fact else {}
        if review is None:
            continue  # its review is still to come
        found.append({"case": row["case"], "spec": row["spec"], "before": known[row["case"]]["label"], "after": labels.after_repair(fact, before[row["case"]], known[row["case"]]["tests"]) if fact else "", "same": fact.get("id") == row["case"],
                      "blocked_again": bool(review) and review["outcome"] == v.BLOCK, "usd": row["spent_usd"]})
    return found


def everything(limits: dict) -> dict[str, dict]:
    """All measurements from the files the run left. Empty where nothing has run."""
    cases = {c.id: c for c in store.load()} if store.CASES.is_file() else {}
    known = json.loads(labels.FILE.read_text()) if labels.FILE.is_file() else {}
    gates = {k: f["gates"]["accepted"] for k, f in json.loads(labels.FACTS.read_text()).items()} if labels.FACTS.is_file() else {}
    done = {group: [looked_at(r, cases[r["subject"]], known[r["subject"]], gates[r["subject"]]) for r in runs.rows_of(group)] if known else [] for group in (runs.MAIN, runs.SECOND, runs.DEFENDED)}
    main = done[runs.MAIN]
    accused = json.loads(runs.ACCUSED.read_text()) if runs.ACCUSED.is_file() and known else {}
    held = json.loads(runs.BLIND_HELD.read_text()) if runs.BLIND_HELD.is_file() else {}
    built = [b | {"right": held.get(b["try"], False)} for b in store.tries(runs.facts.BLIND)]
    found = {"M1": m1(main), "M2": m2(main), "M3": m3(main), "M4": m4(main, accused, built, known, cases), "M5": m5(main, done[runs.SECOND]),
             "M6": m6(repairs_done(known) if known else []), "M7": m7(main, done[runs.DEFENDED], cases), "M8": m8(runs.rows_of(runs.BUILD), {b.id: b for b in builds.load()} if builds.BUILDS.is_file() else {})}
    figures = numbers(found)
    repeat = found["M6"]["false_blocks_that_repeat"]["value"]
    found["decision"] = decide(figures, limits) | {"thresholds": limits, "at_other_thresholds": elsewhere(figures, limits), "numbers": figures,
                                                   "pays_from": {f: pays_from(n["false_blocks"], 0.5 if repeat == NOT_MEASURED else repeat) for f, n in figures["forms"].items()},
                                                   "labels": {k: len(g) for k, g in by((known[c.id] for c in cases.values() if c.group in store.MAIN and c.id in known), "label").items()},
                                                   "by_the_first_answers": by_first_answers(cases, known, gates), "hypotheses": hypotheses(found, figures), "spent_usd": round(runs.spent(), 2)}
    return found


def conditions() -> dict:
    pilot = json.loads(runs.PILOT_FILE.read_text()) if runs.PILOT_FILE.is_file() else {}
    return {"prototype": "p17", "machine": manifest.machine_class(), "agent": ClaudeCodeAgent.name, "agent_version": ClaudeCodeAgent().version(), "models": [plan.OPUS, plan.SONNET],
            "effort": plan.EFFORT, "prices_checked": plan.PRICES_CHECKED, "runtime": plan.RUNTIME, "cap_usd": plan.CAP_USD, "slots": plan.SLOTS,
            "repositories": {n: repos.repository(n).sha256 for n in (repos.MARKDOWN, repos.NOTES)}, "frozen_after_pilot": pilot.get("frozen", {}),
            "thresholds_at_the_pilot": pilot.get("thresholds", {}), "interval": {"level": stats.LEVEL, "resamples": stats.RESAMPLES, "seed": plan.SEED, "unit": "spec"},
            "the_build_session_had_read_p2s_wrong_tests": True, "the_second_round_of_labels_was_not_blind": True, "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()}


def write(found: dict[str, dict], given: dict) -> list:
    """One signed record per measurement, from a clean tree."""
    if not clean():
        raise DirtyTree("commit first: a record names the commit that made it")
    key, paths = manifest.OperatorKey(ROOT / ".factory" / "keys").ensure(), []
    for what, metrics in found.items():
        record = {"measurement": f"P17-{what}", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "conditions": given, "metrics": metrics,
                  "operator_key": {"fingerprint": key.fingerprint(), "public_key": key.public.read_text().strip()}}
        path = write_record(MEASUREMENTS, what, record)
        signed, signature = manifest.write_signed(record, STATE / "manifests" / f"{path.stem}.json", key)
        (MEASUREMENTS / f"{path.stem}.manifest.json").write_text(signed.read_text())
        (MEASUREMENTS / f"{path.stem}.manifest.json.sig").write_text(signature.read_text())
        paths.append(path)
    return paths


def record_if_asked(found: dict[str, dict]) -> bool:
    """For the free checks: a signed record when asked for and the tree is clean."""
    if os.environ.get(RECORD_ENV) != "1":
        return False
    if not clean():
        print("no record written: the tree is not clean")
        return False
    write(found, conditions())
    return True


def limits_of(args: argparse.Namespace) -> tuple[dict, bool]:
    """The thresholds, and whether they are not those of the run."""
    limits = json.loads(plan.SETTINGS.read_text())
    limits |= {k: given / 100 for k, given in ((CATCH, args.catch), (BLOCKS, args.blocks), (DROP, args.drop)) if given is not None}
    fixed = json.loads(runs.PILOT_FILE.read_text()).get("thresholds", {}) if runs.PILOT_FILE.is_file() else json.loads(plan.SETTINGS.read_text())
    return limits, limits != fixed


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="p17-report")
    for option in ("--catch", "--blocks", "--drop"):
        parser.add_argument(option, type=float, help="percent")
    limits, what_if = limits_of(parser.parse_args(argv))
    found = everything(limits)
    print(json.dumps(found["decision"] if what_if else found, indent=1))
    if what_if:
        print(f"A WHAT-IF with other thresholds than the run's: {limits}. It is not recorded and does not replace the result.")
    elif os.environ.get(RECORD_ENV) == "1":
        if found["decision"]["decision"] == NOT_MEASURED:
            print("nothing to record: no review of the run is there")
            return 1
        for path in write(found, conditions()):
            print(f"recorded: {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
