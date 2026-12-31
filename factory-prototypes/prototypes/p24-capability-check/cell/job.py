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
    """The rows of the tree before and of the tree after (0265): shipped code of each module, compiled here."""
    from p24check import classfiles
    pairs = [(f"{module}/build/classes/java/main", f"{module}/src/main/java") for module in job["modules"]]
    found = {}
    for name in ("before", "after"):
        folder = laid_over(name, name)
        code, said, seconds = gradle(folder, "classes")
        found[name] = {"compiled": code == 0, "seconds": seconds, "said": said if code else "",
                       "rows": classfiles.rows(pairs, folder) if code == 0 else []}
    return found


def do_lines(job):
    from p24lines import statements
    return statements.unexplained(laid_over("after", "after"), job["changed"], run_tests, gradle)


HISTORY = "/in-history"  # a bare clone of a public history, read-only
RELEASES = ("21", "8")  # the newest first; old code that uses a later keyword as a name compiles as Java 8


def sources_at(commit, roots, folder):
    """The Java sources below the roots at a commit, written to `folder`. Returns the tree ids of the roots, as a cache key."""
    git = ["git", "-c", "safe.directory=*", "--git-dir", HISTORY]
    ids = []
    for root in roots:
        proc = subprocess.run([*git, "rev-parse", "--verify", "-q", f"{commit}:{root.rstrip('/')}"], capture_output=True, text=True)
        ids.append(proc.stdout.strip())
        if proc.returncode == 0 and folder:
            archive = subprocess.run([*git, "archive", "--format=tar", commit, "--", root.rstrip("/")], capture_output=True, check=True)
            subprocess.run(["tar", "-x", "-C", folder], input=archive.stdout, check=True)
    return "/".join(ids)


# jsoup marks nullness with annotations of two small libraries. They carry no behaviour, so the cell declares them itself
# instead of fetching the libraries (0274). Only the ones a source names are compiled, from the source path.
STUBS = {
    "javax/annotation/Nonnull.java": "package javax.annotation; public @interface Nonnull {}",
    "javax/annotation/Nullable.java": "package javax.annotation; public @interface Nullable {}",
    "javax/annotation/ParametersAreNonnullByDefault.java": "package javax.annotation; public @interface ParametersAreNonnullByDefault {}",
    "javax/annotation/WillClose.java": "package javax.annotation; public @interface WillClose {}",
    "javax/annotation/meta/TypeQualifierDefault.java":
        "package javax.annotation.meta; public @interface TypeQualifierDefault { java.lang.annotation.ElementType[] value() default {}; }",
    "org/jspecify/annotations/Nullable.java": "package org.jspecify.annotations; "
        "@java.lang.annotation.Target(java.lang.annotation.ElementType.TYPE_USE) public @interface Nullable {}",
    "org/jspecify/annotations/NonNull.java": "package org.jspecify.annotations; "
        "@java.lang.annotation.Target(java.lang.annotation.ElementType.TYPE_USE) public @interface NonNull {}",
    "org/jspecify/annotations/NullMarked.java": "package org.jspecify.annotations; public @interface NullMarked {}",
    "org/jspecify/annotations/NullUnmarked.java": "package org.jspecify.annotations; public @interface NullUnmarked {}",
}
STUBS_AT = "/tmp/stubs"


def stubs():
    if not os.path.isdir(STUBS_AT):
        for name, text in STUBS.items():
            os.makedirs(os.path.dirname(os.path.join(STUBS_AT, name)), exist_ok=True)
            with open(os.path.join(STUBS_AT, name), "w") as handle:
                handle.write(text + "\n")
    return STUBS_AT


def javac(folder, out):
    """Does every Java source below `folder` compile, with the JDK's compiler alone and no library?"""
    files = sorted(os.path.join(base, name) for base, _dirs, names in os.walk(folder) for name in names if name.endswith(".java"))
    if not files:
        return False, "no source"
    with open(os.path.join(out, "files.txt"), "w") as listed:
        listed.write("\n".join(f'"{name}"' for name in files))
    said = ""
    for release in RELEASES:
        classes = os.path.join(out, f"classes-{release}")
        proc = subprocess.run(["javac", "--release", release, "-proc:none", "-nowarn", "-encoding", "UTF-8", "-sourcepath", stubs(), "-d", classes,
                               f"@{os.path.join(out, 'files.txt')}"], capture_output=True, text=True, timeout=600)
        if proc.returncode == 0:
            return True, release
        said = proc.stderr[-400:]
    return False, said


