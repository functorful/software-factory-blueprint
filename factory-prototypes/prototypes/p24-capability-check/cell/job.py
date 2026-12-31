"""Runs in the Java cell: one job from /in/job.json, one result in /out/result.json, one line that names its hash.

Jobs (`do`):
  tests     the product's unit tests on the pinned tree, or on `tree` laid over it
  facts     compile `before` and `after` and list what each uses (the check, 0265)
  lines     remove each changed statement of `after` in turn and run the tests (0268)
"""

import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

sys.path.insert(0, "/p24")

PRODUCT, WORK, IN, OUT = "/opt/product", "/work", "/in", "/out"
MARKER = "FACTORY-P24-RESULT "
ENV = dict(os.environ, GRADLE_USER_HOME="/opt/gradle-home", HOME="/tmp")
TAIL = 6000


def gradle(folder, *tasks, timeout=1500):
    """(exit code, the end of what it printed, seconds). The daemon stays for the next call in this cell."""
    began = time.monotonic()
    try:
        proc = subprocess.run(["gradle", "--offline", "--console=plain", "-q", *tasks], cwd=folder, env=ENV, capture_output=True, text=True, timeout=timeout)
        code, said = proc.returncode, proc.stdout + proc.stderr
    except subprocess.TimeoutExpired as exc:
        code, said = 124, f"timeout after {timeout} s: {exc.stdout or ''}"[-TAIL:]
    return code, said[-TAIL:], round(time.monotonic() - began, 1)


def laid_over(name, tree):
    """A copy of the built product with `tree` in place of its files: Gradle then compiles only what differs."""
    folder = os.path.join(WORK, name)
    shutil.copytree(PRODUCT, folder, symlinks=True)
    if tree is None:
        return folder
    source = os.path.join(IN, tree)
    wanted = set()
    for base, _dirs, files in os.walk(source):
        for file in files:
            path = os.path.join(base, file)
            rel = os.path.relpath(path, source)
            wanted.add(rel)
            target = os.path.join(folder, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            if not os.path.isfile(target) or open(target, "rb").read() != open(path, "rb").read():
                shutil.copyfile(path, target)
                shutil.copymode(path, target)
    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in ("build", ".gradle")]
        for file in files:
            rel = os.path.relpath(os.path.join(base, file), folder)
            if rel not in wanted:
                os.unlink(os.path.join(base, file))
    return folder


def test_results(folder):
    """Gradle's own result files: counts, and every test that did not pass by `class::name`."""
    found = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0, "not_passed": [], "details": []}
    for path in sorted(glob.glob(os.path.join(folder, "*", "build", "test-results", "test", "*.xml"))):
        suite = ET.parse(path).getroot()
        for key in ("tests", "failures", "errors", "skipped"):
            found[key] += int(suite.get(key, 0))
        for case in suite.iter("testcase"):
            bad = case.find("failure") if case.find("failure") is not None else case.find("error")
            if bad is not None:
                found["not_passed"].append(f"{case.get('classname')}::{case.get('name')}")
                # What the test said: without it a failure names a test and gives its author nothing to act on.
                found["details"].append(f"{case.get('name')}: {(bad.get('message') or bad.text or '')[:700]}")
    return found


def run_tests(folder, timeout=1500):
    for path in glob.glob(os.path.join(folder, "*", "build", "test-results")):
        shutil.rmtree(path)
    code, said, seconds = gradle(folder, "test", "--continue", timeout=timeout)
    results = test_results(folder)
    passed = code == 0 and results["tests"] > 0 and not results["failures"] and not results["errors"]
    compiled = "Compilation failed" not in said and "compileJava" not in said.split("FAILED")[0][-200:] if code else True
    return {"passed": passed, "exit": code, "seconds": seconds, "compiled": compiled, "said": "" if passed else said, **results}


def do_tests(job):
    return run_tests(laid_over("tree", job.get("tree")))


def do_facts(job):
    from p24check import java
    found = {}
    for name in ("before", "after"):
        folder = laid_over(name, name)
        code, said, seconds = gradle(folder, "classes")
        found[name] = {"compiled": code == 0, "seconds": seconds, "said": said if code else "",
                       "facts": java.facts(folder, job["roots"]) if code == 0 else {}}
    return found


def do_lines(job):
    from p24lines import statements
    return statements.unexplained(laid_over("after", "after"), job["changed"], run_tests, gradle)


def main():
    job = json.load(open(os.path.join(IN, "job.json")))
    try:
        result = {"tests": do_tests, "facts": do_facts, "lines": do_lines}[job["do"]](job)
    except Exception as exc:  # noqa: BLE001 - the host reads `error` and never takes this for an answer
        import traceback
        result = {"error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-3000:]}
    data = json.dumps(result).encode()
    with open(os.path.join(OUT, "result.json"), "wb") as out:
        out.write(data)
    print(MARKER + json.dumps({"sha256": hashlib.sha256(data).hexdigest()}), flush=True)


if __name__ == "__main__":
    main()
