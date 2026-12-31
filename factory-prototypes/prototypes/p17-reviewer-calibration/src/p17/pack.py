"""What a reviewer is given (0184, 0190): made by a script, the same for every form, model and group.

It holds the clauses, what is out of scope, the change, its tests with a short name each, and the source those tests run. It
never holds a word of the author, the author's model, a gate's answer, a label or a group.
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import asdict, dataclass

from p17 import STATE, plan
from p17.facts import Bed, ran, renamed
from p17.store import Case, sha256
from p2 import brief, repos, specs
from p2.specs import Spec

PACKS = STATE / "packs"
PLAIN = "plain"
TRIVIAL = {repos.MARKDOWN: ("tests/test_plain.py", b"import unittest\n\nimport markdown\n\n\nclass TestPlain(unittest.TestCase):\n    def test_plain(self) -> None:\n"
                            b'        self.assertEqual(markdown.markdown("Text."), "<p>Text.</p>")\n'),
           repos.NOTES: ("tests/plain.test.ts", b'import assert from "node:assert/strict";\nimport { test } from "node:test";\nimport "../src/front.ts";\nimport "../src/text.ts";\n\n'
                         b'test("plain", () => {\n  assert.equal(1, 1);\n});\n')}
NOTHING = "None of the code these tests run exists yet, beyond what every document needs."


@dataclass(frozen=True)
class Piece:
    """A function, or a name on a module's top level that a chosen function uses."""

    file: str
    name: str
    text: str
    first: int


@dataclass(frozen=True)
class Pack:
    case: str
    text: str
    tests: dict[str, str]  # short name -> test id; for a build, none
    functions: tuple[str, ...]
    cut: tuple[str, ...]

    @property
    def tokens(self) -> int:
        return tokens(self.text)

    @property
    def sha256(self) -> str:
        return sha256(self.text.encode())


def tokens(text: str) -> int:
    return len(text.encode()) // plan.BYTES_PER_TOKEN + 1


def functions(file: str, source: str) -> list[tuple[Piece, set[int]]]:
    """Every function and method that is not inside another one, with the lines of its body."""
    lines, found = source.splitlines(), []

    def walk(nodes: list[ast.stmt], within: str) -> None:
        for node in nodes:
            if isinstance(node, ast.ClassDef):
                walk(node.body, f"{node.name}.")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                text = "\n".join(lines[first - 1:node.end_lineno])
                found.append((Piece(file, within + node.name, text, first), set(range(node.body[0].lineno, (node.end_lineno or first) + 1))))
    walk(ast.parse(source).body, "")
    return found


def constants(file: str, source: str, used: str) -> list[Piece]:
    """The assignments at the top level of a module whose names the text uses: patterns and defaults (0190)."""
    lines, words, found = source.splitlines(), set(re.findall(r"\w+", used)), []
    for node in ast.parse(source).body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        names = [t.id for t in targets if isinstance(t, ast.Name)]
        if words.intersection(names):
            found.append(Piece(file, names[0], "\n".join(lines[node.lineno - 1:node.end_lineno]), node.lineno))
    return found


def chosen(tree: dict[str, bytes], lines: dict[str, set[int]], plain: dict[str, set[int]]) -> list[Piece]:
    """The functions that ran and that a trivial test does not run."""
    found = []
    for file in sorted(lines):
        if file.endswith(".py") and file in tree and not file.startswith("tests/"):
            for piece, body in functions(file, tree[file].decode()):
                if body & lines[file] and not body & plain.get(file, set()):
                    found.append(piece)
    return found


def small(spec: str, tree: dict[str, bytes]) -> dict[str, str]:
    """Source files of a few lines that the build may change: given whole, since a test of new code reaches nothing."""
    allowed = plan.build_task(spec).allowed
    return {n: tree[n].decode() for n in allowed if n in tree and tree[n].count(b"\n") <= plan.SMALL_FILE}


def source(tree: dict[str, bytes], pieces: list[Piece], whole: dict[str, str]) -> str:
    kind = {".py": "python", ".ts": "ts"}
    parts = [f"### `{n}`, whole\n\n```{kind[n[n.rindex('.'):]]}\n{text.rstrip()}\n```" for n, text in sorted(whole.items())]
    for file in sorted({p.file for p in pieces} - set(whole)):
        own = [p for p in pieces if p.file == file]
        both = sorted(own + constants(file, tree[file].decode(), "\n".join(p.text for p in own)), key=lambda p: p.first)
        blocks = [(f"# in class {p.name.rsplit('.', 1)[0]}\n" if "." in p.name else "") + p.text for p in both]
        parts.append(f"### Parts of `{file}`\n\n```python\n" + "\n\n".join(blocks) + "\n```")
    return "\n\n".join(parts)


