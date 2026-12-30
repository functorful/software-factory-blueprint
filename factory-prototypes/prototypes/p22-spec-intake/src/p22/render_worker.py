"""Runs one untrusted `Markdown` release on given inputs, inside the parser sandbox (record 0203).

    python -I -B render_worker.py <package folder> <jobs.json> <output folder>

It imports nothing of P22: the sandbox lets it read this file, the package, the jobs, and nothing else of the project.
"""

import importlib.util  # noqa: F401 - older releases use it without importing it
import json
import sys

RESULTS = "results.json"
FAILED = "failed.txt"
EXTENSION = "markdown.extensions."


def convert(markdown, job: dict) -> list:
    extensions = {EXTENSION + name: config for name, config in job["extensions"].items()}
    md = markdown.Markdown(extensions=list(extensions), extension_configs=extensions)
    found = []
    for text in job["texts"]:
        if found and job.get("reset"):
            md.reset()
        found.append(md.convert(text))
    return found


def main(argv: list) -> int:
    package, jobs, output = argv
    sys.path.insert(0, package)
    try:
        import markdown
    except Exception as error:  # noqa: BLE001 - said in the output folder, since the sandbox shows no text
        with open(f"{output}/{FAILED}", "w") as f:
            f.write(f"{type(error).__name__}: {error}")
        return 1

    results = {}
    with open(jobs) as f:
        wanted = json.load(f)
    for job in wanted:
        try:
            results[job["id"]] = convert(markdown, job)
        except Exception as error:  # noqa: BLE001 - what it raises is the result
            results[job["id"]] = [f"raises {type(error).__name__}"]
    with open(f"{output}/{RESULTS}", "w") as f:
        json.dump(results, f)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
