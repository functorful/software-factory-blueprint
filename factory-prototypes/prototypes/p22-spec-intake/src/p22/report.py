"""M1 to M8 from the stored results (record 0207). Every number comes from rows that are published beside it.

    python -m p22.report             # print them
    python -m p22.report --record          # sign and write them, from a clean tree
    python -m p22.report --record m1 m8    # only these
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from statistics import mean

from factory import manifest
from p10.store import Records
from p2 import stats
from p22 import broken, budget, checks, form, ideas, judge, labels, live, person, planner, run, scorer
from p22.ideas import OBSERVED, REAL
from p22.state import ROOT, p22_state

NOT_MEASURED = "not measured"
OPENING = "opening-alone"
AS_RUN, REPAIRED = "as_run", "with_the_schema_fault_repaired"
KINDS_OF_CASE = (form.NORMAL, *form.CASES)
P2_PAID = {"abbr-first-only", "table-short-rows", "text-preview", "title-tidy"}


class Results:
    def __init__(self, store: Records, early: Records):
        self.store, self.early = store, early
        self.by_id = ideas.by_id()

    def arms(self, repeats: bool = False) -> list[dict]:
        return [r for r in self.store.items().values() if r["kind"].startswith(run.ARM) and (repeats or r["run"] == 1)]

    def stages(self) -> list[dict]:
        return [r for r in self.store.items().values() if r["kind"].startswith(run.CHECKS)]

    def broken(self) -> list[dict]:
        return [r for r in self.store.items().values() if r["kind"].startswith(run.BROKEN)]

    def admissions(self) -> dict[str, dict]:
        return {n: self.early.get(run.admission_key(i)) for n, i in self.by_id.items() if self.early.get(run.admission_key(i))}


def _share(rows: list[dict], verdict: str = scorer.RECOVERED) -> float:
    return sum(r["verdict"] == verdict for r in rows) / len(rows)


def _table(rows: list[dict]) -> dict:
    if not rows:
        return {"recovered": NOT_MEASURED}
    return {"recovered": stats.interval(rows, _share), "wrong": round(_share(rows, scorer.WRONG), 4), "missing": round(_share(rows, scorer.MISSING), 4), "probes": len(rows)}


def _between(first: list[dict], second: list[dict]) -> dict:
    """How much more the first arm recovers, resampling ideas that both have."""
    rows = [r | {"side": 1} for r in first] + [r | {"side": 2} for r in second]
    return stats.interval(rows, lambda rs: _share([r for r in rs if r["side"] == 1]) - _share([r for r in rs if r["side"] == 2])) if first and second else {"value": NOT_MEASURED}


def first_came(log: list[dict]) -> Counter:
    """How each fact came out the first time. A fact already given is sent again when another question touches it, and is not counted again."""
    given: set[str] = set()
    found: Counter = Counter()
    for row in log:
        new = set(row["sent"]) - given
        found[row["via"]] += len(new)
        given |= new
    return +found


def m1(res: Results) -> dict:
    probes = {OPENING: [r for a in res.admissions().values() for r in a[scorer.CONTROL_OPENING]],
              "full-spec": [r for a in res.admissions().values() for r in a[scorer.CONTROL_FULL]]}
    for row in res.arms():
        probes.setdefault(row["arm"], []).extend(row["scores"])
    group = {n: i.group for n, i in res.by_id.items()}
    held_out = {n for n, i in res.by_id.items() if i.held_out}
    cuts = {"all": lambda r: True, "real_changes": lambda r: group[r["task"]] == REAL, "other_ideas": lambda r: group[r["task"]] != REAL,
            "held_out_ideas": lambda r: r["task"] in held_out, "observed_facts": lambda r: r["source"] == OBSERVED, "facts_not_observed": lambda r: r["source"] != OBSERVED}
    cuts |= {f"case_{c}": lambda r, c=c: r["case"] == c for c in KINDS_OF_CASE}
    get = lambda arm: probes.get(arm, [])  # noqa: E731
    listed_gain, model_gain = _between(get(run.CHAT_T2_LIST), get(run.CHAT_T2)), _between(get(run.CHAT_T3), get(run.CHAT_T2))
    logs = {arm: {str(most): round(sum(person.replayed(r["stand_in"]["log"], res.by_id[r["idea"]].order(), most) for r in rows)
                                   / sum(len(res.by_id[r["idea"]].facts) for r in rows), 4) for most in (1, 2, 99)}
            for arm, rows in stats.by(res.arms(), "arm").items() if arm != run.ONE_PROMPT}
    complete = [r for r in res.arms() if r["arm"] in (run.DESIGNED, run.CHAT_T2_LIST) and r["end"] == "script-says-complete"]
    return {"per_arm": {arm: {cut: _table([r for r in rows if keep(r)]) for cut, keep in cuts.items()} for arm, rows in probes.items()},
            "h1_designed_minus_form": _between(get(run.DESIGNED), get(run.FORM)), "h1_designed_minus_one_prompt": _between(get(run.DESIGNED), get(run.ONE_PROMPT)),
            "h1_form_minus_t3_without_list": _between(get(run.FORM), get(run.CHAT_T3)),
            "h2_list_on_t2": listed_gain, "h2_list_on_t3": _between(get(run.DESIGNED), get(run.CHAT_T3)), "h2_t3_for_t2_without_list": model_gain,
            "h3_missing_or_wrong_in_complete_specs": stats.interval([s for r in complete for s in r["scores"]], lambda rs: 1 - _share(rs)) if complete else NOT_MEASURED,
            "facts_brought_out_if_a_person_gives_1_2_or_all": logs,
            "facts_by_how_they_came": {arm: dict(Counter(x["via"] for r in rows for x in r["stand_in"]["log"] for _ in x["sent"])) for arm, rows in stats.by(res.arms(), "arm").items()},
            "facts_by_how_they_first_came": {arm: dict(sum((first_came(r["stand_in"]["log"]) for r in rows), Counter())) for arm, rows in stats.by(res.arms(), "arm").items()},
            "repeats": {r["idea"]: [round(_share(x["scores"]), 4) for x in res.arms(True) if x["arm"] == run.DESIGNED and x["idea"] == r["idea"]] for r in res.arms(True) if r["run"] == 2},
            "rows": [{"arm": r["arm"], "idea": r["idea"], "run": r["run"], "end": r["end"], "turns": r["turns"], "questions": r["questions"], "unasked": r["unasked"],
                      "missing_by_step": [s["missing"] for s in r["steps"]], "recovered": round(_share(r["scores"]), 4), "wrong": round(_share(r["scores"], scorer.WRONG), 4),
                      "scores": [{k: s[k] for k in ("probe", "fact", "verdict", "answer")} for s in r["scores"]]} for r in res.arms(True)]}


def m2(res: Results) -> dict:
    designed = {r["idea"]: r for r in res.arms() if r["arm"] == run.DESIGNED}
    found: dict = {"before": _table([s for r in designed.values() for s in r["scores"]])}
    for stage in run.STAGES:
        rows = [r for r in res.stages() if r["stage"] == stage]
        found[stage] = _table([s for r in rows for s in r["scores"]]) | {
            "questions": sum(len(r["asked"]) for r in rows), "clauses_changed": sum(len(r["changed"]) for r in rows), "specs_changed": sum(bool(r["changed"]) for r in rows),
            "specs": len(rows), "more_than_at_the_start": _between([s for r in rows for s in r["scores"]], [s for r in rows for s in designed[r["idea"]]["scores"]])}
    found["rows"] = [{"idea": r["idea"], "stage": r["stage"], "questions": r["asked"], "changed": r["changed"], "recovered": round(_share(r["scores"]), 4)} for r in res.stages()]
    return found


def m3(res: Results) -> dict:
    marks, rows, by_case = labels.given(), [], {c.id: c for c in broken.cases()}
    for row in res.broken():
        ways = ("",) if row["check"] in labels.CRITICS else (checks.LETTER, checks.MODEL)
        for way in ways:
            asked = labels.questions(row, way)
            catches = [q for q in asked if marks.get(q["id"]) == labels.CATCH]
            described = row["fault"] in (broken.DESCRIBES, broken.OPTION_WORDS) and way
            only_mismatch = bool(catches) and bool(described) and not any(checks.DISAGREE in q["kinds"] for q in catches)
            shown = not (way and row["fault"] == broken.AGAINST_PRODUCT)
            rows.append({"spec": row["case"], "fault": row["fault"], "check": f"{row['check']}{'/' + way if way else ''}", "questions": len(asked),
                         "caught": (bool(catches) and not only_mismatch) if shown else "not shown", "only_differs_from_the_example": only_mismatch,
                         "real_gaps": sum(marks.get(q["id"]) == labels.GAP for q in asked), "noise": sum(marks.get(q["id"]) == labels.NOISE for q in asked),
                         "unlabelled": sum(q["id"] not in marks for q in asked), "usd": row["usd"]})
    if any(r["unlabelled"] for r in rows):
        return {"value": NOT_MEASURED, "why": "questions without a label", "unlabelled": sum(r["unlabelled"] for r in rows)}
    table: dict = {}
    for (check, fault), group in stats.by(rows, "check", "fault").items():
        if fault == broken.CLEAN:
            table.setdefault(check, {})[fault] = {"specs": len(group), "questions": sum(r["questions"] for r in group), "real_gaps": sum(r["real_gaps"] for r in group), "noise": sum(r["noise"] for r in group)}
        else:
            table.setdefault(check, {})[fault] = "not shown" if group[0]["caught"] == "not shown" else {
                "caught": sum(r["caught"] for r in group), "of": len(group), "only_differs_from_the_example": sum(r["only_differs_from_the_example"] for r in group)}
    caught = {check: {r["spec"] for r in group if r["caught"] is True} for check, group in stats.by(rows, "check").items()}
    cost = {check: round(sum(r["usd"] for r in group), 4) for check, group in stats.by(rows, "check").items()}
    critic = caught.get(run.CRITIC, set())
    return {"per_check_and_fault": table, "added_to_the_critic": {c: sorted(s - critic) for c, s in caught.items() if c.startswith(run.READ)},
            "usd_per_fault_caught": {c: round(cost[c] / len(s), 4) if s else NOT_MEASURED for c, s in caught.items()}, "usd": cost,
            "critic_twice_agrees": sum((s in critic) == (s in caught[run.CRITIC_AGAIN]) for s in {r["spec"] for r in rows if r["check"] == run.CRITIC_AGAIN}) if run.CRITIC_AGAIN in caught else NOT_MEASURED,
            "option_words": {r["check"]: r["caught"] for r in rows if r["spec"] == broken.OPTION_WORDS}, "rows": rows,
            "what_was_planted": {n: c.place for n, c in by_case.items() if c.place}}


def m4(res: Results) -> dict:
    marks, found = labels.given(), {}
    for arm, rows in stats.by(res.arms(), "arm").items():
        clauses = [(r["idea"], c) for r in rows for c in r["spec"]["clauses"]]
        quotes = [labels.name(i, c["text"], c["origin"].get("quote", "")) for i, c in clauses if c["origin"]["how"] == form.SAID]
        found[arm] = {"clauses": len(clauses), "origins": dict(Counter(c["origin"]["how"] for _, c in clauses)), "quotes": len(quotes),
                      "do_not_support_their_clause": sum(marks.get(q) == labels.DOES_NOT for q in quotes), "unlabelled": sum(q not in marks for q in quotes),
                      "operations_refused": dict(Counter(x for r in rows for s in r["steps"] for x in s["refused"]))}
    return found or {"value": NOT_MEASURED}


def _chat(number: int) -> dict:
    path = live.result_path(number)
    return json.loads(path.read_text()) if path.exists() else {}


def m5(_res: Results) -> dict:
    found = judge.results()
    note = ("Miguel received the brief before the test, and says he paid no attention to how the pages are made up. One person and six pages: an anecdote. "
            "He stopped before the first page in the layout of 0209, as messy and hard to understand; the pages were judged in the layout of 0216.")
    return (found or {"value": NOT_MEASURED}) | {"note": note}


def m6(res: Results) -> dict:
    row = _chat(1)
    if not row:
        return {"value": NOT_MEASURED}
    def side(chat: dict, scores: list[dict]) -> dict:
        return {"recovered": round(_share(scores), 4), "wrong": round(_share(scores, scorer.WRONG), 4), "questions": chat["questions"], "turns": chat["turns"], "words_to_read": chat["words_to_read"]}

    others = [r for r in res.arms(True) if r["arm"] == run.DESIGNED and r["idea"] == live.FIRST_IDEA]
    second = _chat(2)
    return {"idea": live.FIRST_IDEA, "person": side(row["chat"], row["scores"]) | {"minutes": round(sum(row["seconds"]) / 60, 1), "afterwards": row["afterwards"]},
            "person_after_the_checks": side(row["after"], row["scores_after"]), "stand_in": [side(r, r["scores"]) for r in others],
            "own_change": {"questions": second["chat"]["questions"], "turns": second["chat"]["turns"], "words_to_read": second["chat"]["words_to_read"],
                           "minutes": round(sum(second["seconds"]) / 60, 1), "clauses": len(second["after"]["spec"]["clauses"]), "afterwards": second["afterwards"]} if second else NOT_MEASURED,
            "note": "one person and two chats: an anecdote"}


def repaired(plan: dict, name: str) -> dict:
    """The plan with what the answer's schema left no room for (record 0215): the script names the spec and writes the ids in small letters."""
    small = lambda task: task | {"id": task["id"].lower(), "needs": [n.lower() for n in task["needs"]]} | ({"tests_from": task["tests_from"].lower()} if "tests_from" in task else {})  # noqa: E731
    return plan | {"spec": planner.by_pattern(name)["spec"], "tasks": [small(t) for t in plan["tasks"]]}


