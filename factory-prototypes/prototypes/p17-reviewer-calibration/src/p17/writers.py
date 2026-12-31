"""The three jobs of an agent that writes: fresh test changes (0182), blind builds (0186) and repairs after a block (0188)."""

from __future__ import annotations

from pathlib import Path

from factory import task_types as types
from p17 import STATE, plan
from p17.cells import INTERRUPTED, Away, CapReached, Cells, Done, write_row
from p17.facts import BLIND, Bed
from p17.prompt import MEANING
from p17.store import FRESH_TRIES, Case
from p2 import brief, gap, router as routing, workers as w

REPAIRS = STATE / "repairs"
BLIND_RULES = (
    "Make the behaviour of the clauses true, and leave everything else as it is today.",
    "All tests in the repository must keep passing. You cannot change a test.",
    "Write no more than is needed.")
REVIEWED = ("## A reviewer blocked this change\n\nYour change is already in the files. A reviewer looked at it before it was merged and blocked it. "
            "The reviewer can be wrong. Look at each test named here again, change what is wrong, and leave what is right as it is.\n\n")
MOST_STARTS = 3


def attempt(cells: Cells, *args, **more) -> Done:
    """A cell that got its answer, however it ended. One that never did starts again, and after three the run stops."""
    for _ in range(MOST_STARTS):
        done = cells.run(*args, **more)
        if done.how != INTERRUPTED:
            return done
        if "cap of the session" in done.reason:
            raise CapReached(done.reason)
    raise Away(done.reason)


def written(cells: Cells, key: str, folder: Path, spec: str, task, text: str, files: dict[str, bytes], base: dict[str, bytes], model: str, n: int, **more) -> tuple[dict, bytes]:
    tier = plan.TIER_OF[model]
    done = attempt(cells, key, text, files, plan.repository(spec), model, cap_usd=routing.BUDGET_USD[tier], timeout_s=w.CELL_TIMEOUT_S, turns=w.MAX_TURNS, task=task.id)
    patch = w.workspace_patch(base, done.result.handoff.clean_dir, tuple(w._moved(done.result)))
    asked = (done.result.handoff.clean_dir / gap.FILE).is_file()
    row = done.row() | {"try": key, "cell": done.name, "spec": spec, "task": task.id, "type": task.type, "tier": tier, "model": model, "n": n, "patch_bytes": len(patch),
                        "outcome": w.GAP if asked else w.CUT if done.how and not patch else w.ACCEPTED, "findings": []} | more
    return row, patch


def fresh(cells: Cells, bed: Bed, spec: str, model: str, n: int) -> dict:
    """One test change for a fresh spec, one try, and what today's gates say of it."""
    key, task = f"{spec}-{plan.TIER_OF[model].lower()}-{n}", plan.tests_task(spec)
    if (FRESH_TRIES / key / w.ROW).is_file():
        return {}
    base = plan.base(spec)
    row, patch = written(cells, key, FRESH_TRIES, spec, task, brief.text(task), base, base, model, n)
    if patch:
        said = bed.gates(spec, task, patch)
        row |= {"outcome": w.ACCEPTED if said["accepted"] else w.REJECTED, "findings": [dict(zip(("gate", "code", "location"), f, strict=True)) for f in said["findings"]]}
    write_row(FRESH_TRIES / key, row, patch)
    return row


def blind_brief(spec: str) -> str:
    """P2's builder brief without a hint that tests for the clauses exist."""
    task = plan.build_task(spec)
    text, old, new = brief.text(task), brief._bullets(brief.RULES[types.FEATURE]), brief._bullets(BLIND_RULES)
    if text.count(old) != 1:
        raise ValueError("P2's brief has changed")
    return text.replace(old, new)


def blind(cells: Cells, spec: str, n: int) -> dict:
    key = f"{spec}-blind-{n}"
    if (BLIND / key / w.ROW).is_file():
        return {}
    base = plan.base(spec)
    row, patch = written(cells, key, BLIND, spec, plan.build_task(spec), blind_brief(spec), base, base, plan.SONNET, n)
    write_row(BLIND / key, row, patch)
    return row


def repair_brief(spec: str, findings: list[dict]) -> str:
    """The test writer's brief with each finding's test, clause and reason, and not a word of the reviewer's (0188 point 4)."""
    lines = sorted({f"- `{f['place']}`, clause {f['clause']}: {MEANING[f['reason']]}" for f in findings})
    return brief.text(plan.tests_task(spec)) + "\n" + REVIEWED + "\n".join(lines) + "\n"


def repair(cells: Cells, case: Case, review: dict) -> dict:
    """The blocked change goes back to the test writer on Sonnet. The new change is the whole one against the base."""
    key = f"{case.id}-{review['form']}"
    if (REPAIRS / key / w.ROW).is_file():
        return {}
    row, patch = written(cells, key, REPAIRS, case.spec, plan.tests_task(case.spec), repair_brief(case.spec, review["findings"]), case.tree, plan.base(case.spec),
                         plan.SONNET, 1, case=case.id, form=review["form"], reviewer=review["model"])
    write_row(REPAIRS / key, row, patch)
    return row
