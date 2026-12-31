import p17  # noqa: F401 - before any module of P2 that builds a path from its state folder (0180)

import pytest

from adapters.sandbox.apple_container.adapter import AppleContainerRuntime

OUTCOMES: dict[str, list] = {}


@pytest.fixture(scope="session")
def runtime():
    found = AppleContainerRuntime()
    found.ensure_ready()
    return found


def pytest_runtest_logreport(report):
    if report.when == "call" and "container" in report.keywords:
        OUTCOMES[report.nodeid.rsplit("::", 1)[-1]] = [report.outcome, round(report.duration, 1)]


def pytest_sessionfinish(session):
    """The check with real cells leaves a signed record when `make` asks for it and the tree is clean."""
    from p17 import report
    if OUTCOMES:
        report.record_if_asked({"endings": {"tests": OUTCOMES, "passed": sum(o == "passed" for o, _ in OUTCOMES.values())}})