def m7(res: Results) -> dict:
    rows = [r for r in res.store.items().values() if r["kind"] == run.PLAN]
    if not rows:
        return {"value": NOT_MEASURED}
    good = lambda d: not d["planner"]["refused_for"] and d["planner"]["usd"] + d["planner"]["own_usd"] < d["pattern"]["usd"]  # noqa: E731

    def judged(done: list[dict]) -> dict:
        return {"refused": sum(bool(d["planner"]["refused_for"]) for d in done), "planner_cheaper_and_valid": sum(good(d) for d in done),
                "pattern_at_least_as_good": len(rows) - sum(good(d) for d in done), "rows": done}

    answered = [r for r in rows if "compared" in r]
    return {"specs": len(rows), "planner_usd": round(mean(r["usd"] for r in rows), 4), AS_RUN: judged([r["compared"] for r in answered]),
            REPAIRED: judged([planner.compared(r["spec"], repaired(r["plan"], r["spec"]), r["usd"]) for r in answered])}


def intake_usd(row: dict) -> float:
    """What a real intake would pay for this row: neither the scorer nor the model that plays the person (record 0218)."""
    return row["usd"] - row.get("scorer", {}).get("cost_usd", 0.0) - row.get("stand_in", {}).get("meter", {}).get("cost_usd", 0.0)


