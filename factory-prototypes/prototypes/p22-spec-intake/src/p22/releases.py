"""The `Markdown` releases: pinned by hash, read as data, run only in the parser sandbox (record 0203).

    python -m p22.releases --fetch      # download what is missing and check it against the pins
    python -m p22.releases --observe    # run the ideas' observations and compare them with what the ideas say
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path, PurePosixPath

from adapters.parser_sandbox.interface import STATUS_OK
from adapters.parser_sandbox.macos_sandbox_exec.adapter import INTERPRETER_FLAGS, MacosSandboxExec
from p22 import render_worker
from p22.state import PROTOTYPE_DIR, factory_state, p22_state, printable

PINS = PROTOTYPE_DIR / "sources.json"
P2_VERSION = "3.11.4"  # P2 downloaded this one; it is read from P2's state when it is there
MAX_ARCHIVE = 4 << 20
WORKER = Path(render_worker.__file__).resolve()


class SourceChanged(RuntimeError):
    """An archive is not the one that was pinned, or is missing."""


def pins() -> dict[str, dict]:
    return json.loads(PINS.read_text())["releases"]


def archive(version: str) -> bytes:
    pin = pins()[version]
    for folder in (p22_state() / "sources", factory_state() / "p2" / "sources"):
        path = folder / pin["file"]
        if path.is_file():
            data = path.read_bytes()
            if hashlib.sha256(data).hexdigest() != pin["sha256"]:
                raise SourceChanged(f"{path.name} is not the pinned archive")
            return data
    raise SourceChanged(f"{pin['file']} is missing: run python -m p22.releases --fetch")


def files(version: str, prefix: str = "") -> dict[str, bytes]:
    """Regular files of a release by their path under its top folder."""
    found: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(archive(version)), mode="r:gz") as tar:
        for member in tar:
            parts = PurePosixPath(member.name).parts[1:]
            if not member.isreg() or not parts or ".." in parts:
                continue
            name = "/".join(parts)
            if name.startswith(prefix):
                handle = tar.extractfile(member)
                found[name] = handle.read() if handle else b""
    return found


def text(version: str, name: str) -> str:
    return files(version, name)[name].decode()


def fetch() -> list[str]:
    """Download what is missing. A pinned hash decides whether it is kept."""
    folder = p22_state() / "sources"
    folder.mkdir(parents=True, exist_ok=True)
    fetched = []
    for version, pin in pins().items():
        try:
            archive(version)
            continue
        except SourceChanged:
            pass
        with urllib.request.urlopen(pin["url"], timeout=60) as response:  # noqa: S310 - https, pinned by hash
            data = response.read(MAX_ARCHIVE + 1)
        if hashlib.sha256(data).hexdigest() != pin["sha256"]:
            raise SourceChanged(f"{pin['url']} no longer gives the pinned archive")
        (folder / pin["file"]).write_bytes(data)
        fetched.append(version)
    return fetched


def render(version: str, jobs: list[dict]) -> dict[str, list[str]]:
    """Convert each job's texts with one release, in the sandbox. A job: `id`, `texts`, `extensions` (name to its
    configuration), and `reset` to clear the converter between texts. Returns the HTML, or `raises <Error>`, per text."""
    box = MacosSandboxExec()
    work = Path(tempfile.mkdtemp(prefix="render-", dir=p22_state()))
    try:
        canary = box.self_test(work / "canary")
        if not canary.passed:
            raise RuntimeError(f"the sandbox failed its self-test, so nothing was run: {canary.detail}")
        package, out, request = work / "package", work / "out", work / "jobs.json"
        out.mkdir()
        for name, data in files(version, "markdown/").items():
            path = package / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        request.write_text(json.dumps(jobs))
        outcome = box.run([sys.executable, *INTERPRETER_FLAGS, str(WORKER), str(package), str(request), str(out)],
                          readable=[WORKER, package, request], output=out, listable=(package,))
        if outcome.status != STATUS_OK:
            why = out / render_worker.FAILED
            raise RuntimeError(f"Markdown {version} did not run in the sandbox: {outcome.status} "
                               f"{printable(why.read_text(), 300) if why.exists() else ''}")
        return json.loads((out / render_worker.RESULTS).read_text())
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv: list[str]) -> int:
    if argv == ["--fetch"]:
        print(f"fetched: {fetch() or 'nothing, all there'}")
        return 0
    if argv == ["--observe"]:
        from p22 import ideas

        wrong = ideas.check_observed()
        for line in wrong:
            print(line)
        print("every observed value is what the release does" if not wrong else f"{len(wrong)} differ")
        return 1 if wrong else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
