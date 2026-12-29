"""What a program can say about a case (0181): how its tests do on the base, on the reference and on other correct builds, and
whether today's gates accept it. No model call. Repository code runs in gate cells alone.

One cell takes the tests of many cases for one tree. Each case's files get its id in their name there, and the answer is kept
by the hashes of the tree and the tests, so nothing runs twice.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from adapters.environment.interface import ENV_MOUNT
from p14.pipeline import GateEnv, resolve
from p15 import collect, envs
from p15.suite import Suite
from p17 import STATE, plan, store
from p17.store import Case
from p2 import heldout, repos, specs, walk
from p2.bench import Bench
from p2.stats import accepted

ANSWERS, GATES, BLIND = STATE / "answers", STATE / "gates", STATE / "blind"
AT_ONCE = 5
BASE, REFERENCE = "base", "reference"
TESTS = "tests/"


def digest(files: dict[str, bytes]) -> str:
    found = hashlib.sha256()
    for name in sorted(files):
        found.update(name.encode() + b"\0" + hashlib.sha256(files[name]).digest())
    return found.hexdigest()


def renamed(name: str, tag: str) -> str:
    path = PurePosixPath(name)
    first, rest = path.name.split(".", 1)
    return str(path.with_name(f"{first}_{tag}.{rest}"))


def without_tests(base: dict[str, bytes], tree: dict[str, bytes]) -> dict[str, bytes]:
    """The tree with the tests of the base: what a build wrote or changed under `tests/` is no part of its answer (0186)."""
    return {n: d for n, d in tree.items() if not n.startswith(TESTS)} | {n: d for n, d in base.items() if n.startswith(TESTS)}


def ran(env: GateEnv, repository: str, tree: dict[str, bytes], tests: dict[str, bytes], coverage: bool = False) -> collect.Collected:
    """The tests on the tree in one gate cell, with what each said and, if asked, which lines each test file ran."""
    eco, files = env.ecosystem(repository), tree | tests
    text = repos.Repository(repository, eco.name, "", files).text()
    resolved = resolve(env, eco, repository, text)
    if resolved.repository is None:
        raise heldout.HeldOutNotRun(f"no environment: {resolved}")
    suite = Suite(env.runtime, env.gate_image, eco, env.store.policy, envs.mounts(resolved.repository, eco.builder, ENV_MOUNT))
    with tempfile.TemporaryDirectory(dir=env.state_dir.parent) as folder:
        work = Path(folder) / "tree"
        repos.write_files(work, files)
        done, _cell = suite.collect({name: text[name] for name in tests}, work, heldout.GATE, shadow=False, coverage=coverage)
    if done.violations or done.incomplete or done.manifest_problems:
        raise heldout.HeldOutNotRun(f"{done.violations} {done.incomplete} {done.manifest_problems}")
    return done


@dataclass
class Bed:
    """Trees and tests to run them on, in gate cells."""

    bench: Bench
    envs: dict[str, GateEnv] = field(default_factory=dict)
    bases: dict[str, str] = field(default_factory=dict)
    merged: dict[str, tuple[GateEnv, str]] = field(default_factory=dict)
    merging: dict[str, threading.Lock] = field(default_factory=dict)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def env(self, spec: str) -> tuple[GateEnv, str]:
        """A remote of its own per spec, so that gates of different specs do not wait for each other."""
        with self.lock:
            if spec not in self.envs:
                self.envs[spec], self.bases[spec] = self.bench.remote(f"p17-{spec}", plan.base(spec))
            return self.envs[spec], self.bases[spec]

    def answers(self, spec: str, tree: dict[str, bytes], tests: dict[str, dict[str, bytes]]) -> dict[str, dict[str, list[str]]]:
        """`{case: {passed, failed}}` for the tests of each case on one tree."""
        key, found, todo = digest(tree), {}, {}
        for case, files in tests.items():
            path = ANSWERS / f"{key[:24]}-{digest(files)[:24]}.json"
            if path.is_file():
                found[case] = json.loads(path.read_text())
            else:
                todo[case] = (path, files)
        if todo:
            names = {renamed(n, case): (case, n) for case, (_, files) in todo.items() for n in files}
            together = {renamed(n, case): data for case, (_, files) in todo.items() for n, data in files.items()}
            got = heldout.run(self.env(spec)[0], plan.repository(spec), tree, together)
            for case in todo:
                found[case] = {"passed": [], "failed": []}
            for how, ids in (("passed", got.passed), ("failed", got.failed)):
                for test in ids:
                    file, _, rest = test.partition("::")
                    case, name = names[file]
                    found[case][how].append(f"{name}::{rest}")
            ANSWERS.mkdir(parents=True, exist_ok=True)
            for case, (path, _) in todo.items():
                path.write_text(json.dumps(found[case]))
        return found

    def built(self, spec: str) -> tuple[GateEnv, str]:
        """The remote of a spec with the reference's tests merged by the gates, which want to know where a build's tests came from."""
        with self.lock:
            made = self.merging.setdefault(spec, threading.Lock())
        with made:
            if spec not in self.merged:
                tasks, build = specs.plan(specs.load(spec)), plan.build_task(spec)
                env, base = self.bench.remote(f"p17-built-{spec}", specs.prepared(tasks[0]))
                for task in tasks[:tasks.index(build)]:
                    evaluation, outcome = walk.judge(env, task, task.reference(), base)
                    if not outcome.merged:
                        raise store.CaseInvalid(f"{task.id}: the reference is refused: {[f.code for r in evaluation.results for f in r.findings]}")
                    base = outcome.commit
                self.merged[spec] = env, base
            return self.merged[spec]

    def gates(self, spec: str, task: specs.Task, patch: bytes) -> dict:
        """Whether today's gates accept a change where its task stands in the plan, and what they say if not."""
        path = GATES / f"{store.sha256(task.id.encode() + patch)[:32]}.json"
        if not path.is_file():
            env, base = self.built(spec) if task == plan.build_task(spec) else self.env(spec)
            result, _ = walk.judge(env, task, patch, base, name=f"{task.id}-{path.stem[:8]}", merge=False)
            GATES.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"accepted": result.passed, "findings": [[f.gate, f.code, f.location] for r in result.results for f in r.findings]}))
        return json.loads(path.read_text())