def m8(res: Results) -> dict:
    def line(rows: list[dict]) -> dict:
        meters = [m for r in rows for m in ([r["meter"]] if "meter" in r else []) + ([r["check"]] if isinstance(r.get("check"), dict) else [])]
        return {"units": len(rows), "usd_mean": round(mean(r["usd"] for r in rows), 4), "minutes_mean": round(sum(m["seconds"] for m in meters) / len(rows) / 60, 2),
                "turns_mean": round(mean(r.get("turns", 0) for r in rows), 1), "tokens_out_mean": round(sum(m["usage"].get("output_tokens", 0) for m in meters) / len(rows))}

    kinds = {kind: line(rows) | ({"intake_usd_mean": round(mean(map(intake_usd, rows)), 4)} if kind.startswith((run.ARM, run.CHECKS)) else {})
             for kind, rows in stats.by(res.store.items().values(), "kind").items()}
    drafts = [r for r in res.arms() if r["arm"] == run.DESIGNED]
    chats = {r["idea"]: round(intake_usd(r), 4) for r in drafts}
    after = {n: round(sum(intake_usd(s) for s in res.stages() if s["idea"] == n), 4) for n in chats}
    return {"per_unit": kinds, "clauses_per_spec": {r["idea"]: len(r["spec"]["clauses"]) for r in drafts},
            "intake_usd": {n: {"chat": chats[n], "checks": after[n], "together": round(chats[n] + after[n], 4)} for n in chats},
            "p2_paid_to_build_usd": _p2_paid(), "cached_share_in_chats": round(run.cached_share(res.store), 4), "spent_usd": round(budget.spend().total(), 4)}


