"""Core size: lines of code P22 needs for its answers, apart from the harness around them."""

from __future__ import annotations

import json

from p11.size import code_lines
from p22.state import SRC

CORE = {"form script": ("form.py", "schema.py", "transcript.py"), "draft operations": ("draft.py",), "chat and baselines": ("chat.py",),
        "critic and readers": ("checks.py",), "signing page": ("page.py", "clear.py"), "new order": ("combined.py",)}
HARNESS = ("budget.py", "broken.py", "calls.py", "carry.py", "combined_report.py", "combined_run.py", "gateway_session.py", "ideas.py", "judge.py", "labels.py", "live.py", "measure.py", "person.py", "planner.py",
           "releases.py", "render_worker.py", "report.py", "run.py", "scorer.py", "scripted.py", "size.py", "state.py")


def sizes() -> dict:
    def lines(name: str) -> int:
        return code_lines((SRC / "p22" / name).read_text())

    core = {part: sum(lines(n) for n in names) for part, names in CORE.items()}
    return {"core": core, "core_total": sum(core.values()), "harness_total": sum(lines(n) for n in HARNESS)}


if __name__ == "__main__":
    print(json.dumps(sizes(), indent=1))
