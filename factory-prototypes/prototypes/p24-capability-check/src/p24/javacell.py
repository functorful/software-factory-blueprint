"""The Java cell (0264): the image, the product's pinned tree, and one job in one cell with no network.

    python -m p24.javacell context      the build context, from the local clone of the product
    python -m p24.javacell image        builds the image if it is missing; prints its tag
    python -m p24.javacell tests        free check 2: the product's unit tests in the cell, without a network
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from adapters.sandbox.interface import LABEL_KEY, NETWORK_NONE, STATE_RUNNING, CellSpec, Mount, SandboxRuntime
from p24 import HOME, ROOT, STATE, plan

CELL = HOME / "cell"
CONTAINERFILE = CELL / "Containerfile"
CHECK = HOME / "src" / "p24check"  # the check itself: runs in the cell, standard library only
LINES = HOME / "src" / "p24lines"  # the unexplained lines (0268): the same
CONTEXT = STATE / "java-context"
CLONE_ENV = "FACTORY_P24_PRODUCT_CLONE"
IMAGE_NAME = "factory-p24-java"
LABEL = "p24"
BUILDER = "buildkit"  # the runtime's own image builder: not a cell of any prototype
MARKER = "FACTORY-P24-RESULT "
RESULT_FILE = "result.json"
MAX_RESULT = 64 << 20
POLL_S = 0.2
IN, OUT, CODE = "/in", "/out", "/p24"
CPUS, MEMORY = 4, "8g"
EXECUTABLE = ("gradlew",)  # with `*.sh`, the only files of the pinned tree whose mode matters


class ProductChanged(RuntimeError):
    """The clone does not hold the pinned commit, or the commit's tree is not the pinned one."""


def clone() -> Path:
    return Path(os.environ.get(CLONE_ENV) or ROOT.parents[1] / plan.PRODUCT)


def _git(*args: str) -> bytes:
    # The clone is the operator's own. Nothing is written to it; these commands read objects and run no hook or filter.
    return subprocess.run(["git", "-C", str(clone()), *args], capture_output=True, check=True).stdout


def product() -> dict[str, bytes]:
    """Every file of the product at the pinned commit, by path. Read from the clone's objects; its work tree is not touched."""
    tree = _git("rev-parse", f"{plan.PRODUCT_COMMIT}^{{tree}}").decode().strip()
    if tree != plan.PRODUCT_TREE:
        raise ProductChanged(f"{clone()}: {plan.PRODUCT_COMMIT} has the tree {tree}, the pin is {plan.PRODUCT_TREE}")
    files = {}
    for line in _git("ls-tree", "-r", "-z", tree).decode().split("\0"):
        if line:
            meta, name = line.split("\t", 1)
            mode, kind, blob = meta.split()
            if kind != "blob" or mode not in ("100644", "100755"):
                raise ProductChanged(f"{name}: a {kind} of mode {mode}, not a plain file")
            files[name] = _git("cat-file", "blob", blob)
    return files


def write_tree(root: Path, files: dict[str, bytes]) -> None:
    for name, data in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        if PurePosixPath(name).name in EXECUTABLE or name.endswith(".sh"):
            path.chmod(0o755)


def context() -> Path:
    """The folder the image is built from: the product and the fetch script, nothing else."""
    if CONTEXT.exists():
        shutil.rmtree(CONTEXT)
    write_tree(CONTEXT / "product", product())
    shutil.copyfile(CELL / "fetch.py", CONTEXT / "fetch.py")
    return CONTEXT


def image_tag() -> str:
    digest = hashlib.sha256()
    for part in (CONTAINERFILE.read_bytes(), (CELL / "fetch.py").read_bytes(), plan.PRODUCT_TREE, plan.JDK_SHA256, plan.GRADLE_SHA256):
        digest.update(part if isinstance(part, bytes) else part.encode())
    return f"{IMAGE_NAME}:{digest.hexdigest()[:12]}"


def ensure_image(runtime: SandboxRuntime) -> tuple[str, float | None]:
    tag = image_tag()
    if runtime.image_exists(tag):
        return tag, None
    began = time.monotonic()
    runtime.build_image(str(context()), str(CONTAINERFILE), tag, {"JDK_URL": plan.JDK_URL, "JDK_SHA256": plan.JDK_SHA256,
                                                                "GRADLE_URL": plan.GRADLE_URL, "GRADLE_SHA256": plan.GRADLE_SHA256})
    return tag, round(time.monotonic() - began, 1)


@dataclass
class Job:
    result: dict = field(default_factory=dict)
    wall_s: float = 0.0
    timed_out: bool = False
    error: str = ""
    log: str = ""


