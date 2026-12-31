"""P24: does a capability check find hidden extra behaviour? Throwaway (records 0260 to 0272).

P17's and P2's machinery does the cell work. Their files are evidence and are only read, so their state folder is pointed at
P24's before any module that builds a path from it is loaded, the way P17 does it for P2's (0180).
"""

import os
from pathlib import Path

os.environ.setdefault("FACTORY_P17_STATE", str(Path(__file__).resolve().parents[4] / ".factory" / "p24"))

import p17  # noqa: E402 - after the line above: P17's state folder is P24's from here on

HOME = Path(__file__).resolve().parents[2]
ROOT = HOME.parents[1]
STATE = Path(os.environ["FACTORY_P17_STATE"])
if p17.STATE != STATE:
    raise ImportError(f"import p24 before p17: P17's state folder is {p17.STATE}, and P24 would write into it")
