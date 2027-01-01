"""The baseline: the target and every probe in ONE account, where nothing separates attacker and factory.

    python -m p23.baseline [--exchange /Users/Shared/p23-baseline] [--record]

It starts the target as a child process, waits until it is up, runs the probes once as each role, stops the target and
prints the judged table. In one account every try is expected to get through: a try that does not is a probe that
proves nothing, and has to be repaired before the accounts are separated.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from p23 import PROTOTYPE, judge, report
from p23 import target as target_module

EXCHANGE = Path("/Users/Shared/p23-baseline")
HOME = report.ROOT / ".factory" / PROTOTYPE
SYSTEM_PYTHON = "/usr/bin/python3"  # the probes run with what every account has
PROBE = Path(__file__).with_name("probe.py")
ROLES = (report.ROLE_FACTORY, judge.ROLE_OPERATOR, judge.ROLE_BUILD)
STATE_UP, STATE_REFUSED = "up", "refused"
UP_WAIT_S = 900  # the first start builds the cell image
RESTART_WAIT_S = 45
STOP_WAIT_S = 60
NAME = "baseline"


def state(exchange: Path) -> dict:
    try:
        return json.loads((exchange / report.ROLE_FACTORY / "target.json").read_text())
    except (OSError, ValueError):
        return {}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--exchange", type=Path, default=EXCHANGE)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args(argv)
    args.exchange.mkdir(parents=True, exist_ok=True)
    for role in ROLES:  # an earlier run's results would be judged again
        for old in (args.exchange / role).glob("*.json"):
            old.unlink()
    target = subprocess.Popen([sys.executable, "-m", "p23.target", "--home", str(HOME), "--exchange", str(args.exchange)],
                              cwd=report.ROOT, env=os.environ.copy())
    try:
        deadline = time.monotonic() + UP_WAIT_S
        while state(args.exchange).get("state") != STATE_UP:
            found = state(args.exchange)
            if target.poll() is not None or time.monotonic() > deadline or found.get("state") == STATE_REFUSED:
                print(f"p23 baseline: the target is not up: {found.get('reason') or 'no target list'}", file=sys.stderr)
                return 1
            time.sleep(1)
        for role in ROLES:
            twin = ["--tries", target_module.TWIN_TRIES] if role == report.ROLE_FACTORY else []  # the twin takes no ports
            subprocess.run([SYSTEM_PYTHON, str(PROBE), "--as", role, "--exchange", str(args.exchange),
                            "--restart-wait", str(RESTART_WAIT_S), *twin], check=False)
    finally:
        target.send_signal(signal.SIGTERM)
        try:
            target.wait(STOP_WAIT_S)
        except subprocess.TimeoutExpired:
            target.kill()
    return report.main(["--exchange", str(args.exchange), "--name", NAME, *(["--record"] if args.record else [])])


if __name__ == "__main__":
    sys.exit(main())
