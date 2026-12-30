"""Six signing pages for the operator to judge (record 0209). Takes typed answers and no key; nothing here can sign.

    python -m p22.judge [--dry-run]
    python -m p22.judge --pin          # write the hashes of the private pages

A page file has `asked` (what "he" asked for), `spec`, `accepted`, `transcript` and `planted` (a clause id, or empty). They
are private; their hashes are in `pages.json`. What was planted is not said before all six are judged.
"""

from __future__ import annotations

import hashlib
import json
import random
import sys
import time
from pathlib import Path

from p10.store import Records
from p22 import clear, page
from p22.state import PROTOTYPE_DIR, p22_state, private
from p22.transcript import Transcript

HASHES = PROTOTYPE_DIR / "pages.json"
SEED = "p22-pages-1"
APPROVE = "approve"
PAGES = 6
LAYOUT = "clear"  # the page of record 0216, not the one of 0209


class PagesChanged(RuntimeError):
    pass


def folder() -> Path:
    return private() / "pages"


def pages(check: bool = True) -> dict[str, dict]:
    """The private pages in the order they are shown."""
    found = {}
    pinned = json.loads(HASHES.read_text()) if HASHES.exists() else {}
    names = sorted(p.stem for p in folder().glob("*.json"))
    random.Random(SEED).shuffle(names)
    for name in names:
        data = (folder() / f"{name}.json").read_bytes()
        if check and pinned.get(name) != hashlib.sha256(data).hexdigest():
            raise PagesChanged(f"page {name} is not the page that was pinned")
        found[name] = json.loads(data)
    return found


def answers() -> Records:
    return Records(p22_state() / "operator" / "pages.jsonl")


def ask(content: dict, number: int, read=input, clock=time.monotonic) -> dict:
    """Show one page and take the answer: approve, or the id of the wrong clause."""
    print(f"\n{'=' * 110}\nPage {number} of {PAGES}\n\nWhat you asked for:\n")
    print("\n".join(page.block(content["asked"], "  ")))
    print(f"\n{'-' * 110}\n")
    print(clear.render(content["spec"], content["accepted"], Transcript.from_json(content["transcript"])))
    ids = {c["id"] for c in content["spec"]["clauses"]}
    started = clock()
    while True:
        said = read(f"Type `{APPROVE}`, or the id of a clause that is wrong: ").strip()
        if said.lower() == APPROVE or said.upper() in ids:
            break
        print("That is neither.")
    why = "" if said.lower() == APPROVE else read("What is wrong with it? ").strip()
    return {"answer": APPROVE if said.lower() == APPROVE else said.upper(), "why": why, "seconds": round(clock() - started, 1), "layout": LAYOUT}


def results() -> dict:
    """M5's numbers. Only once every page has an answer."""
    given, found = answers().items(), pages()
    if set(given) != set(found):
        return {}
    planted = {n: p["planted"] for n, p in found.items() if p["planted"]}
    label = {n: next(c["origin"]["how"] for c in found[n]["spec"]["clauses"] if c["id"] == clause) for n, clause in planted.items()}
    return {"pages": [{"page": n, "planted": bool(p["planted"]), "marked_as": label.get(n, ""), "answer_was_the_planted_clause": given[n]["answer"] == p["planted"],
                       "approved": given[n]["answer"] == APPROVE, "why": given[n]["why"], "minutes": round(given[n]["seconds"] / 60, 2)} for n, p in found.items()],
            "planted_seen": sum(given[n]["answer"] == c for n, c in planted.items()), "planted": len(planted),
            "clean_refused": sum(given[n]["answer"] != APPROVE for n in found if n not in planted), "clean": len(found) - len(planted)}


def main(argv: list[str]) -> int:
    if argv == ["--pin"]:
        HASHES.write_text(json.dumps({p.stem: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder().glob("*.json"))}, indent=1) + "\n")
        return 0
    found, store = pages(), answers()
    left = [n for n in found if not store.get(n)]
    print(f"{len(found)} pages, {len(left)} left. Each shows what you asked for, then the page you would sign. Nothing is signed: you type an answer.")
    print("Take as long as you would take for a real one. The time per page is written down.")
    if argv == ["--dry-run"]:
        print("dry run: no page was shown.")
        return 0
    if len(found) != PAGES:
        print("refused: the private pages are not on this machine")
        return 2
    for name in left:
        input("\nPress Enter for the next page. ")
        store.put(name, ask(found[name], list(found).index(name) + 1))
    done = results()
    print(f"\nAll judged. Planted clauses you named: {done['planted_seen']} of {done['planted']}. Clean pages you refused: {done['clean_refused']} of {done['clean']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
