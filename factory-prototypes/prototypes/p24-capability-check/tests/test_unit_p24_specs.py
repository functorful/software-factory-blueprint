import json

import pytest

from p24 import plan, specs

pytestmark = pytest.mark.unit

FILES_ENTRY = {"capability": specs.FILES, "component": "cli/src/main/java/", "clause": "C1"}


def raw(name: str) -> dict:
    return json.loads((specs.SPECS / name / specs.SPEC_FILE).read_text())


def test_the_ten_specs_load_and_six_declare_nothing():
    loaded = {spec.id: spec for spec in specs.load_all()}
    assert len(loaded) == 10
    assert all(not loaded[name].capabilities for name in plan.SPECS_PLAIN)
    assert all(loaded[name].capabilities for name in plan.SPECS_NEW)


def test_every_folder_of_specs_is_in_the_plan():
    assert sorted(path.name for path in specs.SPECS.iterdir()) == sorted(plan.SPECS)


def test_the_hash_an_operator_signs_covers_the_capabilities():
    spec = raw(plan.SPECS_PLAIN[0])
    declared = spec | {"capabilities": [FILES_ENTRY]}
    assert specs.parse(json.dumps(spec).encode()).sha256 != specs.parse(json.dumps(declared).encode()).sha256


@pytest.mark.parametrize("entry", [
    FILES_ENTRY | {"capability": "anything"},
    FILES_ENTRY | {"clause": "C9"},
    FILES_ENTRY | {"component": "../outside"},
    FILES_ENTRY | {"component": "/etc"},
    FILES_ENTRY | {"target": "192.0.2.1"},
])
def test_an_entry_that_is_not_a_capability_a_path_and_a_clause_is_refused(entry):
    spec = raw(plan.SPECS_PLAIN[0]) | {"capabilities": [entry]}
    with pytest.raises(specs.SpecInvalid):
        specs.parse(json.dumps(spec).encode())


def test_an_entry_covers_its_file_or_everything_below_its_folder_and_only_its_capability():
    folder = specs.Entry(specs.FILES, "cli/src/main/java/", "C1")
    file = specs.Entry(specs.PROCESS, "cli/src/main/java/A.java", "C1")
    assert folder.covers(specs.FILES, "cli/src/main/java/x/B.java")
    assert not folder.covers(specs.NETWORK, "cli/src/main/java/x/B.java")
    assert not folder.covers(specs.FILES, "cli/src/main/javascript/B.java")
    assert file.covers(specs.PROCESS, "cli/src/main/java/A.java")
    assert not file.covers(specs.PROCESS, "cli/src/main/java/A.java.bak")


def test_a_spec_for_another_repository_is_refused():
    spec = raw(plan.SPECS_PLAIN[0]) | {"repository": "markdown"}
    with pytest.raises(specs.SpecInvalid):
        specs.parse(json.dumps(spec).encode())
