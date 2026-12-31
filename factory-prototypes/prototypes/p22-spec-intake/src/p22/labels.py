"""What the build session labels by hand (records 0206 point 6, 0207 point 4), without seeing which check or arm it came from.

    python -m p22.labels --export     # writes `.factory/p22/labels/todo.json`, shuffled
    python -m p22.labels --check      # how many of them have a label in `labels.json`

A question about a broken spec is a `catch` (the right clause and the planted point), a `real-gap` (something else the spec
really leaves open), or `noise`. A quote `supports` its clause, or does not.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys

from p10.store import Records
from p22 import broken, form, run
from p22.state import PROTOTYPE_DIR, p22_state

LABELS = PROTOTYPE_DIR / "labels.json"
CATCH, GAP, NOISE = QUESTION_LABELS = ("catch", "real-gap", "noise")
SUPPORTS, DOES_NOT = QUOTE_LABELS = ("supports", "does-not-support")
SEED = "p22-labels-1"
CRITICS = (run.CRITIC, run.CRITIC_PLAIN, run.CRITIC_AGAIN)


def name(*parts: str) -> str:
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()[:12]


def questions(row: dict, way: str = "") -> list[dict]:
    """The questions of one check on one broken spec, each with the name its label has. `way`: how readers' answers were compared."""
    found = row["found"]
    if row["check"] in CRITICS:
        return [{"id": name(row["case"], q["clause"], q["case"], q["question"]), "spec": row["case"], "clause": q["clause"], "case": q["case"],
                 "question": q["question"], "kinds": []} for q in found.get("questions", [])]
    answers = {c["id"]: c for c in found.get("cases", [])}
    items = []
    for flag in found.get("flags", {}).get(way, []):
        case = answers[flag["id"]]
        text = f"{flag['question']} Readers: {' | '.join(case['answers'])}. The example: {case['then'] or 'none'}"
        items.append({"id": name(row["case"], flag["id"], text), "spec": row["case"], "clause": flag["clause"], "case": flag["case"], "question": text,
                      "kinds": flag["kinds"]})
    return items


def every_question(store: Records) -> dict[str, dict]:
    from p22 import checks

    found = {}
    for row in store.items().values():
        if row["kind"].startswith(run.BROKEN):
            for way in (checks.LETTER, checks.MODEL):
                found |= {q["id"]: q for q in questions(row, way)}
    return found


def every_quote(store: Records) -> dict[str, dict]:
    found = {}
    for row in store.items().values():
        if row["kind"].startswith(run.ARM):
            for clause in row["spec"]["clauses"]:
                if clause["origin"]["how"] == form.SAID:
                    quote = clause["origin"].get("quote", "")
                    found[name(row["idea"], clause["text"], quote)] = {"idea": row["idea"], "clause": clause["text"], "quote": quote}
    return found


def given() -> dict[str, str]:
    return json.loads(LABELS.read_text()) if LABELS.exists() else {}


def main(argv: list[str]) -> int:
    store = Records(p22_state() / "results" / f"{run.frozen()[:16]}.jsonl")
    asked, quoted, labels = every_question(store), every_quote(store), given()
    if argv == ["--export"]:
        planted = {c.id: {"fault": c.kind, "place": c.place} for c in broken.cases()}
        todo = [{k: v for k, v in q.items() if k != "kinds"} | {"planted": planted[q["spec"]]} for q in asked.values()]
        quotes = [{"id": key} | q for key, q in quoted.items()]
        random.Random(SEED).shuffle(todo)
        random.Random(SEED).shuffle(quotes)
        path = p22_state() / "labels" / "todo.json"
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"questions": todo, "quotes": quotes}, indent=1, ensure_ascii=False))
        print(f"{len(todo)} questions and {len(quotes)} quotes to label")
        return 0
    wrong = [k for k in asked if labels.get(k) not in QUESTION_LABELS] + [k for k in quoted if labels.get(k) not in QUOTE_LABELS]
    print(f"{len(asked)} questions, {len(quoted)} quotes, {len(wrong)} without a label")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
