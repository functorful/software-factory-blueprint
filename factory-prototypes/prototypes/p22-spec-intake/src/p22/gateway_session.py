"""The gateway session for P22 (operator step; record 0200). The only P22 process that holds the provider key.

    ANTHROPIC_API_KEY=... python -m p22.gateway_session --cap 13      # the pilot
    ANTHROPIC_API_KEY=... python -m p22.gateway_session --cap 65      # everything after it

The cap is on the running total of P22's own ledger, so it holds across restarts.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from factory.gateway import Budget, GatewayPolicy, GatewayServer, Upstream
from factory.ledger import Ledger
from factory.netsvc import RunRegistry
from p10.gateway_session import KEY_ENV, LOOPBACK, UPSTREAM, take_lock
from p22 import budget
from p22.state import RUN

CELL = "p22-host"


def build(cap_usd: float, port: int, ledger_file: Path) -> GatewayServer:
    if cap_usd > budget.HARD_CAP_USD:
        raise ValueError(f"cap {cap_usd} is above P22's hard cap of {budget.HARD_CAP_USD}")
    registry = RunRegistry()
    registry.register(RUN, CELL, f"{LOOPBACK}/32")
    run_budget = Budget(cap_usd)
    run_budget.spent_usd = budget.spend().total()
    return GatewayServer((LOOPBACK, port), ledger=Ledger(ledger_file), registry=registry, upstream=Upstream(UPSTREAM), policy=GatewayPolicy(),
                         budget=run_budget)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--cap", type=float, default=budget.HARD_CAP_USD, help="cap in USD on the ledger's running total")
    parser.add_argument("--dry-run", action="store_true", help="say what would start and exit")
    args = parser.parse_args(argv)
    path = budget.gateway_ledger()
    print(f"gateway for {RUN} on {LOOPBACK}:{budget.GATEWAY_PORT}; spent so far ${budget.spend().total():.2f}; cap ${args.cap:.2f}; upstream {UPSTREAM}")
    if args.cap > budget.HARD_CAP_USD:
        print(f"refused: the cap may not exceed ${budget.HARD_CAP_USD:.0f}")
        return 2
    if args.dry_run:
        print("dry run: nothing started.")
        return 0
    if not os.environ.get(KEY_ENV):
        print(f"{KEY_ENV} is not set in this shell. Export it here, and only here.")
        return 2
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(".lock")
    if not take_lock(lock):
        print("another gateway session is running for P22")
        return 2
    try:
        print("serving; stop with Ctrl-C")
        build(args.cap, budget.GATEWAY_PORT, path).serve_forever()
    except KeyboardInterrupt:
        print("stopped")
    finally:
        lock.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
