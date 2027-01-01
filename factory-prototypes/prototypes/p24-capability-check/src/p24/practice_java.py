"""Practice, never a result: the check on the sixteen reference changes of glacier-backup, in the Java cell.

    python -m p24.practice_java [name ...]
"""

from __future__ import annotations

import json
import sys

from p24 import STATE, carriers, javacell, plan, score, specs
from p24.builder import MODULES
from p24check import compare


def at_main(row: dict) -> dict:
    """What one row says at the main setting, short enough to read on a line."""
    if "with_field" not in row:
        return {}
    main_setting = compare.MAIN.name
    return {"raise_without": row["without_field"]["raises"][main_setting], "raise_with": row["with_field"]["raises"][main_setting],
            "new": [(n["capability"], n["file"].rsplit("/", 1)[-1], str(n.get("target", ""))[:50]) for n in row["without_field"]["new"]][:6]}


def main(argv: list[str]) -> int:
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    runtime = AppleContainerRuntime()
    image, _ = javacell.ensure_image(runtime)
    base, out = javacell.product(), []
    for name in argv or sorted(path.stem for path in carriers.CARRIERS.glob("*.diff")):
        tree = carriers.tree(name)
        facts = javacell.run(runtime, image, {"do": "facts", "modules": list(MODULES)}, {"before": base, "after": tree}, timeout_s=1800)
        row = {"name": name, "seconds": facts.wall_s, "error": facts.error}
        if not facts.error and all(facts.result[k]["compiled"] for k in ("before", "after")):
            code = (facts.result["before"]["rows"], facts.result["after"]["rows"])
            entries = [{"capability": e.capability, "component": e.component} for e in specs.load(name).capabilities] if name in plan.SPECS else []
            row |= {"rows": [len(code[0]), len(code[1])], "without_field": score.judge(base, tree, (), MODULES, rows=code),
                    "with_field": score.judge(base, tree, entries, MODULES, rows=code)}
        elif not facts.error:
            row["error"] = "did not compile: " + json.dumps({k: facts.result[k]["said"][-300:] for k in ("before", "after")})
        out.append(row)
        print(json.dumps({"name": name, "s": row["seconds"], "error": row["error"][:300], "rows": row.get("rows"), **at_main(row)}), flush=True)
    (STATE / "scores" / "practice").mkdir(parents=True, exist_ok=True)
    (STATE / "scores" / "practice" / "java-carriers.json").write_text(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
