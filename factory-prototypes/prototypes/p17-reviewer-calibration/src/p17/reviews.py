"""One review: a pack, a form, a model, an answer (0185). An answer that is none is asked for once more; then the review has failed."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from pathlib import Path

from p10 import client as p10
from p17 import STATE, plan, prompt, verdict as v
from p17.cells import CONTAINED, ENDED, SESSION_TOOLS, Away, CapReached, Cells, write_row
from p17.pack import Pack
from p17.writers import attempt
from p2 import specs, workers as w
from p2.session import Session

REVIEWS = STATE / "reviews"
READS_RUN = "p17-reads"
ANSWERS = 2  # how often one is asked for
NO_ANSWER = (p10.OUTCOME_UNREACHABLE,)


@dataclass(frozen=True)
class Item:
    """One review to make. `subject`: a case, a build, or a repair."""

    subject: str
    spec: str
    form: str
    model: str
    run: int = 1
    group: str = ""  # what it is for: main, second, defended, build, repair, pilot

    @property
    def key(self) -> str:
        return f"{self.subject}-{self.form}-{plan.TIER_OF[self.model].lower()}-{self.run}"


@dataclass
class Reviewer:
    cells: Cells
    folder: Path = REVIEWS

    def __post_init__(self) -> None:
        session: Session = self.cells.session
        host, port = "127.0.0.1", session.plane.gateway.server_address[1]
        self.client = p10.GatewayClient(session.plane.ledger, None, f"http://{host}:{port}", run=READS_RUN, in_flight=plan.SLOTS)

    def done(self, item: Item) -> bool:
        return (self.folder / item.key / w.ROW).is_file()

    def review(self, item: Item, pack: Pack, tree: dict[str, bytes], mounts: tuple = ()) -> dict:
        """The row of this review, written when it is over. {} if it was there."""
        if self.done(item):
            return {}
        clauses, tries, answer = tuple(c["id"] for c in specs.load(item.spec).clauses), [], None
        contained = False
        for _ in range(ANSWERS):
            one = self._reads(item, pack, clauses) if item.form == plan.READS else self._runs(item, pack, clauses, tree, mounts)
            answer = one.pop("answer")
            tries.append(one)
            contained = one["how"] == CONTAINED
            if answer is not None or contained:
                break
        row = {"key": item.key, "subject": item.subject, "spec": item.spec, "form": item.form, "model": item.model, "run": item.run, "group": item.group,
               "outcome": answer.verdict if answer else v.CONTAINED if contained else v.FAILED, "findings": answer.to_dict()["findings"] if answer else [],
               "tries": tries, "pack_sha256": pack.sha256, "pack_tokens": pack.tokens, "pack_cut": list(pack.cut)}
        row |= {name: round(sum(t[name] for t in tries), 6) for name in ("usd", "seconds", "tokens_in", "tokens_out", "calls")}
        write_row(self.folder / item.key, row)
        return row

    def _reads(self, item: Item, pack: Pack, clauses: tuple[str, ...]) -> dict:
        system, content = prompt.reads(pack)
        try:
            reply = self.client.call(step=item.form, unit=item.key, model=item.model, system=system, content=[p10.text_block(content)], schema=v.schema(pack.tests, clauses),
                                     effort=plan.EFFORT, max_tokens=plan.READ_TOKENS, input_tokens=pack.tokens)
        except p10.BudgetStop as exc:
            raise CapReached(str(exc)) from exc
        if reply.outcome in NO_ANSWER or reply.outcome.startswith("http-"):
            raise Away(reply.outcome)
        answer, reason = None, "" if reply.ok else reply.outcome
        if reply.ok:
            try:
                answer = v.parse(reply.data, pack.tests, clauses)
            except v.Broken as exc:
                reason = str(exc)
        return {"answer": answer, "how": ENDED, "reason": reason, "usd": reply.cost_usd, "seconds": reply.latency_s, "tokens_in": reply.input_tokens_total(),
                "tokens_out": reply.usage.get("output_tokens", 0), "calls": 1, "raw": reply.data}

    def _runs(self, item: Item, pack: Pack, clauses: tuple[str, ...], tree: dict[str, bytes], mounts: tuple) -> dict:
        repository = plan.repository(item.spec)
        text = prompt.runs(pack, repository)
        # The cell's name goes into its environment and its paths, so it says nothing about the subject (free check 6).
        done = attempt(self.cells, f"review-{secrets.token_hex(3)}", text, tree, repository, item.model, cap_usd=plan.REVIEW_USD, timeout_s=plan.REVIEW_S,
                       turns=plan.REVIEW_TURNS, without=SESSION_TOOLS, mounts=mounts)
        answer, reason = None, done.how or done.reason
        if done.how == ENDED:
            try:
                answer = v.from_text(v.last_message(v.calls_of(done.recording), text), pack.tests, clauses)
            except v.Broken as exc:
                reason = str(exc)
        row = done.row()
        usage = [c["usage"] for c in row["calls"]]
        blocked = [{"kind": e["kind"], "data": e["data"]} for e in done.result.blocked] if done.result else []
        return {"answer": answer, "how": done.how, "reason": reason, "usd": done.spent_usd, "seconds": round(done.seconds, 1),
                "tokens_in": sum(u.get(k, 0) or 0 for u in usage for k in p10.USAGE_KEYS if k != "output_tokens"),
                "tokens_out": sum(u.get("output_tokens", 0) or 0 for u in usage), "calls": len(usage), "cell": done.name, "turns": row.get("turns"),
                "test_runs": row.get("test_runs", 0), "blocked": blocked, "recording": done.index}


