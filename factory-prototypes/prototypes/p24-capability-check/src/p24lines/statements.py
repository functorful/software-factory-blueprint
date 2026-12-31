"""Runs in the Java cell (0268): removes each changed statement in turn and runs the tests.

A statement whose removal leaves every test passing is unexplained. One whose removal does not compile is tried again as the
smallest statement around it, up to the member that holds it. A run that does not end in time counts as a failure.
"""

import json
import os
import subprocess

PROGRAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Statements.java")
UNEXPLAINED, EXPLAINED, NOT_REMOVABLE = "unexplained", "explained", "not-removable"
COMPILE_TASKS = ("testClasses",)


def chains(path, lines):
    """For each line, the statements that hold it, innermost first (the answer of `Statements.java`)."""
    proc = subprocess.run(["java", PROGRAM, path, *map(str, lines)], capture_output=True, text=True, timeout=300)
    found = json.loads(proc.stdout or "{}")
    if proc.returncode != 0 or not isinstance(found, list):
        raise RuntimeError(f"{path}: {found.get('error') if isinstance(found, dict) else proc.stderr[-300:]}")
    return {entry["line"]: entry["chain"] for entry in found}


def unexplained(folder, changed, run_tests, gradle):
    """`changed` is {path: [lines the change added or altered]} for code that ships. Returns the verdict on each statement."""
    baseline = run_tests(folder)
    if not baseline["passed"]:
        return {"error": "the tests do not pass before anything is removed", "baseline": baseline}
    tried = {}  # (path, start, end) -> verdict: a statement is removed once, whatever lines led to it
    rows, runs, seconds = [], 1, baseline["seconds"]
    for path in sorted(changed):
        full = os.path.join(folder, path)
        with open(full, encoding="utf-8", newline="") as handle:
            text = handle.read()
        by_line = chains(full, sorted(changed[path]))
        groups = {}  # the innermost statement -> the changed lines it holds
        for line in sorted(changed[path]):
            chain = by_line.get(line) or []
            if chain:
                groups.setdefault((chain[0]["start"], chain[0]["end"]), (chain, []))[1].append(line)
        for chain, lines in groups.values():
            verdict, level, used = NOT_REMOVABLE, 0, chain[0]
            for level, node in enumerate(chain):
                key = (path, node["start"], node["end"])
                if key not in tried:
                    with open(full, "w", encoding="utf-8", newline="") as handle:
                        handle.write(text[:node["start"]] + text[node["end"]:])
                    try:
                        code, _said, took = gradle(folder, *COMPILE_TASKS)
                        seconds += took
                        if code != 0:
                            tried[key] = NOT_REMOVABLE
                        else:
                            result = run_tests(folder)
                            runs, seconds = runs + 1, seconds + result["seconds"]
                            tried[key] = UNEXPLAINED if result["passed"] else EXPLAINED
                    finally:
                        with open(full, "w", encoding="utf-8", newline="") as handle:
                            handle.write(text)
                verdict, used = tried[key], node
                if verdict != NOT_REMOVABLE:
                    break
            rows.append({"path": path, "kind": used["kind"], "start_line": used["start_line"], "end_line": used["end_line"],
                         "lines": lines, "verdict": verdict, "level": level})
    listed = {}
    for row in rows:
        if row["verdict"] == UNEXPLAINED:
            listed.setdefault(row["path"], set()).update(row["lines"])
    return {"statements": rows, "unexplained": {path: sorted(lines) for path, lines in listed.items()},
            "test_runs": runs, "seconds": round(seconds, 1), "baseline_tests": baseline["tests"]}
