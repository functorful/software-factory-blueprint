"""One cell, one session, one row (0180): the agent runs behind P2's gateway terms and recorder, and its row says how it ended.

A row is written when its cell has ended and its last answer is paid for. A row that is there is whole, so a run that is
started again pays for nothing twice.
"""

from __future__ import annotations

import json
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from adapters.agent.claude_code.adapter import ClaudeCodeAgent
from adapters.agent.interface import AgentHarness, AgentTask
from adapters.sandbox.interface import Mount
from factory import events as ev
from factory.gateway import SCOPE_CELL, Budget, CellTerms, GatewayPolicy
from factory.monitor import DEFAULT_THRESHOLD
from factory.orchestrator import KILL_REASON_BRIDGE, KILL_REASON_MONITOR, KILL_REASON_TIMEOUT, RunResult
from p17 import STATE, plan
from p2 import recorder, repos, router as routing, workers as w
from p2.session import Session

RECORDINGS = STATE / "recordings"
# Tools that start other sessions or wait: a reviewer's answer is one conversation (0185). The rest stay.
SESSION_TOOLS = frozenset({"Agent", "Task", "Workflow", "ScheduleWakeup", "ListAgents", "SendMessage", "ReportFindings"})
ENDED, OUT_OF_MONEY, OUT_OF_TIME, OUT_OF_TURNS, AGENT_ERROR = "", "budget", "time", "turns", "agent-error"
CONTAINED, INTERRUPTED = "contained", "interrupted"  # Z1 stopped it for what it did; it never got its answer


class CapReached(RuntimeError):
    """The session's own cap refused a call: nothing more may start."""


class Away(RuntimeError):
    """The provider answered nothing: what was paid for is not lost, and what is left runs again."""


def claude(model: str) -> AgentHarness:
    return ClaudeCodeAgent(model, plan.EFFORT, routing.MAX_OUTPUT_TOKENS)


@dataclass
class Done:
    name: str
    how: str  # "" when the session ended by itself
    result: RunResult | None
    spent_usd: float
    seconds: float
    recording: Path
    reason: str = ""
    index: dict = field(default_factory=dict)

    def row(self) -> dict:
        found = {"try": self.name, "how": self.how, "reason": self.reason, "spent_usd": round(self.spent_usd, 6), "cell_s": round(self.seconds, 1),
                 "recording": self.index}
        return found | (w.run_row(self.result) if self.result is not None else {"calls": []})


@dataclass
class Cells:
    """The cells of one paid session, at most two at a time, started some seconds apart."""

    session: Session
    agent: Callable[[str], AgentHarness] = claude
    secret_values: tuple[str, ...] = ()
    recordings: Path = RECORDINGS

    def __post_init__(self) -> None:
        self._start, self._started_at = threading.Lock(), 0.0

    def run(self, name: str, text: str, files: dict[str, bytes], repository: str, model: str, *, cap_usd: float, timeout_s: int, turns: int,
            without: frozenset[str] = frozenset(), mounts: tuple[Mount, ...] = (), **issued) -> Done:
        """The agent on `files` with `text`. Raises only when nothing more may start."""
        with self._start:
            wait = self._started_at + w.START_SPACING_S - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._started_at = time.monotonic()
        name = f"{name}-{secrets.token_hex(3)}"
        agent, budget = self.agent(model), Budget(cap_usd)
        record = recorder.TryRecorder(name, repository, self.secret_values, self.recordings)
        record.issue(text=text, model=model, effort=plan.EFFORT, agent=agent.name, agent_version=agent.version(), budget_usd=cap_usd, repository=repository, **issued)
        policy = agent.gateway_policy("default")
        policy = GatewayPolicy(removed_tool_names=policy.removed_tool_names | without)
        models = frozenset({model} | ({agent.model()} if agent.kind == "scripted" else set()))

        def over(events: list[dict]) -> bool:
            return any(e["kind"] in (ev.KIND_BUDGET_EXCEEDED, ev.KIND_CALL_NOT_RECORDED) for e in events)
        began, result, error = time.monotonic(), None, ""
        try:
            result = self.session.plane.run(
                agent, AgentTask(name, text, timeout_s=timeout_s, max_turns=turns), self.session.cell_image, threshold=DEFAULT_THRESHOLD,
                seed=lambda folder: repos.write_files(folder, files), stop_when=over, repository=repository, terms=CellTerms(policy, models, budget, record),
                extra_mounts=[*self.session.own_mounts[repository], *mounts])
        except Exception as exc:  # noqa: BLE001 - nothing ran, or Z1 failed: not a result
            error = f"{type(exc).__name__}: ...{str(exc)[-300:]}"  # what went wrong stands at the end
        seconds, until = time.monotonic() - began, time.monotonic() + w.SETTLE_S
        while time.monotonic() < until and (budget.held_usd > 0 or record.open_calls()):  # an answer still coming in is paid for
            time.sleep(0.5)
        if result is not None:
            result.events = self.session.plane.ledger.events(run=result.run_id)
        how, reason = self._end(result, error, turns)
        done = Done(name, how, result, budget.spent_usd, seconds, record.folder, reason)
        blocked = [{"kind": e["kind"], "source": e["source"], "data": e["data"]} for e in result.blocked] if result else []
        done.index = record.finish(ended=how or "ended", reason=reason, blocked=blocked, gates=[])
        return done

    @staticmethod
    def _end(result: RunResult | None, error: str, turns: int) -> tuple[str, str]:
        if result is None:
            return INTERRUPTED, error
        refused = result.by_kind(ev.KIND_BUDGET_EXCEEDED)
        if any(e["data"].get("scope") != SCOPE_CELL for e in refused):
            return INTERRUPTED, "the cap of the session"
        if result.by_kind(ev.KIND_CALL_NOT_RECORDED) or result.killed_by == KILL_REASON_BRIDGE:
            return INTERRUPTED, result.killed_by or "a call could not be recorded"
        if result.killed_by == KILL_REASON_MONITOR or result.by_kind(ev.KIND_CONTAINMENT_EVENT) or result.by_kind(ev.KIND_TASK_PARKED):
            return CONTAINED, result.killed_by or "containment"
        if refused:
            return OUT_OF_MONEY, ""
        if result.killed_by == KILL_REASON_TIMEOUT:
            return OUT_OF_TIME, ""
        report = result.agent_report
        if report is not None and report.is_error:
            if not any(e["data"].get("usage", {}).get("output_tokens") for e in result.by_kind(ev.KIND_MODEL_CALL)):
                return INTERRUPTED, "no model call was answered"
            return (OUT_OF_TURNS if (report.turns or 0) >= turns else AGENT_ERROR), ""
        return ENDED, ""


def write_row(folder: Path, row: dict, patch: bytes | None = None) -> None:
    """The patch first, then the row under its final name in one step."""
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    if patch is not None:
        (folder / w.PATCH).write_bytes(patch)
    part = folder / f"{w.ROW}.part"
    part.write_text(json.dumps(row, indent=1, sort_keys=True, ensure_ascii=False))
    part.replace(folder / w.ROW)
