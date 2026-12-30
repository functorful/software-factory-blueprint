"""Carries results over a repair that cannot have changed them (record 0212). Free; nothing is deleted.

    python -m p22.carry FROZEN            # say which units of the older store would be carried
    python -m p22.carry FROZEN --write

The repair touches a chat only if a copied question had a character the form refuses, or if the agent sent three replies in a
row without an operation. Both can be read from the stored rows.
"""

from __future__ import annotations

import sys

from p10.store import Records
from p22 import chat, form, run
from p22.state import p22_state


def touched(row: dict) -> bool:
    if "steps" not in row:  # no chat in this unit
        return False
    idle = longest = 0
    for step in row["steps"]:
        idle = 0 if step["operations"] else idle + 1
        longest = max(longest, idle)
    repaired = any(form.visible(q["text"])[:300] != q["text"][:300] for t in row["transcript"] for q in t["questions"])
    return longest >= chat.MOST_IDLE or repaired


def split(rows: dict[str, dict]) -> tuple[dict[str, dict], list[str]]:
    """(what stays as it is, what has to run again). A check stands on the chat and the checks before it."""
    again = {k for k, r in rows.items() if touched(r)}
    for key, row in rows.items():
        if row["kind"].startswith(run.CHECKS):
            before = [run.arm_key(run.DESIGNED, row["idea"]), *(run.check_key(row["idea"], s) for s in run.STAGES[:run.STAGES.index(row["stage"])])]
            if again & set(before):
                again.add(key)
    return {k: r for k, r in rows.items() if k not in again}, sorted(again)


def main(argv: list[str]) -> int:
    folder = p22_state() / "results"
    old = folder / f"{argv[0]}.jsonl" if argv else folder / "missing"
    if not old.exists() or argv[0] == run.frozen()[:16]:
        print(__doc__)
        return 2
    kept, again = split(Records(old).items())
    print(f"carried: {len(kept)}\nto run again: {', '.join(again) or 'none'}")
    if "--write" in argv:
        new = Records(folder / f"{run.frozen()[:16]}.jsonl")
        for key, row in kept.items():
            if not new.get(key):
                new.put(key, row | {"carried_from": argv[0]})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