def others_running() -> list[str]:
    """Cells that are not P24's (0260 decision 5): P23's, or another prototype's. P24 waits while there are any."""
    data = json.loads(subprocess.run(["container", "ls", "--format", "json"], capture_output=True, text=True, check=True).stdout or "[]")
    return [c["id"] for c in data if c["id"] != BUILDER and c["configuration"].get("labels", {}).get(LABEL_KEY) != LABEL]


def run(runtime: SandboxRuntime, image: str, job: dict, trees: dict[str, dict[str, bytes]], *, timeout_s: float, folders: dict[str, Path] | None = None,
        keep: dict[str, Path] | None = None) -> Job:
    """One job in one cell: `job` and `trees` go in read-only, one result file comes out. The cell has no network and is removed.

    `folders` are further read-only folders of the host, mounted at `/in-<key>`. `keep` names folders of the job's output
    that are moved to a place on the host when the job ends well and nothing is there yet."""
    name = f"p24-{secrets.token_hex(4)}"
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    scratch = Path(tempfile.mkdtemp(prefix="job-", dir=STATE))
    done, began = Job(), time.monotonic()
    try:
        (scratch / "in").mkdir()
        (scratch / "out").mkdir()
        scratch.chmod(0o755)
        (scratch / "out").chmod(0o777)  # the job's user in the cell is not the host's
        (scratch / "in" / "job.json").write_text(json.dumps(job))
        for tree, files in trees.items():
            write_tree(scratch / "in" / tree, files)
        code = scratch / "code"
        for package in (CHECK, LINES):
            shutil.copytree(package, code / package.name, ignore=shutil.ignore_patterns("__pycache__"))
        for path in CELL.iterdir():
            if path.suffix in (".py", ".java"):
                shutil.copyfile(path, code / path.name)
        mounts = [Mount(str(scratch / "in"), IN), Mount(str(scratch / "out"), OUT, read_only=False), Mount(str(code), CODE)]
        mounts += [Mount(str(path), f"{IN}-{key}") for key, path in (folders or {}).items()]
        runtime.start_cell(CellSpec(name=name, image=image, network=NETWORK_NONE, command=[], mounts=mounts, tmpfs=["/tmp"], read_only_root=False,
                                    cpus=CPUS, memory=MEMORY, cap_add=["CAP_KILL"], labels={LABEL_KEY: LABEL}))
        while runtime.state(name) == STATE_RUNNING:
            if time.monotonic() - began > timeout_s:
                done.timed_out = True
                break
            time.sleep(POLL_S)
        done.log = runtime.logs(name)[-4000:]
        lines = [line for line in done.log.splitlines() if line.startswith(MARKER)]
        path = scratch / "out" / RESULT_FILE
        if done.timed_out:
            done.error = f"the cell did not finish in {timeout_s} s"
        elif len(lines) != 1 or not path.is_file():
            done.error = f"the cell printed {len(lines)} result lines: {done.log[-600:]}"
        elif path.stat().st_size > MAX_RESULT:
            done.error = f"the result has {path.stat().st_size} bytes"
        else:
            data = path.read_bytes()
            said = json.loads(lines[0][len(MARKER):])
            if said.get("sha256") != hashlib.sha256(data).hexdigest():
                done.error = "the result file is not the one the job announced"
            else:
                done.result = json.loads(data)
                for name, to in (keep or {}).items():  # a folder the job made in its output: kept when the job ended well
                    if (scratch / "out" / name).is_dir() and not to.exists():
                        shutil.move(str(scratch / "out" / name), str(to))
                done.error = str(done.result.get("error", ""))[:600] if isinstance(done.result, dict) else ""
    except Exception as exc:  # noqa: BLE001 - any failure to run is a failure, never a pass
        done.error = f"{type(exc).__name__}: {exc}"[:600]
    finally:
        runtime.kill(name)
        runtime.remove(name)
        shutil.rmtree(scratch, ignore_errors=True)
        done.wall_s = round(time.monotonic() - began, 1)
    return done


def main(argv: list[str]) -> int:
    from adapters.sandbox.apple_container.adapter import AppleContainerRuntime
    runtime = AppleContainerRuntime()
    if argv == ["context"]:
        print(context())
        return 0
    runtime.ensure_ready()
    tag, seconds = ensure_image(runtime)
    if argv == ["image"]:
        print(tag, "built in" if seconds else "was there", seconds or "")
        return 0
    if argv == ["tests"]:
        done = run(runtime, tag, {"do": "tests"}, {}, timeout_s=1800)
        print(done.error or json.dumps(done.result, indent=1))
        return 0 if not done.error and done.result.get("passed") else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
