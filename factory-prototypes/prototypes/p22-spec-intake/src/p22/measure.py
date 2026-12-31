"""Signed measurement records for P22, each with the conditions it was made under (record 0207)."""

from __future__ import annotations

import platform
import time
from pathlib import Path

from factory import manifest
from factory.gateway import PriceTable
from factory.ledger import Ledger
from factory.measure import write_record
from p10 import client
from p22 import budget, run
from p22.calls import EFFORT, SMALL, T2, T3
from p22.state import MEASUREMENTS, PROTOTYPE, ROOT, factory_state, p22_state


def conditions() -> dict:
    machine = manifest.machine_class()
    return {"prototype": PROTOTYPE, "machine": machine, "macos": machine["os_version"], "python": platform.python_version(),
            "factory_setup": manifest.git_state(ROOT), "frozen": run.frozen(), "T3": T3, "T2": T2, "stand_in_and_comparison": SMALL, "effort": EFFORT,
            "critic_planner_baselines": "T3", "readers_and_scorer": "T2", "code_shown_is_from": "before the change",
            "built_by": "Claude Opus 5.6; the brief names Fable 5.2 (record 0200)", "model_family": "one provider's models throughout",
            "api_version": client.API_VERSION, "price_table": PriceTable().version}


def sign_and_write(name: str, metrics: dict, more: dict | None = None) -> Path:
    """`more`: conditions that only this measurement has."""
    session = time.strftime("%Y%m%dT%H%M%S") + f"-p22-{name}"
    record = {"session": session, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "measurement": name, "conditions": conditions() | (more or {}), "metrics": metrics,
              "ledgers": {}}
    for path in (budget.gateway_ledger(), p22_state() / "ledgers" / "harness.jsonl"):
        if path.exists():
            ledger = Ledger(path)
            record["ledgers"][path.stem] = {"head": ledger.head, "entries": len(ledger.events())}
    key = manifest.OperatorKey(factory_state() / "keys").ensure()
    record["operator_key"] = {"fingerprint": key.fingerprint(), "public_key": key.public.read_text().strip()}
    path, signature = manifest.write_signed(record, factory_state() / "manifests" / f"{session}.json", key)
    MEASUREMENTS.mkdir(parents=True, exist_ok=True)
    (MEASUREMENTS / f"{path.stem}.manifest.json").write_text(path.read_text())
    (MEASUREMENTS / f"{path.stem}.manifest.json.sig").write_text(signature.read_text())
    record["manifest"] = {"path": f"{path.stem}.manifest.json", "signature": signature.read_text()}
    return write_record(MEASUREMENTS, f"p22-{name}", record)
