"""C1 to C5 for the new order, by the rules of record 0220, from rows that are published beside them.

    python -m p22.combined_report             # print them
    python -m p22.combined_report --record    # sign and write them, from a clean tree
"""

from __future__ import annotations

import json
import re
import sys
from statistics import mean

from factory import manifest
from p10.store import Records
from p2 import stats
from p22 import budget, chat, combined, combined_run, ideas, person, run, scorer
from p22.combined_run import CHAT, CRITIC
from p22.report import NOT_MEASURED, Results, _between, _share, _table, intake_usd
from p22.state import ROOT, p22_state

NAME = "combined-order"
IDEAS, FINISH_AT_LEAST = 12, 11
ADOPT_PERCENT, T3_WRITES_PERCENT, WRONG_PERCENT, MOST_USD = 80, 74, 5, 0.60
ADOPT, T3_WRITES, DO_NOT = "adopt it", "the T3 model writes small specs too", "do not adopt it; Miguel decides again"
HOLDS, FAILS = "holds", "does not hold"
FORM, FOLLOW_UP = "form", "follow-up"
AFTER_CHAT, AFTER_CRITIC = "after_the_chat", "after_the_critic"
COMPARED = (run.FORM, run.CHAT_T3, run.CHAT_T2, run.DESIGNED)
FIRST_CRITIC = run.STAGES[0]
PARAGRAPH = re.compile(r"\s*<p>(.*)</p>\s*", re.DOTALL)


# -- the rules, on whole counts --------------------------------------------------------------------------------------------


def c1(finished: int) -> str:
    return HOLDS if finished >= FINISH_AT_LEAST else FAILS


def c2(recovered: int, probes: int) -> str:
    if recovered * 100 >= ADOPT_PERCENT * probes:
        return ADOPT
    return T3_WRITES if recovered * 100 >= T3_WRITES_PERCENT * probes else DO_NOT


def c3(usd: float) -> str:
    return HOLDS if usd <= MOST_USD else FAILS


def c5(wrong: int, probes: int) -> str:
    return HOLDS if wrong * 100 <= WRONG_PERCENT * probes else FAILS


# -- what they are applied to ------------------------------------------------------------------------------------------------


def count(rows: list[dict], verdict: str) -> int:
    return sum(r["verdict"] == verdict for r in rows)


def finished(first: dict, second: dict) -> bool:
    """Well-formed after step 5, and neither session ended at a limit. Without a follow-up the chat's end stands in both rows."""
    return not second["missing"] and first["end"] == second["end"] == combined.WELL_FORMED


def sessions(first: dict, second: dict) -> dict[str, list[dict]]:
    """The stand-in's log cut into form, chat and follow-up."""
    log, form = first["stand_in"]["log"], len(chat.form_questions())
    return {FORM: log[:form], CHAT: log[form:], FOLLOW_UP: second.get("stand_in", {}).get("log", [])}


def first_brought_out(logs: dict[str, list[dict]], order: list[str], most: int) -> dict[str, int]:
    """How many facts each part brings out that no part before it did, if a person gives `most` to a broad question."""
    given: set[str] = set()
    found = {}
    for part, log in logs.items():
        before = len(given)
        for row in log:
            given |= set(person.chosen(row["matched"], row["level"], given, order, most))
        found[part] = len(given) - before
    return found


def read_again(probe: ideas.Probe, row: dict) -> dict:
    """The score if a single paragraph around the answer is no error. Made after the run, for every arm alike (record 0221)."""
    inside = PARAGRAPH.fullmatch(row["answer"])
    return row | {"verdict": scorer.verdict(probe, inside.group(1))} if row["verdict"] == scorer.WRONG and inside else row


def _second_reading(rows: list[dict], by_id: dict) -> dict:
    probes = {(name, p.id): p for name, i in by_id.items() for p in i.probes}
    again = [read_again(probes[r["task"], r["probe"]], r) for r in rows]
    return {"recovered_probes": count(again, scorer.RECOVERED), "wrong": count(again, scorer.WRONG), "of": len(again)}


def told(rows: list[dict]) -> dict[str, int]:
    """Recovered probes whose fact the person had told by then, and those the agent settled without."""
    found = [s["fact"] in r["stand_in"]["given"] for r in rows for s in r["scores"] if s["verdict"] == scorer.RECOVERED]
    return {"told": sum(found), "never_told": len(found) - sum(found)}


