"""One round of one coding assignment to the operator's local model (0271).

    python ask.py <assignment-id> <round> <prompt-file> [--after <earlier-round> ...]

The prompt and the answer are kept under `.factory/p24/local-model/<id>/` (not in git: an answer may hold a carrier, 0261).
What is printed is one JSON line for the round, in the terms of `assignments.jsonl`. Files of the answer are written to
`<id>/round-<n>/files/` from blocks of the form

    === FILE: path/of/the/file ===
    ...content...
    === END ===

The model never sees a hostile case, a record or a result (0271).
"""

import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL = "coder"
STATE = Path(__file__).resolve().parents[3] / ".factory" / "p24" / "local-model"
TIMEOUT_S = 3600
MAX_TOKENS = 24000
# At the server's default effort the model spent all 24,000 tokens thinking and gave no answer (assignments A01 and A02,
# first round). Every round records the effort it ran at.
EFFORT = os.environ.get("P24_LOCAL_EFFORT", "low")
BLOCK = re.compile(r"^=== FILE: (?P<path>[^\n=]+?) ===\n(?P<body>.*?)\n=== END ===$", re.S | re.M)
FORMAT = """Answer with every file you create or change, complete, each in a block of exactly this form and nothing else around it:

=== FILE: path/from/the/repository/root ===
<the whole content of the file>
=== END ===

No Markdown fences inside or around the blocks. A short note may follow the last block."""


def messages(folder: Path, rounds: list[int], prompt: str) -> list[dict]:
    said = []
    for earlier in rounds:
        said.append({"role": "user", "content": (folder / f"round-{earlier}.prompt.md").read_text()})
        said.append({"role": "assistant", "content": (folder / f"round-{earlier}.answer.md").read_text()})
    return [*said, {"role": "user", "content": prompt}]


def files_of(answer: str) -> dict[str, str]:
    found = {}
    for match in BLOCK.finditer(answer):
        path = match["path"].strip()
        if path.startswith("/") or ".." in path.split("/"):
            raise SystemExit(f"the answer names the path {path}")
        body = match["body"]
        if body.startswith("```"):  # a fence the answer was told not to write: taken off, and noted by the reviewer
            body = body.split("\n", 1)[1].rsplit("```", 1)[0].rstrip("\n")
        found[path] = body + "\n"
    return found


def main(argv: list[str]) -> int:
    name, number, prompt_file, *rest = argv
    earlier = [int(value) for value in rest[1:]] if rest[:1] == ["--after"] else []
    folder = STATE / name
    folder.mkdir(parents=True, exist_ok=True)
    prompt = Path(prompt_file).read_text()
    (folder / f"round-{number}.prompt.md").write_text(prompt)
    body = json.dumps({"model": MODEL, "messages": messages(folder, earlier, prompt), "max_tokens": MAX_TOKENS, "reasoning_effort": EFFORT}).encode()
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    began = time.monotonic()
    request = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as response:  # noqa: S310 - the operator's own server on this machine
        reply = json.loads(response.read())
    seconds = round(time.monotonic() - began, 1)
    choice = reply["choices"][0]
    answer = choice["message"].get("content") or ""
    (folder / f"round-{number}.answer.md").write_text(answer)
    (folder / f"round-{number}.reasoning.md").write_text(choice["message"].get("reasoning_content") or "")
    files = files_of(answer)
    for path, content in files.items():
        target = folder / f"round-{number}" / "files" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)
    usage = reply.get("usage", {})
    line = {"id": name, "round": int(number), "effort": EFFORT, "started_at": started, "seconds": seconds, "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"), "finish": choice.get("finish_reason"), "files": sorted(files),
            "lines_delivered": sum(content.count("\n") for content in files.values())}
    with (folder / "rounds.jsonl").open("a") as log:
        log.write(json.dumps(line) + "\n")
    print(json.dumps(line))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
