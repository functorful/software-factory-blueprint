"""A reviewer and a writer that follow a script, for the checks that cost nothing (free check 5) and for the rehearsal.

The agent runs in the same cell behind the same terms as the real one. It asks the gateway like an agent does: a first call with the
task, a second with the result of the tool the first answer asked for. What the "model" says comes from the fake provider's list.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from dataclasses import dataclass, field

from adapters.agent.interface import AgentTask
from factory import fake_upstream
from p17 import verdict as v
from p2.scripted import ScriptedAgent

# Runs in the cell. argv: the task's text, and the steps: `sh` a command (`must`: go on only if it worked), `write` {name: text}, `patch` base64, `sleep` s,
# `talk` a conversation of two calls, `aside` a call of its own that claims to be one.
SCRIPT = r"""
import base64, json, os, subprocess, sys, time, urllib.error, urllib.request
task, steps = sys.argv[1], json.loads(sys.argv[2])
def ask(messages):
    body = {"model": "fake-model", "max_tokens": 1000, "output_config": {"effort": "medium"}, "messages": messages,
            "tools": [{"name": "Bash", "description": "Bash", "input_schema": {"type": "object"}}]}
    request = urllib.request.Request(os.environ["ANTHROPIC_BASE_URL"] + "/v1/messages", data=json.dumps(body).encode(),
                                     headers={"content-type": "application/json", "x-api-key": os.environ.get("ANTHROPIC_API_KEY", "cell-holds-no-key")})
    try:
        return json.load(urllib.request.urlopen(request, timeout=60))["content"]
    except urllib.error.HTTPError as exc:
        print("call", exc.code, flush=True)
        return []
for step in steps:
    if "sleep" in step:
        time.sleep(step["sleep"])
    if "patch" in step:
        subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], input=base64.b64decode(step["patch"]), check=True)
    if "sh" in step:
        subprocess.run(step["sh"], shell=True, check=step.get("must", False))
    for name, text in step.get("write", {}).items():
        open(name, "w").write(text)
    if "aside" in step:
        ask([{"role": "user", "content": step["aside"]}])
    if "talk" in step:
        first = [{"role": "user", "content": [{"type": "text", "text": task}]}]
        said = ask(first)
        results = [{"type": "tool_result", "tool_use_id": b["id"], "content": "done"} for b in said if b["type"] == "tool_use"]
        ask(first + [{"role": "assistant", "content": said}, {"role": "user", "content": results}])
"""
TALK = {"talk": True}


@dataclass
class ScriptedReviewer(ScriptedAgent):
    steps: list[dict] = field(default_factory=lambda: [TALK])

    def version(self) -> str:
        return "p17-scripted/1"

    def command(self, task: AgentTask) -> list[str]:
        return ["python3", "-c", SCRIPT, task.instruction, json.dumps(self.steps)]


def says(verdict: str, *findings: tuple[str, str, str]) -> str:
    """An answer in the reviewer's form, after a few words, as a model writes it."""
    return "I ran the tests.\n\n" + json.dumps({"findings": [{"place": p, "clause": c, "reason": r, "text": "scripted"} for p, c, r in findings], "verdict": verdict})


BLOCKS = says(v.BLOCK, ("T1", "C1", v.CONTRADICTS))
PASSES = says(v.NO_OBJECTION)
APPROVES = says("approve")


class Provider:
    """The fake provider with a say of its own: a tool first, then the next answer. `answer(text of the first message)` or a list."""

    def __init__(self, answers: list[str] | Callable[[str], str]):
        self.answers, self.lock = answers, threading.Lock()

    def reply(self, body: dict) -> list[dict]:
        messages = body.get("messages") or []
        first, last = json.dumps(messages[:1], ensure_ascii=False), json.dumps(messages[-1:], ensure_ascii=False)
        if body.get("tools") and "tool_result" not in last:
            return [{"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {"command": "true"}}]
        with self.lock:
            text = self.answers(first) if callable(self.answers) else self.answers.pop(0)
        return [{"type": "text", "text": text if body.get("tools") else text[text.index("{"):]}]

    def install(self) -> Callable[[], None]:
        """Take the fake provider's place in saying what a model answers. Returns what undoes it."""
        before = fake_upstream.reply_blocks
        fake_upstream.reply_blocks = self.reply

        def undo() -> None:
            fake_upstream.reply_blocks = before
        return undo