def compute(new: Records, old: Results) -> dict:
    names = [i.id for i in ideas.every()]
    if combined_run.left(new, names):
        return {"value": NOT_MEASURED, "units_left": len(combined_run.left(new, names))}
    pairs = {n: tuple(new.get(combined_run.key(n, s)) for s in (CHAT, CRITIC)) for n in names}
    scores = {AFTER_CHAT: [s for a, _ in pairs.values() for s in a["scores"]], AFTER_CRITIC: [s for _, b in pairs.values() for s in b["scores"]]}
    final = scores[AFTER_CRITIC]
    ends = {n: finished(*p) for n, p in pairs.items()}
    prices = {n: {CHAT: round(intake_usd(a), 4), CRITIC: round(intake_usd(b), 4)} for n, (a, b) in pairs.items()}
    price_rows = [{"task": n, "usd": sum(p.values())} for n, p in prices.items()]
    usd = mean(r["usd"] for r in price_rows)
    facts = {str(most): {n: first_brought_out(sessions(*p), old.by_id[n].order(), most) for n, p in pairs.items()} for most in (1, 2)}
    known = sum(len(old.by_id[n].facts) for n in names)
    stored = {arm: [s for r in old.arms() if r["arm"] == arm for s in r["scores"]] for arm in COMPARED}
    stored_told = {arm: told([r for r in old.arms() if r["arm"] == arm]) for arm in COMPARED}
    stored[FIRST_CRITIC] = [s for r in old.stages() if r["stage"] == FIRST_CRITIC for s in r["scores"]]
    return {
        "c1": {"finished": sum(ends.values()), "of": len(ends), "verdict": c1(sum(ends.values())), "well_formed_after_the_chat": sum(a["end"] == combined.WELL_FORMED for a, _ in pairs.values())},
        "c2": _table(final) | {"verdict": c2(count(final, scorer.RECOVERED), len(final)), "recovered_probes": count(final, scorer.RECOVERED), AFTER_CHAT: _table(scores[AFTER_CHAT]),
                               "critic_and_follow_up_add": _between(final, scores[AFTER_CHAT])},
        "c3": {"usd_mean": round(usd, 4), "interval": stats.interval(price_rows, lambda rs: mean(r["usd"] for r in rs)), "verdict": c3(usd),
               "chat_usd_mean": round(mean(p[CHAT] for p in prices.values()), 4), "critic_and_follow_up_usd_mean": round(mean(p[CRITIC] for p in prices.values()), 4), "per_spec": prices},
        "c4": {"facts": known, "first_brought_out": {most: {part: sum(row[part] for row in by_idea.values()) for part in (FORM, CHAT, FOLLOW_UP)} for most, by_idea in facts.items()}, "per_idea": facts,
               "questions": {part: {n: len(sessions(*p)[part]) for n, p in pairs.items()} for part in (FORM, CHAT, FOLLOW_UP)},
               "decisions_recorded": sum(len(b["spec"]["decisions"]) for _, b in pairs.values()),
               "recovered_after_the_critic": told([b if "stand_in" in b else b | {"stand_in": a["stand_in"]} for a, b in pairs.values()]), "recovered_in_the_stored_arms": stored_told},
        "c5": {"wrong": count(final, scorer.WRONG), "of": len(final), "verdict": c5(count(final, scorer.WRONG), len(final)), "after_the_chat": count(scores[AFTER_CHAT], scorer.WRONG),
               "interval": stats.interval(final, lambda rs: _share(rs, scorer.WRONG))},
        "against_the_stored_arms": {name: _table(rows) | {f"new_order_{at}_minus_this": _between(scores[at], rows) for at in scores} for name, rows in stored.items()},
        "second_reading_made_after_the_run": {name: _second_reading(rows, old.by_id) for name, rows in {**{f"new_order_{at}": rows for at, rows in scores.items()}, **stored}.items()},
        "spent_usd": round(budget.spend().total(), 4),
        "rows": [_row(n, *p, prices[n], ends[n], old.by_id[n].held_out) for n, p in pairs.items()],
    }


def _row(name: str, first: dict, second: dict, usd: dict, ended: bool, held_out: bool) -> dict:
    """One idea. The words of a held-out idea stay out (record 0217); every number is there."""
    def side(row: dict) -> dict:
        kept = ("probe", "fact", "verdict") if held_out else ("probe", "fact", "verdict", "answer")
        session = {"turns": row["turns"], "calls": row["meter"]["calls"], "missing_by_call": [s["missing"] for s in row["steps"]], "finish_calls": sum(s["finish"] for s in row["steps"]),
                   "refused": [c for s in row["steps"] for c in s["refused"]], "unasked": row["unasked"], "minutes": round(row["meter"]["seconds"] / 60, 2)} if "steps" in row else {"no_follow_up": True}
        return session | {"end": row["end"], "missing": len(row["missing"]), "recovered": count(row["scores"], scorer.RECOVERED), "wrong": count(row["scores"], scorer.WRONG),
                          "assumptions": len(row["assumptions"]) if held_out else row["assumptions"],
                          "asked_of_the_person": [{"level": x["level"], "matched": x["matched"], "sent": x["sent"]} | ({} if held_out else {"text": x["text"]}) for x in row.get("stand_in", {}).get("log", [])],
                          "scores": [{k: s[k] for k in kept} for s in row["scores"]]}

    return {"idea": name, "held_out": held_out, "finished": ended, "usd": usd, "clauses": len(second["spec"]["clauses"]), "critic_gave_up": "gave_up" in second["found"],
            "critic_asked": len(second["asked"]) if held_out else second["asked"], "clauses_changed": len(second["changed"]) if held_out else second["changed"],
            AFTER_CHAT: side(first), AFTER_CRITIC: side(second)}


def main(argv: list[str]) -> int:
    base = p22_state()
    old = Results(Records(base / "results" / f"{run.frozen()[:16]}.jsonl"), Records(base / "early.jsonl"))
    found = compute(Records(combined_run.store_path(base)), old)
    if argv == ["--record"]:
        if "rows" not in found:
            print("refused: the run is not finished")
            return 2
        if manifest.git_state(ROOT)["dirty"]:
            print("refused: records are signed from a clean tree")
            return 2
        from p22.measure import sign_and_write

        print(sign_and_write(NAME, found, {"frozen_new_order": combined_run.frozen(), "writer_of_the_new_order": "T2", "critic_of_the_new_order": "T3"}).name)
        return 0
    print(json.dumps({k: v for k, v in found.items() if k != "rows"}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
