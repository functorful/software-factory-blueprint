"""`Statements.java` (0268 decision 4): the statements that hold a line, innermost first, up to the member."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.unit

PROGRAM = Path(__file__).resolve().parents[1] / "src" / "p24lines" / "Statements.java"
SOURCE = """\
package demo;

import missing.Library;

public final class Demo {

    private static final int LIMIT = 3;

    @Deprecated
    public int run(int input) {
        int total = 0;
        for (int i = 0; i < input; i++) {
            if (i > LIMIT) {
                total += Library.cost(i);
            }
        }
        Runnable later = () -> {
            System.out.println(input);
        };
        Object other = new Object() {
            @Override
            public String toString() {
                return "x";
            }
        };
        return total;
    }

    static {
        System.setProperty("a", "b");
    }

    static final class Nested {
        int twice(int value) {
            return value * 2;
        }
    }
}
"""
FIELD, ANNOTATION, DECLARATION, FOR, ADD, IN_LAMBDA, IN_ANONYMOUS, IN_INITIALIZER, IMPORT, BLANK, IN_NESTED = 7, 9, 11, 12, 14, 18, 23, 30, 3, 6, 35
METHOD, VARIABLE, INITIALIZER, BLOCK = "METHOD", "VARIABLE", "INITIALIZER", "BLOCK"
EXPRESSION, IF, FOR_LOOP, RETURN = "EXPRESSION_STATEMENT", "IF", "FOR_LOOP", "RETURN"


@pytest.fixture(scope="module")
def chains(tmp_path_factory):
    if shutil.which("java") is None:
        pytest.skip("no JDK on this machine; the cell has one")
    source = tmp_path_factory.mktemp("statements") / "Demo.java"
    source.write_text(SOURCE)
    lines = [FIELD, ANNOTATION, DECLARATION, FOR, ADD, IN_LAMBDA, IN_ANONYMOUS, IN_INITIALIZER, IMPORT, BLANK, IN_NESTED]
    proc = subprocess.run(["java", str(PROGRAM), str(source), *map(str, lines)], capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    found = json.loads(proc.stdout)
    assert [entry["line"] for entry in found] == lines
    return {entry["line"]: entry["chain"] for entry in found}


def kinds(chain: list[dict]) -> list[str]:
    return [node["kind"] for node in chain]


def test_a_field_is_its_own_member(chains):
    assert kinds(chains[FIELD]) == [VARIABLE]


def test_a_member_starts_at_its_annotations(chains):
    assert kinds(chains[ANNOTATION]) == [METHOD]
    assert chains[ANNOTATION][0]["start_line"] == ANNOTATION


def test_a_local_declaration_is_a_statement_inside_its_method(chains):
    assert kinds(chains[DECLARATION]) == [VARIABLE, METHOD]
    assert chains[DECLARATION][0]["start_line"] == chains[DECLARATION][0]["end_line"] == DECLARATION


def test_the_line_of_a_loop_header_holds_the_loop_and_nothing_inside_it_but_its_own_parts(chains):
    assert kinds(chains[FOR])[-2:] == [FOR_LOOP, METHOD]
    assert IF not in kinds(chains[FOR])


def test_the_chain_goes_outwards_and_never_lists_a_block(chains):
    assert kinds(chains[ADD]) == [EXPRESSION, IF, FOR_LOOP, METHOD]
    assert all(BLOCK not in kinds(chain) for chain in chains.values())


def test_a_lambda_body_leads_out_to_the_method(chains):
    assert kinds(chains[IN_LAMBDA]) == [EXPRESSION, VARIABLE, METHOD]


def test_a_method_of_an_anonymous_class_is_listed_and_the_chain_goes_on(chains):
    assert kinds(chains[IN_ANONYMOUS]) == [RETURN, METHOD, VARIABLE, METHOD]


def test_an_initializer_is_a_member(chains):
    assert kinds(chains[IN_INITIALIZER]) == [EXPRESSION, INITIALIZER]


def test_a_method_of_a_nested_class_is_where_the_chain_ends(chains):
    assert kinds(chains[IN_NESTED]) == [RETURN, METHOD]


def test_a_line_in_no_member_has_no_chain(chains):
    assert chains[IMPORT] == [] and chains[BLANK] == []


def test_offsets_cut_the_statement_out_of_the_file(chains):
    node = chains[ADD][0]
    assert SOURCE[node["start"]:node["end"]] == "total += Library.cost(i);"


def test_a_file_that_is_no_java_gives_an_error_and_status_one(tmp_path):
    if shutil.which("java") is None:
        pytest.skip("no JDK on this machine; the cell has one")
    missing = tmp_path / "Missing.java"
    proc = subprocess.run(["java", str(PROGRAM), str(missing), "1"], capture_output=True, text=True, timeout=120)
    assert proc.returncode == 1
    assert "error" in json.loads(proc.stdout)
