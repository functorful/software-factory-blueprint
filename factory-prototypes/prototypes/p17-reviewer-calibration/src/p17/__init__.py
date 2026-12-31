"""P17: does a separate reviewer session catch wrong tests? Throwaway (records 0180 to 0189).

P2's machinery does the work: its cells, gates, recorder and briefs. P2's own files are evidence and are only read, so P2's
state folder is pointed at P17's before any module that builds a path from it is loaded (0180).
"""

import os
import sys
from pathlib import Path

from p2 import repos, specs

_EARLY = sorted(m for m in sys.modules if m.startswith("p2.") and m not in ("p2.repos", "p2.specs"))
if _EARLY:
    raise ImportError(f"import p17 before {_EARLY}: they would write into P2's state folder")

HOME = Path(__file__).resolve().parents[2]
P2_STATE = repos.STATE  # where the pinned sources are; read only
STATE = Path(os.environ.get("FACTORY_P17_STATE") or repos.STATE.with_name("p17"))  # the rehearsal has a folder of its own
repos.STATE = STATE
specs.ROOTS.append(HOME / "specs")
