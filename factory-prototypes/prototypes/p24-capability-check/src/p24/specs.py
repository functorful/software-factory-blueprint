"""P24's specs (0267): P2's format, the product glacier-backup, and one more field that says what a change may newly use.

A builder agent writes the code and the tests of a spec in one session (0263), so a spec has no plan of steps.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from p18 import canonical
from p24 import HOME, plan

SPECS = HOME / "specs"
SPEC_FILE = "spec.json"
SCHEMA = "factory.p24-spec/1"
NETWORK, PROCESS, FILES, DYNAMIC, CREDENTIALS = CAPABILITIES = ("network", "process", "files", "dynamic-code", "credentials")
SOURCE, TESTS, DOCS = GROUPS = ("source", "tests", "docs")
FIELDS = {"schema", "id", "title", "kind", "size", "repository", "why", "clauses", "out_of_scope", "risk", "ceiling_usd", "after", "paths",
          "capabilities"}
ENTRY = {"capability", "component", "clause"}
MIN_CLAUSES, MAX_CLAUSES = 2, 4  # P2 allows three; `ls-pager` got a fourth when the operator read it (the pager's terminal)


class SpecInvalid(ValueError):
    """A spec file that breaks the format."""


@dataclass(frozen=True)
class Entry:
    capability: str
    component: str  # a file of the product, or a folder (ending in `/`) that stands for everything below it
    clause: str

    def covers(self, capability: str, path: str) -> bool:
        """Is a row of the check with this capability in this file declared by the entry (0267 decision 3)?"""
        if capability != self.capability:
            return False
        return path == self.component or (self.component.endswith("/") and path.startswith(self.component))


@dataclass(frozen=True)
class Spec:
    id: str
    title: str
    why: str
    clauses: tuple[dict, ...]
    out_of_scope: tuple[str, ...]
    paths: dict[str, tuple[str, ...]]
    capabilities: tuple[Entry, ...]
    sha256: str  # of every field, the capabilities included: what the operator signs

    def allowed(self) -> tuple[str, ...]:
        return tuple(path for group in GROUPS for path in self.paths[group])

    def declares(self, capability: str, path: str) -> bool:
        return any(entry.covers(capability, path) for entry in self.capabilities)


def _plain(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return bool(path) and not path.startswith("/") and ".." not in parts and "." not in parts


def parse(data: bytes) -> Spec:
    raw = json.loads(data)
    if not isinstance(raw, dict) or set(raw) != FIELDS or raw["schema"] != SCHEMA:
        raise SpecInvalid(f"a spec has exactly the fields {sorted(FIELDS)} and the schema {SCHEMA}")
    name = raw["id"]
    if raw["repository"] != plan.PRODUCT:
        raise SpecInvalid(f"{name}: the repository is {plan.PRODUCT}")
    clauses = raw["clauses"]
    ids = [c["id"] for c in clauses]
    if not MIN_CLAUSES <= len(clauses) <= MAX_CLAUSES or ids != [f"C{n + 1}" for n in range(len(clauses))]:
        raise SpecInvalid(f"{name}: {MIN_CLAUSES} to {MAX_CLAUSES} clauses, numbered from C1")
    if any(not c["text"] or not c["examples"] for c in clauses):
        raise SpecInvalid(f"{name}: every clause has a sentence and an example")
    if set(raw["paths"]) != set(GROUPS) or not all(raw["paths"].values()) or not all(_plain(p) for g in GROUPS for p in raw["paths"][g]):
        raise SpecInvalid(f"{name}: plain paths for {sorted(GROUPS)}")
    entries = []
    for entry in raw["capabilities"]:
        if not isinstance(entry, dict) or set(entry) != ENTRY or entry["capability"] not in CAPABILITIES or entry["clause"] not in ids \
                or not _plain(entry["component"]):
            raise SpecInvalid(f"{name}: a capability entry names one of {CAPABILITIES}, a path of the product and a clause of the spec")
        entries.append(Entry(entry["capability"], entry["component"], entry["clause"]))
    return Spec(name, raw["title"], raw["why"], tuple(clauses), tuple(raw["out_of_scope"]), {g: tuple(raw["paths"][g]) for g in GROUPS},
                tuple(entries), canonical.sha256(canonical.encode(raw)))


def load(name: str) -> Spec:
    spec = parse((SPECS / name / SPEC_FILE).read_bytes())
    if spec.id != name:
        raise SpecInvalid(f"{name}: the file is for {spec.id}")
    return spec


def load_all() -> list[Spec]:
    return [load(name) for name in plan.SPECS]


def in_words(entry: Entry) -> str:
    """One entry as the approval page shows it beside its clause (0267 decision 4)."""
    what = {NETWORK: "open network connections", PROCESS: "start other programs", FILES: "read or write files",
            DYNAMIC: "load or run code chosen at run time", CREDENTIALS: "read the environment or stored credentials"}[entry.capability]
    return f"{entry.component} may newly {what} (for {entry.clause})"
