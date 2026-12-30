"""Where P22 keeps what is committed and what is not. Other prototypes' state is read and never written."""

from __future__ import annotations

from pathlib import Path

from p10 import state as p10_state_module
from p10.state import factory_state, printable, refuse_provider_key  # noqa: F401 - one place to import them from

ROOT = p10_state_module.ROOT  # factory-prototypes/
PROTOTYPE = "p22-spec-intake"
PROTOTYPE_DIR = ROOT / "prototypes" / PROTOTYPE
SRC = PROTOTYPE_DIR / "src"
SCHEMAS = PROTOTYPE_DIR / "schemas"
IDEAS = PROTOTYPE_DIR / "ideas"
SPECS = PROTOTYPE_DIR / "specs"
MEASUREMENTS = ROOT / "docs" / "measurements" / PROTOTYPE
RUN = "p22"


def p22_state() -> Path:
    path = factory_state() / "p22"
    path.mkdir(parents=True, exist_ok=True)
    return path


def private() -> Path:
    """Held-out material (0203): only its hashes are in git."""
    return p22_state() / "private"
