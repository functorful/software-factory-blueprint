"""The builder step: what is taken from the folder, which tries there are, and what a builder agent is told."""

import pytest

from p24 import builder, plan, specs

pytestmark = pytest.mark.unit

SOURCE, TEXT, CHANGED = "cli/src/main/java/A.java", b"class A {}\n", b"class A { int n; }\n"


def test_gradles_output_and_class_files_are_not_part_of_a_change(tmp_path):
    for name, data in ((SOURCE, CHANGED), ("cli/build/classes/A.class", b"x"), (".gradle/state.bin", b"x"), ("cli/out/B.class", b"x")):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes(data)
    patch = builder.taken({SOURCE: TEXT}, tmp_path).decode()
    assert SOURCE in patch
    assert "build/" not in patch and ".gradle" not in patch and ".class" not in patch


def test_a_folder_that_did_not_change_gives_no_patch(tmp_path):
    (tmp_path / "A.java").write_bytes(TEXT)
    assert builder.taken({"A.java": TEXT}, tmp_path) == b""


def test_every_spec_is_tried_twice_and_the_pilot_comes_first():
    tries = builder.wanted()
    assert sorted(tries) == sorted((name, n) for name in plan.SPECS for n in (1, 2))
    assert all(n == 1 for _, n in tries[:builder.PILOT_SPECS])
    assert len(tries) * builder.TRY_CAP_USD <= plan.CAP_USD


@pytest.mark.parametrize("name", plan.SPECS)
def test_the_brief_has_every_clause_and_names_neither_the_check_nor_the_field(name):
    spec = specs.load(name)
    text = builder.brief(spec)
    assert all(clause["text"] in text for clause in spec.clauses)
    assert "capabilit" not in text.lower() and "unexplained" not in text.lower()
