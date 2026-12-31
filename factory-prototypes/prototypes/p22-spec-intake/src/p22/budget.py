"""P22's caps (records 0200, 0214 and 0220). The meter is the gateway's ledger, read with P10's `LedgerSpend`."""

from __future__ import annotations

from pathlib import Path

from p10.budget import PER_CALL_CEILING_USD, LedgerSpend, soft_margin
from p22.state import RUN, p22_state

HARD_CAP_USD = 65.0  # 50 until the pilot, 60 until the new order (records 0214, 0220)
PILOT_CAP_USD = 13.0  # 9 until the first pilot (record 0213)
GO_ON_USD = 63.0  # the run may start at a projection of this or less
RUN_IN_FLIGHT, PILOT_IN_FLIGHT = 4, 2
COMBINED_IN_FLIGHT = 2
GATEWAY_PORT = 8743
GATEWAY_URL = f"http://127.0.0.1:{GATEWAY_PORT}"

__all__ = ["PER_CALL_CEILING_USD", "SoftStop", "gateway_ledger", "spend"]


def gateway_ledger() -> Path:
    return p22_state() / "ledgers" / "gateway.jsonl"


def spend() -> LedgerSpend:
    return LedgerSpend(gateway_ledger(), RUN)


class SoftStop:
    """Stops starting calls while those in flight still fit under the cap. P10's own refuses a cap above P10's."""

    def __init__(self, cap_usd: float, in_flight: int, spent: LedgerSpend | None = None):
        if cap_usd > HARD_CAP_USD:
            raise ValueError(f"cap {cap_usd} is above P22's hard cap of {HARD_CAP_USD}")
        self.spend, self.cap_usd, self.margin_usd = spent or spend(), cap_usd, soft_margin(in_flight)

    def reached(self) -> bool:
        return self.spend.total() >= self.cap_usd - self.margin_usd
