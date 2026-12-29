"""A validator for the part of JSON Schema that the intake schemas use, on the standard library (records 0003, 0201).

A schema with any other keyword is refused, so a later schema cannot lose a rule here without anybody noticing.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache

from p22.state import SCHEMAS

NOTES = frozenset({"$schema", "title", "description"})
KEYWORDS = NOTES | {"type", "properties", "required", "additionalProperties", "items", "minItems", "maxItems", "uniqueItems",
                    "enum", "const", "pattern", "minLength", "maxLength", "minimum", "allOf", "not", "if", "then", "else"}
TYPES = {"object": dict, "array": list, "string": str, "integer": int, "boolean": bool}
SPEC, PLAN = "spec.schema.json", "plan.schema.json"


class UnknownKeyword(ValueError):
    """The schema uses something this validator does not check."""


@lru_cache
def load(name: str) -> dict:
    schema = json.loads((SCHEMAS / name).read_text())
    _known(schema)
    return schema


def _known(schema: dict) -> None:
    unknown = set(schema) - KEYWORDS
    if unknown or schema.get("additionalProperties", False) is not False:
        raise UnknownKeyword(f"not checked here: {sorted(unknown) or 'additionalProperties'}")
    for child in [*schema.get("properties", {}).values(), *schema.get("allOf", []),
                  *(schema[k] for k in ("items", "not", "if", "then", "else") if k in schema)]:
        _known(child)


def _is(value: object, name: str) -> bool:
    return isinstance(value, TYPES[name]) and not (name == "integer" and isinstance(value, bool))


def errors(value: object, schema: dict, where: str = "$") -> list[str]:
    """What is wrong with `value`, one line each with its place; empty when it is valid."""
    if "type" in schema and not _is(value, schema["type"]):
        return [f"{where}: not a value of type {schema['type']}"]
    found = []
    if "const" in schema and value != schema["const"]:
        found.append(f"{where}: must be {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        found.append(f"{where}: must be one of {', '.join(map(str, schema['enum']))}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            found.append(f"{where}: is empty")
        if len(value) > schema.get("maxLength", len(value)):
            found.append(f"{where}: has {len(value)} characters, at most {schema['maxLength']}")
        if "pattern" in schema and not re.search(schema["pattern"].removesuffix("$") + (r"\Z" if schema["pattern"].endswith("$") else ""), value):
            found.append(f"{where}: does not have the form {schema['pattern']}")
    if _is(value, "integer") and value < schema.get("minimum", value):
        found.append(f"{where}: is below {schema['minimum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            found.append(f"{where}: has {len(value)} items, at least {schema['minItems']}")
        if len(value) > schema.get("maxItems", len(value)):
            found.append(f"{where}: has {len(value)} items, at most {schema['maxItems']}")
        if schema.get("uniqueItems") and len({json.dumps(v, sort_keys=True) for v in value}) < len(value):
            found.append(f"{where}: has the same item twice")
        for index, item in enumerate(value):
            found += errors(item, schema.get("items", {}), f"{where}[{index}]")
    if isinstance(value, dict):
        found += [f"{where}: {name} is missing" for name in schema.get("required", []) if name not in value]
        known = schema.get("properties", {})
        if schema.get("additionalProperties", True) is False:
            found += [f"{where}: {name} is not a field" for name in value if name not in known]
        for name, item in value.items():
            if name in known:
                found += errors(item, known[name], f"{where}.{name}")
    if "not" in schema and not errors(value, schema["not"]):
        found.append(f"{where}: has {' and '.join(schema['not'].get('required', ['something']))}, which it may not have here")
    if "if" in schema:
        branch = schema.get("else" if errors(value, schema["if"]) else "then", {})
        found += errors(value, branch, where)
    for part in schema.get("allOf", []):
        found += errors(value, part, where)
    return found
