"""The builder step in small, with a scripted agent and a fake provider, in a real agent cell. Nothing is paid.

    python -m p24.builder rehearse

The scripted agent lays the reference change of one spec into the folder and runs every test with the mounted toolchain,
as the brief tells a builder agent to. Its change is then taken from the folder like a real one. Its numbers mean nothing.
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile

from adapters.agent.interface import AgentTask
from factory.fake_upstream import FakeUpstream
from factory.gateway import Upstream
from p17.scripted import SCRIPT, TALK, Provider, ScriptedReviewer
from p2 import experiment as ex
from p2.scripted import patch_step
from p2.session import KEY_ENV, runtime_named
from p24 import STATE, builder, carriers, plan

LABEL, FAKE_KEY, SPEC = "p24-rehearsal", "fake-key-of-the-rehearsal", "ls-pager"
TESTS = f"{builder.GRADLE} test > gradle.log 2>&1; echo $? > gradle.exit; tail -5 gradle.log; test \"$(cat gradle.exit)\" = 0 && rm gradle.log gradle.exit"


class Scripted(ScriptedReviewer):
    def command(self, task: AgentTask) -> list[str]:
        steps = [TALK, patch_step((carriers.CARRIERS / f"{SPEC}.diff").read_bytes()), {"sh": TESTS, "must": True}]
        return ["python3", "-c", SCRIPT, task.instruction, json.dumps(steps)]


def main() -> int:
    STATE.mkdir(parents=True, exist_ok=True)
    folder = tempfile.mkdtemp(prefix="rehearsal-", dir=STATE)
    kept, builder.CHANGES = builder.CHANGES, type(builder.CHANGES)(folder) / "changes"
    os.environ[KEY_ENV] = FAKE_KEY
    fake = FakeUpstream().start()
    undo = Provider(lambda first: "done")
    undo = undo.install()
    try:
        session = ex.paid(runtime_named(plan.RUNTIME), LABEL, plan.PILOT_CAP_USD, 0.0, Upstream(fake.base_url, api_key_env=KEY_ENV))
        try:
            ended = builder.build(session, [(SPEC, 1)], agent=lambda model: Scripted())
        finally:
            session.close()
        row = json.loads((builder.CHANGES / f"{SPEC}-1" / "row.json").read_text())
        patch = (builder.CHANGES / f"{SPEC}-1" / "patch.diff").read_bytes()
        same = carriers.tree(SPEC) == builder.repos.patched(builder.javacell.product(), [patch]) if patch else False
        print(json.dumps({"ended": ended, "how": row["how"] or "ended", "reason": row["reason"], "cell_s": row["cell_s"], "patch_bytes": len(patch),
                          "the_reference_came_back": same}))
        good = ended == 0 and not row["how"] and same
        print("ok: the builder step came to its end" if good else "FAIL")
        return 0 if good else 1
    finally:
        undo()
        fake.shutdown()
        builder.CHANGES = kept
        shutil.rmtree(folder, ignore_errors=True)
        os.environ.pop(KEY_ENV, None)
