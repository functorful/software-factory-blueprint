"""Send one round of a coding assignment to the local model and keep the conversation and its numbers.

    python3 lm.py <assignment id> <prompt file> [feedback kind]

The conversation is kept in lm/<id>.json, each reply in lm/<id>.r<n>.md, and one line per round in lm/rounds.jsonl.
"""
import json
import os
import pathlib
import sys
import time
import urllib.request

URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL = "coder"
HERE = pathlib.Path(__file__).parent / "lm"
SYSTEM = ("You write code for a small security prototype. Follow the specification exactly. Use only what the "
          "specification and the given files show; do not invent functions of the given modules. Answer with complete "
          "files only, each as a fenced code block preceded by a line `FILE: <path>`. No commentary outside the files.")


def main() -> None:
    ident, prompt_file = sys.argv[1], pathlib.Path(sys.argv[2])
    feedback = sys.argv[3] if len(sys.argv) > 3 else "none"
    HERE.mkdir(exist_ok=True)
    talk_path = HERE / f"{ident}.json"
    talk = json.loads(talk_path.read_text()) if talk_path.exists() else [{"role": "system", "content": SYSTEM}]
    talk.append({"role": "user", "content": prompt_file.read_text()})
    effort = os.environ.get("LM_EFFORT", "")  # "" is the server's default (high); "low" is the other value it offers
    request_body = {"model": MODEL, "messages": talk, "max_tokens": int(os.environ.get("LM_MAX", "60000"))}
    if effort:
        request_body["reasoning_effort"] = effort
    body = json.dumps(request_body).encode()
    started = time.time()
    request = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=3000) as response:
        answer = json.loads(response.read())
    seconds = round(time.time() - started, 1)
    message = answer["choices"][0]["message"]
    talk.append({"role": "assistant", "content": message.get("content") or ""})
    talk_path.write_text(json.dumps(talk, indent=1))
    number = sum(1 for m in talk if m["role"] == "assistant")
    (HERE / f"{ident}.r{number}.md").write_text(message.get("content") or "")
    (HERE / f"{ident}.r{number}.reasoning.md").write_text(message.get("reasoning_content") or "")
    usage = answer.get("usage", {})
    line = {"id": ident, "round": number, "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
            "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
            "seconds": seconds, "feedback_kind": feedback, "effort": effort or "default", "finish": answer["choices"][0].get("finish_reason"),
            "reasoning_chars": len(message.get("reasoning_content") or ""),
            "tokens_per_second": round((answer.get("timings") or {}).get("predicted_per_second") or 0, 1)}
    with (HERE / "rounds.jsonl").open("a") as out:
        out.write(json.dumps(line) + "\n")
    print(json.dumps(line))


if __name__ == "__main__":
    main()
