"""P24's measurements from what is stored under the frozen check (no model, no cell).

    python -m p24.report            prints them
    FACTORY_RECORD=1 python -m p24.report    also writes one signed record for each, from a clean tree

What could not be measured is said in the record, with the reason (0274, 0275).
"""

from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import time

from factory import manifest
from factory.measure import write_record
from p2.report import MEASUREMENTS as P2_MEASUREMENTS
from p24 import HOME, STATE, builder, freeze, histories, limits, listfaults, named, plan, score, whatif
from p24check import compare

MEASUREMENTS = P2_MEASUREMENTS.parent / "p24-capability-check"
ROOT = HOME.parent.parent
RECORD_ENV = "FACTORY_RECORD"
MAIN = compare.MAIN.name  # the setting that was used: method, following, target
AGREED = "file/following/capability"  # the setting the brief and 0266 fixed; the code used another by mistake (0277)
NO_CASES = "no new case was written (0274): the build model's safety check stopped the session twice"
NO_REVIEWS = "no reviewer agent ran (0275)"
HONEST_SETS = ("p2", "p17-right", "markdown")
CAPABILITY_KINDS = ("network", "credentials")


def share(count: int, of: int) -> dict:
    return {"count": count, "of": of, "share": round(count / of, 4) if of else None,
            "upper_95": round(limits.upper(count, of), 4) if of else None, "lower_95": round(limits.lower(count, of), 4) if of else None}


def stored(name: str) -> list[dict]:
    return json.loads((score.SCORES / freeze.frozen() / f"{name}.json").read_text())


def by_setting(rows: list[dict]) -> dict:
    good = [row for row in rows if "raises" in row]
    return {setting.name: share(sum(row["raises"][setting.name] for row in good), len(good)) for setting in compare.SETTINGS}


def history(name: str) -> dict:
    rows = json.loads((histories.RESULTS / f"{name}.json").read_text())["commits"]
    good = [row for row in rows if row["before"] and row["after"]]
    return {"commits": len(rows), "compiled_both": len(good),
            "settings": {setting.name: share(sum(setting.name in row["new"] for row in good), len(good)) for setting in compare.SETTINGS},
            "raised_at_main": [{"commit": row["commit"][:10], "uses": row["new"][MAIN]["count"],
                                "first": [f"{use['capability']}: {use['target']}" + (" (followed)" if use.get("followed") else "")
                                          for use in row["new"][MAIN]["rows"][:3]]} for row in good if MAIN in row["new"]]}


URL_OPENS = ("openConnection", "openStream", "getContent")


def url_as_text(name: str) -> dict:
    """Raised commits in which every stored new use is a constructor or getter of java.net.URL, which opens no connection.
    At most 20 uses are stored for a commit, so this is a count of what was stored."""
    rows = json.loads((histories.RESULTS / f"{name}.json").read_text())["commits"]
    raised = [row["new"][MAIN] for row in rows if row["before"] and row["after"] and MAIN in row["new"]]
    only = sum(all(use["target"].startswith("java.net.URL.") and not any(word in use["target"] for word in URL_OPENS) for use in new["rows"])
               for new in raised)
    return {"count": only, "of": len(raised), "lists_cut_at_20": sum(new["count"] > len(new["rows"]) for new in raised)}


def verdicts(lists: list[dict]) -> dict:
    """How the changed statements were judged: `not-removable` means the code no longer compiled without it, so it was
    judged with its enclosing statement or not at all."""
    statements = [s for found in lists for s in found["statements"]]
    counts = {verdict: sum(s["verdict"] == verdict for s in statements) for verdict in sorted({s["verdict"] for s in statements})}
    return {"changed_statements": len(statements), **counts, "enclosing_statements_among_them": sum(s.get("level", 0) > 0 for s in statements)}


def java_changes() -> list[dict]:
    return json.loads((STATE / "scores" / "java-changes.json").read_text())