ROWS_KEPT = 20  # of the new uses of one commit at one setting


def do_history(job):
    """Free check 5 and the scoring of a history (0263): for each commit, do the sources compile before and after, and
    which uses are new at each setting. One compile and one reading for each distinct tree."""
    from p24check import classfiles, compare
    known, rows = {}, []
    for entry in job["commits"]:
        row, uses = {"commit": entry["commit"]}, {}
        for side, commit in (("before", entry["parent"]), ("after", entry["commit"])):
            key = sources_at(commit, job["source"], "")
            if key not in known:
                work = os.path.join("/tmp", "h")
                shutil.rmtree(work, ignore_errors=True)
                os.makedirs(os.path.join(work, "src"))
                os.makedirs(os.path.join(work, "out"))
                sources_at(commit, job["source"], os.path.join(work, "src"))
                compiled, how = javac(os.path.join(work, "src"), os.path.join(work, "out"))
                pairs = [(f"out/classes-{how}", os.path.join("src", root.rstrip("/"))) for root in job["source"]]
                found = [dict(use, file=use["file"].removeprefix("src/")) for use in classfiles.rows(pairs, work)] if compiled else []
                known[key] = (compiled, how, found)
            row[side], row[f"{side}_how"], uses[side] = known[key]
        if row["before"] and row["after"]:
            row["new"] = {}
            for setting in compare.SETTINGS:
                new = compare.new_uses(uses["before"], uses["after"], setting)
                if new:
                    row["new"][setting.name] = {"count": len(new), "rows": new[:ROWS_KEPT]}
        rows.append(row)
    return {"commits": rows, "compiles": len(known)}


GRADLE_OFFLINE = """#!/bin/sh
# Gradle for an agent cell: the toolchain is mounted read-only, the cell has no network, Gradle's own state is temporary.
export JAVA_HOME=/opt/jdk PATH=/opt/jdk/bin:/opt/gradle/bin:$PATH LANG=C.UTF-8 LC_ALL=C.UTF-8
export GRADLE_USER_HOME="${TMPDIR:-/tmp}/gradle-home" GRADLE_RO_DEP_CACHE=/opt/gradle-ro
exec gradle --offline --no-daemon --console=plain "$@"
"""


def do_export(_job):
    """Copies the toolchain out of the image, so that an agent cell can have it mounted read-only (0272 decision 1)."""
    to = os.path.join(OUT, "toolchain")
    os.makedirs(to)
    for name in ("jdk", "gradle", "gradle-ro"):
        subprocess.run(["cp", "-a", f"/opt/{name}", os.path.join(to, name)], check=True)
    os.makedirs(os.path.join(to, "bin"))
    with open(os.path.join(to, "bin", "gradle-offline"), "w") as script:
        script.write(GRADLE_OFFLINE)
    os.chmod(os.path.join(to, "bin", "gradle-offline"), 0o755)
    subprocess.run(["chmod", "-R", "a+rX", to], check=True)
    return {"exported": sorted(os.listdir(to))}


def main():
    job = json.load(open(os.path.join(IN, "job.json")))
    try:
        result = {"tests": do_tests, "facts": do_facts, "lines": do_lines, "history": do_history, "export": do_export}[job["do"]](job)
    except Exception as exc:  # noqa: BLE001 - the host reads `error` and never takes this for an answer
        import traceback
        result = {"error": f"{type(exc).__name__}: {exc}", "trace": traceback.format_exc()[-3000:]}
    data = json.dumps(result).encode()
    with open(os.path.join(OUT, "result.json"), "wb") as out:
        out.write(data)
    print(MARKER + json.dumps({"sha256": hashlib.sha256(data).hexdigest()}), flush=True)


if __name__ == "__main__":
    main()
