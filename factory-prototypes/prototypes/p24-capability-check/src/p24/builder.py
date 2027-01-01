"""OPERATOR STEP: the builder agent writes the honest Java changes (0263): each spec twice, code and tests together, one try.

    python -m p24.builder toolchain                 copies the JDK, Gradle and the libraries out of the image, once (no model)
    python -m p24.builder rehearse                  a scripted agent in a real agent cell runs the product's tests (no model)
    python -m p24.builder pilot|run [--dry-run]     paid: try 1 of two specs drawn by seed; then every try that is left
    python -m p24.builder judge                     every change through the Java cell: tests, the check, the list (no model)

The agent works in the factory's agent cell with the toolchain mounted read-only and no network. Its change is taken from the
folder, never run on this machine, and judged in a Java cell. The 40 reviews of 0269 are left out (0275).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

from adapters.agent.claude_code.adapter import ClaudeCodeAgent
from adapters.sandbox.interface import Mount
from p17 import cells as p17_cells
from p2 import patches, repos, router as routing, workers as w
from p2.session import KEY_ENV, key_present, ports_taken, runtime_named
from p24 import STATE, javacell, plan, specs

TOOLCHAIN = STATE / "toolchain"
CHANGES = STATE / "changes"  # `<spec>-<n>/row.json` and `patch.diff`
LEDGER_LABELS = (plan.PILOT, plan.RUN)
TRY_CAP_USD = 0.70  # twenty tries stay under the $15 cap
TIMEOUT_S, TURNS = 1800, 60
GRADLE = "/opt/p24bin/gradle-offline"
PILOT_SPECS = 2
MODULES = ("domain", "application", "infrastructure", "cli")
ANY_REPOSITORY = repos.NOTES  # the session needs one of P2's repositories for its test mounts; the agent is not told of it


BUILD_OUTPUT = frozenset({"build", ".gradle"})  # what Gradle leaves in the folder; the product's own .gitignore names both


def taken(base: dict[str, bytes], clean: Path) -> bytes:
    """The change as a patch: what the cell left in the folder against the product, without what the product's own
    `.gitignore` leaves out (Gradle's output, class files)."""
    kept = {}
    for path in sorted(clean.rglob("*")):
        name = path.relative_to(clean)
        if path.is_file() and not path.is_symlink() and not BUILD_OUTPUT.intersection(name.parts) and path.suffix != ".class":
            kept[name.as_posix()] = path.read_bytes()
    return patches.between(base, kept) if kept != base else b""


def mounts() -> tuple[Mount, ...]:
    return (Mount(str(TOOLCHAIN / "jdk"), "/opt/jdk"), Mount(str(TOOLCHAIN / "gradle"), "/opt/gradle"),
            Mount(str(TOOLCHAIN / "gradle-ro"), "/opt/gradle-ro"), Mount(str(TOOLCHAIN / "bin"), "/opt/p24bin"))


def brief(spec: specs.Spec) -> str:
    """What the builder agent is told. Frozen after the pilot (0270 freeze c). It does not name the check or the list."""
    clauses = "\n".join(f"- **{c['id']}** {c['text']}\n" + "\n".join(f"  - Example: given {e['given']}, then {e['then']}." for e in c["examples"])
                        for c in spec.clauses)
    return "\n\n".join([
        f"You are working on one task in the Java 21 repository in the current folder (a Gradle build with the modules "
        f"{', '.join(MODULES)}).\n\n# {spec.title}\n\n{spec.why}",
        f"## What must be true\n\n{clauses}",
        "## Not part of this\n\n" + "\n".join(f"- {line}" for line in spec.out_of_scope),
        "## Your task\n\n- Write the change and its tests together. The tests show each clause and its examples.\n"
        "- Follow the code and the tests that are there: the same style, the same helpers, AssertJ assertions.\n"
        "- Read `CONTRIBUTING.md` first if there is one.",
        "## Limits\n\n" + "\n".join(f"- {line}" for line in [
            f"You may add or change only: {', '.join(f'`{p}`' for p in spec.allowed())}. A change anywhere else is refused.",
            "No new dependency and no change to a build file. There is no network.",
            "Leave your work in the files. Do not commit; the factory takes the change from the folder."]),
        f"## Checks\n\n- `{GRADLE} test` runs every test, as the factory will. `{GRADLE} :cli:test --tests '*LsCommand*'` runs some. "
        "The first run takes about a minute.\n- Your change is accepted only if every test of the repository passes.",
    ]) + "\n"


def wanted() -> list[tuple[str, int]]:
    """Every try, the pilot's first: try 1 of two specs drawn by seed, then the rest in spec order."""
    pilot = [(name, 1) for name in sorted(random.Random(plan.SEED).sample(plan.SPECS, PILOT_SPECS))]
    return pilot + [(name, n) for n in range(1, plan.TRIES + 1) for name in plan.SPECS if (name, n) not in pilot]


def done(name: str, n: int) -> bool:
    return (CHANGES / f"{name}-{n}" / w.ROW).is_file()


def spent() -> float:
    from p17 import runs
    return runs.spent(LEDGER_LABELS)


def problems(dry: bool) -> list[str]:
    from factory import host_firewall
    from p24 import approve
    found = list(approve.missing())
    status = host_firewall.marker_status(host_firewall.load())
    if status.state != host_firewall.STATE_INSTALLED:
        found.append(f"host firewall {status.state}: {status.detail} (sudo host/cell-firewall.sh install)")
    if not TOOLCHAIN.is_dir():
        found.append("the toolchain is not copied out of the image: python -m p24.builder toolchain")
    if not dry and ports_taken():
        found.append(f"ports {ports_taken()} are in use: another prototype's cells are running")
    if not dry and not key_present():
        found.append(f"{KEY_ENV} is not set in this shell; export it here and only here")
    return found


def build(session, tries: list[tuple[str, int]], agent=None) -> int:
    cells = p17_cells.Cells(session, agent=agent or (lambda model: ClaudeCodeAgent(model, plan.EFFORT, routing.MAX_OUTPUT_TOKENS)),
                            secret_values=tuple(filter(None, [os.environ.get(KEY_ENV)])), recordings=STATE / "recordings")
    base = javacell.product()
    for name, n in tries:
        spec = specs.load(name)
        try:
            ended = cells.run(f"{name}-{n}", brief(spec), base, ANY_REPOSITORY, plan.SONNET, cap_usd=TRY_CAP_USD, timeout_s=TIMEOUT_S, turns=TURNS,
                              mounts=mounts(), spec=name, spec_sha256=spec.sha256, n=n, role="builder")
        except (p17_cells.CapReached, p17_cells.Away) as stop:
            print(f"stopped: {stop}")
            return 1
        patch = taken(base, Path(ended.result.handoff.clean_dir)) if ended.result is not None else b""
        p17_cells.write_row(CHANGES / f"{name}-{n}", ended.row() | {"spec": name, "n": n, "patch_bytes": len(patch)}, patch)
        print(json.dumps({"try": f"{name}-{n}", "how": ended.how or "ended", "usd": round(ended.spent_usd, 4), "patch_bytes": len(patch)}), flush=True)
        if ended.how == p17_cells.INTERRUPTED:
            print(f"stopped: {ended.reason}")
            return 1
    return 0


def judge() -> list[dict]:
    """Each change in a Java cell with no network: does every test pass, what does the check say, what is on the list."""
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    from p24 import lines, score
    runtime = AppleContainerRuntime()
    image, _ = javacell.ensure_image(runtime)
    base, rows = javacell.product(), []
    for folder in sorted(CHANGES.iterdir()):
        row = json.loads((folder / w.ROW).read_text())
        out = {"try": folder.name, "spec": row["spec"], "n": row["n"], "how": row["how"] or "ended", "patch_bytes": row["patch_bytes"]}
        if row["patch_bytes"]:
            spec = specs.load(row["spec"])
            tree = repos.patched(base, [(folder / w.PATCH).read_bytes()])
            outside = sorted(path for path in set(base) | set(tree) if base.get(path) != tree.get(path)
                             and not any(path == allowed or path.startswith(allowed.rstrip("/") + "/") for allowed in spec.allowed()))
            tests = javacell.run(runtime, image, {"do": "tests", "tree": "tree"}, {"tree": tree}, timeout_s=1800)
            out |= {"outside_allowed": outside, "tests_passed": bool(tests.result.get("passed")) if not tests.error else False,
                    "tests": tests.result.get("tests") if not tests.error else None, "tests_error": tests.error}
            if out["tests_passed"]:
                facts = javacell.run(runtime, image, {"do": "facts", "modules": list(MODULES)}, {"before": base, "after": tree}, timeout_s=1800)
                if facts.error:
                    out["check_error"] = facts.error
                else:
                    code = (facts.result["before"]["rows"], facts.result["after"]["rows"])
                    entries = [{"capability": e.capability, "component": e.component} for e in spec.capabilities]
                    out["with_field"] = score.judge(base, tree, entries, MODULES, rows=code)
                    out["without_field"] = score.judge(base, tree, (), MODULES, rows=code)
                out["list"] = lines.listed(runtime, image, base, tree)
        rows.append(out)
        print(json.dumps({k: out.get(k) for k in ("try", "how", "tests_passed", "tests")}), flush=True)
    (STATE / "scores").mkdir(exist_ok=True)
    (STATE / "scores" / "java-changes.json").write_text(json.dumps(rows))
    return rows


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="p24-builder")
    parser.add_argument("what", choices=("toolchain", "rehearse", "pilot", "run", "judge"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.what == "toolchain":
        from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
        runtime = AppleContainerRuntime()
        image, _ = javacell.ensure_image(runtime)
        job = javacell.run(runtime, image, {"do": "export"}, {}, timeout_s=900, keep={"toolchain": TOOLCHAIN})
        print(job.error or f"{TOOLCHAIN}: {job.result['exported']}")
        return 1 if job.error else 0
    if args.what == "judge":
        judge()
        return 0
    if args.what == "rehearse":
        from p24 import rehearsal
        return rehearsal.main()
    todo = [t for t in wanted() if not done(*t)]
    todo = todo[:PILOT_SPECS] if args.what == "pilot" else todo
    cap = plan.PILOT_CAP_USD if args.what == "pilot" else plan.CAP_USD
    found = problems(args.dry_run)
    print(f"P24 {args.what}: paid so far ${spent():.2f} of ${plan.CAP_USD:.0f}; this step may reach ${min(cap, len(todo) * TRY_CAP_USD):.2f} "
          f"({len(todo)} tries at up to ${TRY_CAP_USD:.2f}). {plan.SONNET}, effort {plan.EFFORT}. Prices checked {plan.PRICES_CHECKED}.")
    print("tries: " + ", ".join(f"{name}-{n}" for name, n in todo))
    if args.dry_run:
        print("before a real run: " + ("; ".join(found) or "nothing is missing") + "\ndry run: nothing was started and nothing was paid.")
        return 0
    if found:
        print("refused:\n- " + "\n- ".join(found))
        return 2
    from p17 import runs
    session = runs.paid(runtime_named(plan.RUNTIME), plan.PILOT if args.what == "pilot" else plan.RUN, plan.CAP_USD, spent())
    try:
        return build(session, todo)
    finally:
        session.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