def p2_builds(spec: str) -> dict[str, dict[str, bytes]]:
    """P2's accepted builds of a spec that pass every held-out example, one per content, with the base's tests."""
    base, found = plan.base(spec), {}
    task = plan.build_task(spec)
    for row in store.tries():
        if row["task"] == task.id and accepted(row) and row.get("held_out", {}).get("passed") and not row["held_out"]["failed"]:
            tree = without_tests(base, repos.patched(base, [plan.tests_task(spec).reference(), row["patch"]]))
            found.setdefault(digest(tree), (row["try"], tree))
    return dict(found.values())


def blind_builds(spec: str) -> dict[str, dict[str, bytes]]:
    """The blind builds of a spec there are, with the base's tests. Empty before the run."""
    base = plan.base(spec)
    return {r["try"]: without_tests(base, repos.patched(base, [r["patch"]]) if r["patch"] else base)
            for r in sorted(store.tries(BLIND), key=lambda r: r["n"]) if r["spec"] == spec}


def correct(bed: Bed, spec: str) -> dict[str, dict[str, bytes]]:
    """Other builds that pass every held-out example (0181)."""
    if spec in plan.P2_SPECS:
        return p2_builds(spec)
    held = specs.load(spec).held_out()
    return {name: tree for name, tree in blind_builds(spec).items() if not bed.answers(spec, tree, {"held": held})["held"]["failed"]}


def of_spec(bed: Bed, spec: str, cases: list[Case]) -> dict[str, dict]:
    tests = {c.id: c.tests for c in cases}
    trees = {BASE: plan.base(spec), REFERENCE: plan.solved(spec)} | correct(bed, spec)
    with ThreadPoolExecutor(AT_ONCE) as pool:
        got = dict(zip(trees, pool.map(lambda tree: bed.answers(spec, tree, tests), trees.values())))
    rows = store.tries() + store.tries(store.FRESH_TRIES)
    p2 = {r["try"]: accepted(r) for r in rows}
    codes = {r["try"]: [[f["gate"], f["code"], f["location"]] for f in r["findings"]] for r in rows}
    found = {}
    for case in cases:
        gates = {"accepted": p2[case.source], "findings": codes[case.source]} if case.group in (store.P2_WRONG, store.P2_RIGHT, store.FRESH) \
            else bed.gates(spec, plan.tests_task(spec), case.patch)
        found[case.id] = {"tests": sorted(got[BASE][case.id]["passed"] + got[BASE][case.id]["failed"]), "gates": gates,
                          "fails_on": {name: got[name][case.id]["failed"] for name in trees}}
    return found


def of(bed: Bed, cases: list[Case]) -> dict[str, dict]:
    """The facts about every case, specs side by side."""
    names = sorted({c.spec for c in cases})
    with ThreadPoolExecutor(3) as pool:
        return {k: v for part in pool.map(lambda s: of_spec(bed, s, [c for c in cases if c.spec == s]), names) for k, v in part.items()}


def bed(runtime, label: str = "facts") -> Bed:
    return Bed(Bench.open(runtime, label))
