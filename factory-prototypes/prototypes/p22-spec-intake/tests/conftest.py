"""P22's tests. No cell, no money, no network. The `src` folders are put on the path here, so no shared setting changes."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
USED = ("p10-token-economics", "p11-reader", "p14-gate-core", "p15-test-integrity", "p18-confirmation-flow", "p20-scheduler", "p2-end-to-end", "p22-spec-intake")
for name in USED:
    folder = str(ROOT / "prototypes" / name / "src")
    if folder not in sys.path:
        sys.path.insert(0, folder)

from p10 import client, state  # noqa: E402

NO_GATEWAY = "http://127.0.0.1:9"  # the discard port: nothing answers there


@pytest.fixture(autouse=True)
def no_provider(monkeypatch):
    from p22 import budget
    for variable in state.KEY_ENVS:
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setattr(client, "DEFAULT_GATEWAY", NO_GATEWAY)
    monkeypatch.setattr(budget, "GATEWAY_URL", NO_GATEWAY)


def held_out_here() -> bool:
    from p22.state import private
    return (private() / "ideas").exists()


def release_here() -> bool:
    from p22.releases import SourceChanged, archive, pins
    try:
        return all(archive(version) for version in pins())
    except SourceChanged:
        return False


needs_private = pytest.mark.skipif(not held_out_here(), reason="the held-out ideas and pages are not on this machine")
needs_releases = pytest.mark.skipif(not release_here(), reason="the pinned releases are not on this machine: python -m p22.releases --fetch")