def _p2_paid() -> dict:
    """What P2's price per type of task gives for the same four specs, on the starting model."""
    return {n: planner.price(planner.by_pattern(n), broken.p2_specs()[n]["spec"]["product"])["usd"] for n in sorted(P2_PAID)}


def public(found: dict[str, dict], held_out: set[str]) -> dict[str, dict]:
    """The same measurements without the words of what stays private (records 0203, 0209 and 0217): every row and number stays."""
    def m1_row(row: dict) -> dict:
        return row | {"scores": [{k: v for k, v in s.items() if k != "answer"} for s in row["scores"]]} if row["idea"] in held_out else row

    def m2_row(row: dict) -> dict:
        return row | {"questions": len(row["questions"]), "changed": len(row["changed"])} if row["idea"] in held_out else row

    kept = dict(found)
    kept["m1"] = found["m1"] | {"rows": [m1_row(r) for r in found["m1"]["rows"]]}
    kept["m2"] = found["m2"] | {"rows": [m2_row(r) for r in found["m2"]["rows"]]}
    if "pages" in found["m5"]:
        kept["m5"] = found["m5"] | {"pages": [{k: v for k, v in p.items() if k != "why"} for p in found["m5"]["pages"]]}
    return kept


MEASUREMENTS = {"m1": m1, "m2": m2, "m3": m3, "m4": m4, "m5": m5, "m6": m6, "m7": m7, "m8": m8}


def compute(res: Results) -> dict[str, dict]:
    return {name: work(res) for name, work in MEASUREMENTS.items()}


def main(argv: list[str]) -> int:
    base = p22_state()
    res = Results(Records(base / "results" / f"{run.frozen()[:16]}.jsonl"), Records(base / "early.jsonl"))
    if not res.arms():
        print("nothing to report: the pilot has not run")
        return 1
    found = public(compute(res), {n for n, i in res.by_id.items() if i.held_out})
    if argv[:1] == ["--record"]:
        wanted = argv[1:] or list(found)
        if set(wanted) - set(found):
            print(f"refused: the measurements are {', '.join(found)}")
            return 2
        if manifest.git_state(ROOT)["dirty"]:
            print("refused: records are signed from a clean tree")
            return 2
        from p22.measure import sign_and_write

        for name in wanted:
            print(sign_and_write(name, found[name]).name)
        return 0
    print(json.dumps({n: {k: v for k, v in m.items() if k != "rows"} for n, m in found.items()}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