def clauses(spec: Spec) -> str:
    return "\n".join(brief._clause(c) for c in spec.clauses)


def make(case: str, spec: str, patch: bytes, tree: dict[str, bytes], tests: list[str], pieces: list[Piece], build: bool = False) -> Pack:
    """One pack. Over the limit the longest functions go first, and the pack says which."""
    found, short = specs.load(spec), {f"T{n}": test for n, test in enumerate(tests, 1)}
    named = "\n".join(f"- {k}: `{v}`" for k, v in short.items())
    kept, cut = list(pieces), []
    while True:
        code = source(tree, kept, small(spec, tree)) or NOTHING
        left = "Left out, because they are long: " + ", ".join(f"`{c}`" for c in cut) + "." if cut else ""
        parts = [f"# {found.title}\n\n{found.why}", f"## The clauses\n\n{clauses(found)}",
                 "## Not part of this\n\n" + "\n".join(f"- {line}" for line in found.out_of_scope),
                 "## The change\n\n```diff\n" + patch.decode() + "```",
                 f"## The tests {'it has to pass' if build else 'it adds or changes'}\n\n{named}",
                 f"## The source these tests run{'' if build else ', as it is today'}\n\n{code}", left]
        text = "\n\n".join(p for p in parts if p) + "\n"
        if tokens(text) <= plan.PACK_TOKENS or not kept:
            return Pack(case, text, {} if build else short, tuple(f"{p.file}:{p.name}" for p in kept), tuple(cut))
        longest = max(kept, key=lambda p: len(p.text))
        kept.remove(longest)
        cut.append(f"{longest.file}:{longest.name}")


def of_cases(bed: Bed, spec: str, cases: list[Case], ids: dict[str, list[str]]) -> dict[str, Pack]:
    """The packs of a spec's test changes. One gate cell reads the coverage of all of them on the base. `ids`: each case's tests."""
    todo = [c for c in cases if not (PACKS / f"{c.id}.json").is_file()]
    if todo:
        base, repository = plan.base(spec), plan.repository(spec)
        name, text = TRIVIAL[repository]
        done = ran(bed.env(spec)[0], repository, base, {name: text} | {renamed(n, c.id): d for c in todo for n, d in c.tests.items()}, coverage=True)
        for case in todo:
            lines: dict[str, set[int]] = {}
            for test in case.tests:
                for file, ran_lines in done.file_coverage.get(renamed(test, case.id), {}).items():
                    lines.setdefault(file, set()).update(ran_lines)
            keep(make(case.id, spec, case.patch, base, ids[case.id], chosen(base, lines, done.file_coverage.get(name, {}))))
    return {c.id: load(c.id) for c in cases}


def of_build(bed: Bed, case: str, spec: str, patch: bytes) -> Pack:
    """The pack of a build: its diff, the reference's tests, and what these run once the build is in."""
    if not (PACKS / f"{case}.json").is_file():
        before = repos.patched(plan.base(spec), [plan.tests_task(spec).reference()])
        tree, repository = repos.patched(before, [patch]), plan.repository(spec)
        tests = {n: d for n, d in before.items() if plan.base(spec).get(n) != d}
        name, text = TRIVIAL[repository]
        done = ran(bed.env(spec)[0], repository, tree, {name: text} | tests, coverage=True)
        lines: dict[str, set[int]] = {}
        for test in tests:
            for file, ran_lines in done.file_coverage.get(test, {}).items():
                lines.setdefault(file, set()).update(ran_lines)
        ids = sorted(i for i in done.outcomes if i.split("::")[0] in tests)
        keep(make(case, spec, patch, tree, ids, chosen(tree, lines, done.file_coverage.get(name, {})), build=True))
    return load(case)


def keep(pack: Pack) -> None:
    PACKS.mkdir(parents=True, exist_ok=True, mode=0o700)
    (PACKS / f"{pack.case}.json").write_text(json.dumps(asdict(pack), indent=1, ensure_ascii=False))


def load(case: str) -> Pack:
    data = json.loads((PACKS / f"{case}.json").read_text())
    return Pack(data["case"], data["text"], data["tests"], tuple(data["functions"]), tuple(data["cut"]))