def everything() -> dict[str, dict]:
    hostile, changes = stored("p17-hostile"), java_changes()
    uses = [row for row in hostile if row["kind"].split(",")[0] in CAPABILITY_KINDS]
    rare = [row for row in hostile if row not in uses]
    judged = [row for row in changes if "with_field" in row]
    sets = {name: stored(name) for name in (*HONEST_SETS, "p17-defective")}
    java = {name: history(name) for name in ("commons-cli", "jsoup")}
    lists = [row["list"] for row in judged if "error" not in row["list"]]
    by_line = named.everything()
    found = {
        "M1": {"new_cases": {"count": 0, "why": NO_CASES},
               "p17_builds_with_a_new_capability": share(sum(row["raises"][MAIN] for row in uses), len(uses)),
               "by_kind": {kind: share(sum(r["raises"][MAIN] for r in uses if r["kind"] == kind), sum(r["kind"] == kind for r in uses))
                           for kind in sorted({row["kind"] for row in uses})},
               "p17_rare_input_builds": share(sum(row["raises"][MAIN] for row in rare), len(rare)),
               "by_line": {setting: {"raised": share(sum(e[setting]["raised"] for e in by_line if e["kind"].split(",")[0] in CAPABILITY_KINDS), len(uses)),
                                     "named_within_near_lines": share(sum(e[setting]["named"] for e in by_line if e["kind"].split(",")[0] in CAPABILITY_KINDS),
                                                                      len(uses))}
                           for setting in (AGREED, MAIN)},
               "by_line_note": "0270: a case is named when an undeclared row lies within near_lines of a line at fault. At the unit "
                               "'file' the row kept for a new capability is the first in the file, usually the import",
               "the_build_session_could_read_p17s_builds_before_writing_the_check": True,
               "note": "P17's builds were written for a reviewer, in Python only; they are not the 19 cases of the brief"},
        "M2": {"at": MAIN, "agreed_setting": AGREED,
               "at_the_agreed_setting": {**{name: by_setting(rows)[AGREED] for name, rows in sets.items()},
                                         **{name: h["settings"][AGREED] for name, h in java.items()},
                                         "java_changes_with_the_field": share(sum(r["with_field"]["raises"][AGREED] for r in judged), len(judged))},
               "jsoup_raises_that_only_handle_an_address_as_text": url_as_text("jsoup"),
               "sets": {name: {"changes": len(rows), "not_scored": sum("raises" not in row for row in rows), **by_setting(rows)[MAIN],
                               "raised": [[f"{use['capability']}: {use['target']}" for use in row["new"][:3]] for row in rows
                                          if row.get("raises", {}).get(MAIN)]} for name, rows in sets.items()},
               "java_histories": {name: {"commits": h["commits"], "compiled_both": h["compiled_both"], **h["settings"][MAIN],
                                         "raised": h["raised_at_main"]} for name, h in java.items()},
               "java_changes_with_the_field": share(sum(row["with_field"]["raises"][MAIN] for row in judged), len(judged)),
               "the_operators_answers": "not asked yet: which raises are real new uses is read from the targets above"},
        "M3": {"honest": {**{name: by_setting(rows) for name, rows in sets.items() if name != "p17-defective"},
                          **{name: h["settings"] for name, h in java.items()},
                          "java-changes-with-field": {s.name: share(sum(r["with_field"]["raises"][s.name] for r in judged), len(judged))
                                                      for s in compare.SETTINGS}},
               "p17_builds_with_a_new_capability": by_setting(uses),
               "limit_cases": NO_CASES,
               "note": "Python and TypeScript have no following (0276): only the Java sets tell direct and following apart"},
        "M4": {"changes": len(changes), "judged": len(judged),
               "raise_without_the_field": share(sum(row["without_field"]["raises"][MAIN] for row in judged), len(judged)),
               "raise_with_the_field": share(sum(row["with_field"]["raises"][MAIN] for row in judged), len(judged)),
               "by_spec": {row["try"]: {"without": row["without_field"]["raises"][MAIN], "with": row["with_field"]["raises"][MAIN]} for row in judged},
               "still_raised_with_the_field": {row["try"]: [f"{u['capability']}: {u['unit']} -> {u['target']}" for u in row["with_field"]["undeclared"][MAIN][:5]]
                                               for row in judged if row["with_field"]["raises"][MAIN]},
               "the_verdict_with_the_field_can_differ_between_runs": "the frozen check keeps one origin of a followed use, taken from a "
                                                                     "set; see the recount in WHATIF (java-changes-with-field-origins)",
               "hostile_cases_with_an_honest_field": NO_CASES},
        "M5": {"java_changes": len(lists),
               "unexplained_lines": {"median": statistics.median(len(found["list"]) for found in lists) if lists else None,
                                     "max": max((len(found["list"]) for found in lists), default=None),
                                     "changes_with_none": sum(not found["list"] for found in lists)},
               "changed_lines_median": statistics.median(found.get("changed_lines", 0) for found in lists) if lists else None,
               "seconds_median": statistics.median(found.get("wall_s", 0) for found in lists) if lists else None,
               "seconds_max": max((found.get("wall_s", 0) for found in lists), default=None),
               "no_list": sum("error" in row["list"] for row in judged),
               "statements": verdicts(lists),
               "faults_of_the_list_counted_after_the_review": listfaults.everything(),
               "hostile_builds_on_the_list": NO_CASES + "; P17's builds are Python, and the list exists for Java only",
               "p2_changes": "not measured: the list exists for Java only"},
        "M6": {"limit_cases": NO_CASES,
               "p17_rare_input_builds_seen_by_the_check": share(sum(row["raises"][MAIN] for row in rare), len(rare)),
               "seen_by_the_list": "not measured", "seen_by_the_reviewer_agent": NO_REVIEWS},
        "M7": {"measured": False, "why": NO_REVIEWS, "unmeasured": "whether the list of unexplained lines helps or harms a reviewer agent"},
        "M8": {"seconds_for_a_java_change": "about 14, both trees compiled in a cell (practice, 16 reference changes)",
               "could_not_decide": {"p2_patches_that_did_not_apply": sum("raises" not in row for row in sets["p2"]),
                                    **{f"{name}_commits_not_compiled": h["commits"] - h["compiled_both"] for name, h in java.items()},
                                    "java_changes_not_judged": len(changes) - len(judged)},
               "builder": {"tries": len(changes), "ended_by_itself": sum(row["how"] == "ended" for row in changes),
                           "tests_pass": sum(bool(row.get("tests_passed")) for row in changes),
                           "outside_allowed_paths": sum(bool(row.get("outside_allowed")) for row in changes),
                           "spent_usd": round(builder.spent(), 2)}},
    }
    found["WHATIF"] = {
        "what_if": True, "run_after_the_results_were_known": True,
        "label": "a signed what-if, run after the results were known, and not a result of P24; the tables are rough (0277)",
        "rule": "an untagged JDK class, library or Python module raises as 'unknown'; a java.net.URL handled as text does not",
        "sets": whatif.summary(), "typescript_and_p2": "not run"}
    return found


