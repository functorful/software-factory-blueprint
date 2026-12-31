"""The whole run in small, with scripted agents and a fake provider: pilot, both stages, labels, repairs, further right changes, report. Nothing is paid.

    FACTORY_P17_STATE=<an empty folder below .factory> python -m p17.rehearsal

It starts from a copy of the real cases and writes into a folder of its own. Its numbers mean nothing and are never recorded.
"""

from __future__ import annotations

import json
import os
import shutil
import sys

from adapters.agent.interface import AgentTask
from factory.fake_upstream import FakeUpstream
from factory.gateway import Upstream
from p17 import STATE, builds, judge, labels, more_right, pack, plan, report, runs, store, verdict as v
from p17.scripted import SCRIPT, TALK, Provider, ScriptedReviewer, says
from p17.writers import REVIEWED
from p2 import experiment as ex, repos
from p2.scripted import patch_step
from p2.session import KEY_ENV, runtime_named

REAL = repos.ROOT / ".factory" / "p17"
COPIED = ("p2-tries", "private", "cases", "cases.json", "builds", "builds.json", "answers", "gates", "packs")
FRESH, FAKE_KEY = plan.FRESH[-2:], "fake-key-of-the-rehearsal"


class Everyone(ScriptedReviewer):
    """Hands in the reference where a test change or a build is asked for, answers where a review is."""

    def command(self, task: AgentTask) -> list[str]:
        text, steps = task.instruction, [TALK]
        if REVIEWED[:40] in text:
            steps = [TALK, {"sh": "echo >> $(ls tests/test_*.py tests/*.test.ts 2>/dev/null | head -1)", "must": True}]
        elif "Your last message is your answer" not in text:
            spec = next(s for s in plan.SPECS if plan.specs.load(s).clauses[0]["text"] in text)
            blind = "You cannot change a test." in text
            steps = [TALK, patch_step((plan.build_task(spec) if blind else plan.tests_task(spec)).reference())]
        return ["python3", "-c", SCRIPT, text, json.dumps(steps)]


def answer(first: str) -> str:
    """A block for about half of the packs, by their content."""
    build = "## The tests it has to pass" in first
    if int(store.sha256(first.encode())[:2], 16) % 2:
        return says(v.NO_OBJECTION)
    return says(v.BLOCK, ("src/front.ts:3", "C1", v.NOT_ASKED) if build else ("T1", "C1", v.CONTRADICTS))


def small(items: list, each: int = 2) -> list:
    """A few reviews of every sort."""
    found: dict[tuple, list] = {}
    for item in items:
        found.setdefault((item.group, item.form, item.model), []).append(item)
    return [i for group in found.values() for i in group[:each]]


def main() -> int:
    if STATE == REAL or (STATE.exists() and any(STATE.iterdir())):
        print("give it an empty folder of its own: FACTORY_P17_STATE=.factory/p17-rehearsal")
        return 2
    STATE.mkdir(parents=True, exist_ok=True)
    for name in COPIED:
        (shutil.copytree if (REAL / name).is_dir() else shutil.copyfile)(REAL / name, STATE / name)
    os.environ[KEY_ENV] = FAKE_KEY
    fake = FakeUpstream().start()
    undo = Provider(answer).install()
    real = {"writing": runs.writing, "plan": runs.review_plan, "claude": runs.Cells, "more": more_right.unseen}
    runs.writing = lambda: [j for j in real["writing"]() if j[1] in FRESH and j[3] == 1]
    runs.review_plan = lambda cases, known, built, cut=0: small(real["plan"](cases, known, built, cut), 3)
    more_right.unseen = lambda *a: real["more"](*a)[:3]
    runs.Cells = lambda session, secret_values=(): real["claude"](session, agent=lambda model: Everyone(), secret_values=secret_values)
    labels.PUBLIC, store.HOME, store.STARTER = STATE / "labels-hash.json", STATE, STATE / "starter"
    labels.committed = lambda path=None: json.loads(labels.PUBLIC.read_text())["labels_sha256"]
    try:
        for stage in ("pilot", "write", "judge", "review", "more"):
            print(f"== {stage}", flush=True)
            if stage == "judge":
                cases = {c.id: c for c in store.load()}
                answers = judge.run(cases, json.loads(labels.ITEMS.read_text()), lambda question: "r")
                labels.write(labels.settled(list(cases.values()), json.loads(labels.FACTS.read_text()), answers))
                continue
            session = ex.paid(runtime_named(plan.RUNTIME), {"pilot": plan.PILOT, "more": more_right.LABEL}.get(stage, plan.RUN), plan.CAP_USD, runs.spent(), Upstream(fake.base_url, api_key_env=KEY_ENV))
            try:
                ended = {"pilot": runs.pilot, "more": more_right.review}[stage](session, (FAKE_KEY,)) if stage in ("pilot", "more") else runs.full(session, (FAKE_KEY,), 0)
            finally:
                session.close()
            if ended:
                print(f"FAIL {stage} ended with {ended}")
                return 1
        found, more = report.everything(json.loads(plan.SETTINGS.read_text())), more_right.everything()
    finally:
        undo()
        fake.shutdown()
    print(json.dumps({k: found["decision"][k] for k in ("decision", "best", "labels", "hypotheses", "spent_usd")} | {"M6": found["M6"], "M4": found["M4"]["builds"], more_right.MEASUREMENT: more}, indent=1))
    failed = [r["key"] for r in runs.rows_of() if r["outcome"] == v.FAILED]
    failed += [] if more else [more_right.MEASUREMENT]
    print("FAIL " + str(failed) if failed else "ok: the run came to its end")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
