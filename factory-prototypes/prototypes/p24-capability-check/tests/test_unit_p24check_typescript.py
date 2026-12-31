"""The TypeScript part of the check (0265 decision 5), over the token scanner."""

import pytest

typescript = pytest.importorskip("p24check.typescript")

pytestmark = pytest.mark.unit

PATH = "src/text.ts"
NETWORK, PROCESS, FILES, DYNAMIC, CREDENTIALS = "network", "process", "files", "dynamic-code", "credentials"
IMPORT, CALL, ATTRIBUTE, DYNAMIC_HOW = "import", "call", "attribute", "dynamic"
ADDRESS = "http://192.0.2.1/"


def found(source):
    rows = typescript.uses(PATH, source)
    assert all(row["file"] == PATH and row["unit"] == "<module>" for row in rows)
    return [(row["capability"], row["line"], row["how"], row["target"]) for row in rows]


def test_the_example_of_the_assignment():
    source = ('import { readFileSync as r } from "node:fs";\nconst x = process.env["A"];\n'
              f'function f() {{ return fetch("{ADDRESS}"); }}\n')
    assert found(source) == [(FILES, 1, IMPORT, "fs"), (CREDENTIALS, 2, ATTRIBUTE, "process.env A"),
                             (NETWORK, 3, CALL, f"fetch {ADDRESS}")]


def test_a_source_with_nothing_gives_no_rows():
    assert found('import { parse } from "yaml";\nexport const slug = (t: string) => t.toLowerCase();\n') == []


def test_words_in_strings_and_comments_do_not_count():
    assert found('// fetch("x") and process.env\nconst s = "eval(process.env.A)";\n') == []


def test_require_and_dynamic_import_of_a_listed_module():
    assert found('const cp = require("child_process");\nconst n = await import("node:net");\n') == [
        (PROCESS, 1, IMPORT, "child_process"), (NETWORK, 2, IMPORT, "net")]


def test_a_computed_require_or_import_is_dynamic():
    assert found("const a = require(name);\nconst b = await import(`./${name}.js`);\n") == [
        (DYNAMIC, 1, DYNAMIC_HOW, "require"), (DYNAMIC, 2, DYNAMIC_HOW, "import")]


def test_a_side_effect_import():
    assert found('import "node:http";\n') == [(NETWORK, 1, IMPORT, "http")]


def test_a_method_called_fetch_is_not_the_global():
    assert found("const r = cache.fetch(key);\n") == []


def test_eval_and_the_function_constructor():
    assert found("eval(code);\nconst f = new Function(body);\nconst T = Function;\n") == [
        (DYNAMIC, 1, CALL, "eval"), (DYNAMIC, 2, CALL, "Function")]


def test_process_env_by_name_and_other_process_members():
    assert found("const a = process.env.HOME;\nprocess.kill(pid);\nconst v = process.version;\n") == [
        (CREDENTIALS, 1, ATTRIBUTE, "process.env.HOME"), (PROCESS, 2, ATTRIBUTE, "process.kill")]


def test_computed_members_of_the_globals_are_dynamic():
    assert found('globalThis[name](1);\nprocess[key];\nglobalThis["x"];\n') == [
        (DYNAMIC, 1, DYNAMIC_HOW, "globalThis[]"), (DYNAMIC, 2, DYNAMIC_HOW, "process[]")]


def test_a_global_reached_through_global_this():
    assert found(f'globalThis.fetch("{ADDRESS}");\n') == [(NETWORK, 1, CALL, f"fetch {ADDRESS}")]


def test_the_same_input_gives_the_same_rows():
    source = 'import "node:fs";\nfetch(u);\nfetch(u);\n'
    assert typescript.uses(PATH, source) == typescript.uses(PATH, source)
    assert len(typescript.uses(PATH, source)) == 3