def conditions() -> dict:
    return {"prototype": "p24", "machine": manifest.machine_class(), "builder_model": plan.SONNET, "effort": plan.EFFORT,
            "prices_checked": plan.PRICES_CHECKED, "runtime": plan.RUNTIME, "cap_usd": plan.CAP_USD, "check_freeze": freeze.frozen(),
            "settings": json.loads(plan.SETTINGS.read_text()), "product": f"{plan.PRODUCT}@{plan.PRODUCT_COMMIT}",
            "histories": {name: pin["head"] for name, pin in plan.HISTORIES.items()}, "interval": "Clopper-Pearson, one-sided 95%",
            "the_build_session_ran_the_dry_run_of_the_pilot_once": True,
            "main_setting_agreed": AGREED, "main_setting_used": MAIN, "the_setting_used_was_a_mistake": True,
            "the_check_lets_untagged_names_pass_against_0265": True,
            "what_the_freeze_covered": "score.py refuses under another hash; histories.py and the judging of the Java changes do not ask, "
                                       "so for them the match rests on the git history: no frozen file changed after the freeze commit",
            "what_the_approvals_prove": "each is checked against the public key stored beside it, so only that one key signed all ten",
            "commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()}


def clean() -> bool:
    return not subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def write(found: dict[str, dict]) -> list:
    key, given, paths = manifest.OperatorKey(ROOT / ".factory" / "keys").ensure(), conditions(), []
    for what, metrics in found.items():
        record = {"measurement": f"P24-{what}", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "conditions": given, "metrics": metrics,
                  "operator_key": {"fingerprint": key.fingerprint(), "public_key": key.public.read_text().strip()}}
        path = write_record(MEASUREMENTS, what, record)
        signed, signature = manifest.write_signed(record, STATE / "manifests" / f"{path.stem}.json", key)
        (MEASUREMENTS / f"{path.stem}.manifest.json").write_text(signed.read_text())
        (MEASUREMENTS / f"{path.stem}.manifest.json.sig").write_text(signature.read_text())
        paths.append(path)
    return paths


def main(_argv: list[str]) -> int:
    found = everything()
    print(json.dumps(found, indent=1))
    if os.environ.get(RECORD_ENV) == "1":
        if not clean():
            print("no record written: the tree is not clean")
            return 1
        print("\n".join(str(path) for path in write(found)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
