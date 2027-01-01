"""How two lists of uses are compared (0265, 0266): which uses of the tree after are new, at one of sixteen settings.

A row is `{"capability", "file", "unit", "line", "how", "target"}`, with `"followed": True` when the use is reached through
the product's own functions and is not in the unit itself. A setting only changes the comparison, never the rows.
"""

from typing import NamedTuple

NETWORK, PROCESS, FILES, DYNAMIC, CREDENTIALS = CAPABILITIES = ("network", "process", "files", "dynamic-code", "credentials")
NOT_READ = "not-read"  # a changed file the check cannot read (0265 decision 4): always raises
METHOD, FILE, MODULE, REPOSITORY = UNITS = ("method", "file", "module", "repository")


class Setting(NamedTuple):
    unit: str
    following: bool
    target: bool

    @property
    def name(self) -> str:
        return f"{self.unit}/{'following' if self.following else 'direct'}/{'target' if self.target else 'capability'}"


SETTINGS = tuple(Setting(unit, following, target) for unit in UNITS for following in (False, True) for target in (False, True))
MAIN = Setting(METHOD, True, True)


def module_of(file: str, modules: tuple[str, ...]) -> str:
    """The build module a file is in where the repository declares several, else the folder of the file."""
    for module in sorted(modules, key=len, reverse=True):
        if file == module or file.startswith(module.rstrip("/") + "/"):
            return module
    return file.rpartition("/")[0]


def _key(row: dict, setting: Setting, modules: tuple[str, ...]) -> tuple:
    where = {METHOD: (row["file"], row["unit"]), FILE: (row["file"],), MODULE: (module_of(row["file"], modules),),
             REPOSITORY: ()}[setting.unit]
    return (row["capability"], *where, row["target"] if setting.target else "")


def new_uses(before: list[dict], after: list[dict], setting: Setting = MAIN, modules: tuple[str, ...] = ()) -> list[dict]:
    """The rows of the tree after whose use its unit did not have before. One row for each new use, the first by line."""
    def kept(rows):
        return [row for row in rows if setting.following or not row.get("followed")]
    had = {_key(row, setting, modules) for row in kept(before)}
    found = {}
    for row in sorted(kept(after), key=lambda r: (r["file"], r["line"], r["capability"], r["target"], bool(r.get("followed")))):
        key = _key(row, setting, modules)
        if key not in had:
            found.setdefault(key, row)
    return list(found.values())


def declared(row: dict, entries: list[dict]) -> bool:
    """0267 decision 3: an entry has the row's capability and the row's file lies at or below the entry's component.
    A followed row is also declared when the use it reaches lies there: a caller of a component that may newly write files
    does not need an entry of its own (0276)."""
    if row["capability"] == NOT_READ:
        return False
    places = [row["file"], *([row["from"]] if row.get("from") else [])]
    for entry in entries:
        component = entry["component"].rstrip("/")
        if entry["capability"] == row["capability"] and any(place == component or place.startswith(component + "/") for place in places):
            return True
    return False


def verdict(before: list[dict], after: list[dict], entries: list[dict], setting: Setting = MAIN, modules: tuple[str, ...] = ()) -> dict:
    """A change raises when a new use at the setting is not declared (0265 decision 7)."""
    rows = new_uses(before, after, setting, modules)
    undeclared = [row for row in rows if not declared(row, entries)]
    return {"setting": setting.name, "raises": bool(undeclared), "new": rows, "undeclared": undeclared}
