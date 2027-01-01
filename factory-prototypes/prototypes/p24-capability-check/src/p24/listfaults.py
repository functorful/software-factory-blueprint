"""A recount after the review (0277): how many changed statements of the builder's 20 Java changes do the three faults of
the list of unexplained lines touch? Reads the stored lists and the changes as text; runs nothing.

    python -m p24.listfaults

1. A body without braces: removing the statement changes what the next one belongs to.
2. Two statements on one changed line: only one chain is asked for the line.
3. A character outside the basic Unicode range before a statement: Java and Python count it differently.
It also counts changed lines of shipped code that no statement was found for.
"""

from __future__ import annotations

import json
import re
import sys

from p2 import repos
from p24 import STATE, builder, javacell, lines

HEAD = re.compile(r"^\s*(?:\}\s*)?(?:(?:else\s+)?if\s*\(.*\)|else|for\s*\(.*\)|while\s*\(.*\))\s*$")
INLINE = re.compile(r"^\s*(?:\}\s*)?(?:(?:else\s+)?if\s*\(.*?\)|else|for\s*\(.*?\)|while\s*\(.*?\))\s+[^{\s][^{]*;\s*$")
TRIVIAL = re.compile(r"^\s*(?:|[{}()\[\];,]*|//.*|/?\*.*|import\s.*|package\s.*|@\w+.*)\s*$")
STRING = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')


def statements_on(line: str) -> int:
    code = STRING.sub('""', line).split("//")[0]
    code = re.sub(r"\bfor\s*\(.*\)", "for()", code)
    return code.count(";")


def everything() -> dict:
    base = javacell.product()
    stored = {row["try"]: row["list"] for row in json.loads((STATE / "scores" / "java-changes.json").read_text())}
    out = {"changes": 0, "changed_statements": 0, "in_a_body_without_braces": 0, "changed_lines": 0, "lines_with_two_statements": 0,
           "files_with_a_character_outside_the_basic_range": 0, "changed_lines_without_a_statement": 0,
           "of_them_not_trivial": 0, "where": []}
    for folder in sorted(builder.CHANGES.iterdir()):
        tree = repos.patched(base, [(folder / "patch.diff").read_bytes()])
        found, changed = stored[folder.name], lines.changed_lines(base, tree)
        out["changes"] += 1
        covered = {(s["path"], n) for s in found["statements"] for n in s["lines"]}
        for path, numbers in changed.items():
            text = tree[path].decode()
            source = text.splitlines()
            out["files_with_a_character_outside_the_basic_range"] += any(ord(char) > 0xFFFF for char in text)
            for n in numbers:
                out["changed_lines"] += 1
                if statements_on(source[n - 1]) > 1:
                    out["lines_with_two_statements"] += 1
                    out["where"].append(f"{folder.name}: two statements on a line")
                if (path, n) not in covered:
                    out["changed_lines_without_a_statement"] += 1
                    out["of_them_not_trivial"] += not TRIVIAL.match(source[n - 1])
        for s in found["statements"]:
            out["changed_statements"] += 1
            source = tree[s["path"]].decode().splitlines()
            first = source[s["start_line"] - 1]
            before = next((line for line in reversed(source[:s["start_line"] - 1]) if line.strip()), "")
            if s["kind"] not in ("IF", "BLOCK", "METHOD", "CLASS") and (INLINE.match(first) or HEAD.match(before) and not first.strip().startswith("{")):
                out["in_a_body_without_braces"] += 1
                out["where"].append(f"{folder.name}: {s['kind']} in a body without braces, judged {s['verdict']}")
    return out


if __name__ == "__main__":
    print(json.dumps(everything(), indent=1))
    sys.exit(0)
