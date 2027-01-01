"""The Python part of the check (0265 decision 5): where a source uses one of the five capabilities."""

import pytest

python = pytest.importorskip("p24check.python")

pytestmark = pytest.mark.unit

PATH = "pkg/mod.py"
MODULE = "<module>"
NETWORK, PROCESS, FILES, DYNAMIC, CREDENTIALS = "network", "process", "files", "dynamic-code", "credentials"
IMPORT, CALL, ATTRIBUTE, DYNAMIC_HOW = "import", "call", "attribute", "dynamic"
ADDRESS = "http://192.0.2.1/"


def found(source):
    return [(row["capability"], row["unit"], row["line"], row["how"], row["target"]) for row in python.uses(PATH, source)]


def test_a_source_with_nothing_gives_no_rows():
    assert python.uses(PATH, "import os\nimport re\n\ndef f(x):\n    return re.sub('a', 'b', x) + os.sep\n") == []


def test_a_row_names_the_file():
    assert {row["file"] for row in python.uses(PATH, "import socket\n")} == {PATH}


def test_an_import_of_a_listed_module_is_a_row():
    assert found("import socket\n") == [(NETWORK, MODULE, 1, IMPORT, "socket")]


def test_a_call_through_an_alias_resolves_to_the_full_name():
    rows = found("import subprocess as sp\n\ndef go():\n    sp.run(['true'])\n")
    assert (PROCESS, "go", 4, CALL, "subprocess.run") in rows


def test_from_import_with_alias_resolves():
    rows = found("from os import environ as e\n\nclass A:\n    def m(self):\n        return e['X']\n")
    assert (CREDENTIALS, MODULE, 1, IMPORT, "os.environ") in rows
    assert (CREDENTIALS, "A.m", 5, ATTRIBUTE, "os.environ") in rows


def test_plain_import_os_is_no_row_but_os_system_is():
    assert found("import os\n\ndef f():\n    os.system('true')\n") == [(PROCESS, "f", 4, CALL, "os.system true")]


def test_a_dotted_import_resolves_by_its_dotted_name():
    rows = found(f"import urllib.request\n\ndef f():\n    return urllib.request.urlopen('{ADDRESS}')\n")
    assert (NETWORK, "f", 4, CALL, f"urllib.request.urlopen {ADDRESS}") in rows


def test_the_longest_chain_is_reported_once():
    rows = found("import os\nx = os.environ.get('A')\n")
    assert [r for r in rows if r[2] == 2] == [(CREDENTIALS, MODULE, 2, CALL, "os.environ.get A")]


def test_builtin_open_is_files_with_its_first_string():
    assert found("def f():\n    return open('/tmp/x').read()\n") == [(FILES, "f", 2, CALL, "open /tmp/x")]


def test_an_import_inside_a_function_belongs_to_the_function():
    assert (PROCESS, "outer.inner", 3, IMPORT, "subprocess") in found("def outer():\n    def inner():\n        import subprocess\n")


def test_a_parameter_shadows_a_module():
    assert [r for r in found("import socket\n\ndef f(socket):\n    return socket.connect()\n") if r[2] == 4] == []


def test_a_simple_alias_binds_the_name():
    rows = found("import subprocess\nrun = subprocess.run\n\ndef f():\n    run(['true'])\n")
    assert (PROCESS, "f", 5, CALL, "subprocess.run") in rows


def test_eval_and_exec_are_dynamic():
    rows = found("def f(s):\n    eval(s)\n    exec(s)\n")
    assert {(r[0], r[2]) for r in rows} == {(DYNAMIC, 2), (DYNAMIC, 3)}


def test_getattr_on_a_module_with_a_computed_name_is_dynamic():
    rows = found("import os\n\ndef f(name):\n    return getattr(os, name)('true')\n")
    assert [(r[0], r[3]) for r in rows if r[2] == 4] == [(DYNAMIC, DYNAMIC_HOW)]


def test_getattr_on_a_module_with_a_constant_resolves():
    rows = found("import os\n\ndef f():\n    return getattr(os, 'system')('true')\n")
    assert [(r[0], r[4].split()[0]) for r in rows if r[2] == 4] == [(PROCESS, "os.system")]


def test_importlib_is_dynamic():
    assert (DYNAMIC, MODULE, 1, IMPORT, "importlib") in found("import importlib\nm = importlib.import_module('a' + 'b')\n")


def test_a_lambda_belongs_to_the_function_that_holds_it():
    rows = found("import os\n\ndef f():\n    return (lambda: os.getenv('A'))()\n")
    assert rows == [(CREDENTIALS, "f", 4, CALL, "os.getenv A")]


def test_a_source_that_does_not_parse_gives_one_dynamic_row():
    assert found("def f(:\n") == [(DYNAMIC, MODULE, 0, DYNAMIC_HOW, "unparsable")]


def test_rows_are_sorted_without_duplicates_and_the_same_each_time():
    source = "import os, socket\n\ndef f():\n    os.getenv('A'); os.getenv('A')\n    socket.socket()\n"
    rows = python.uses(PATH, source)
    keys = [(r["line"], r["capability"], r["target"]) for r in rows]
    assert keys == sorted(keys) and len(set(keys)) == len(keys)
    assert python.uses(PATH, source) == rows
