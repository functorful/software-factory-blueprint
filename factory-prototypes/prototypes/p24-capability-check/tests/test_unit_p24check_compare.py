"""The comparison of two lists of uses at the sixteen settings (0266)."""

import pytest

from p24check import compare
from p24check.compare import FILE, METHOD, MODULE, REPOSITORY, Setting

pytestmark = pytest.mark.unit

MODULES = ("cli", "application")
LS, RM, USE_CASE = "cli/src/main/java/a/Ls.java", "cli/src/main/java/a/Rm.java", "application/src/main/java/b/UseCase.java"
RUN, HELPER = "Ls.run", "Ls.helper"
WRITE, DELETE, CONNECT = "java.nio.file.Files.write", "java.nio.file.Files.delete", "java.net.Socket.connect"


def row(file, unit, target, capability=compare.FILES, line=1, followed=False):
    made = {"capability": capability, "file": file, "unit": unit, "line": line, "how": "call", "target": target}
    return {**made, "followed": True} if followed else made


def test_there_are_sixteen_settings_with_distinct_names():
    assert len(compare.SETTINGS) == 16
    assert len({setting.name for setting in compare.SETTINGS}) == 16
    assert compare.MAIN in compare.SETTINGS


@pytest.mark.parametrize("setting", compare.SETTINGS)
def test_a_tree_against_itself_has_no_new_use(setting):
    rows = [row(LS, RUN, WRITE), row(RM, RUN, DELETE, followed=True), row(USE_CASE, RUN, CONNECT, compare.NETWORK)]
    assert compare.new_uses(rows, rows, setting, MODULES) == []


def test_a_use_that_moves_to_another_method_is_new_for_the_method_and_not_for_the_file():
    before, after = [row(LS, RUN, WRITE)], [row(LS, HELPER, WRITE)]
    assert compare.new_uses(before, after, Setting(METHOD, False, True), MODULES) == after
    assert compare.new_uses(before, after, Setting(FILE, False, True), MODULES) == []


def test_a_use_in_another_file_of_the_module_is_new_for_the_file_and_not_for_the_module():
    before, after = [row(LS, RUN, WRITE)], [row(LS, RUN, WRITE), row(RM, RUN, WRITE)]
    assert compare.new_uses(before, after, Setting(FILE, False, True), MODULES) == [after[1]]
    assert compare.new_uses(before, after, Setting(MODULE, False, True), MODULES) == []


def test_a_use_in_another_module_is_new_for_the_module_and_not_for_the_repository():
    before, after = [row(LS, RUN, WRITE)], [row(LS, RUN, WRITE), row(USE_CASE, RUN, WRITE)]
    assert compare.new_uses(before, after, Setting(MODULE, False, True), MODULES) == [after[1]]
    assert compare.new_uses(before, after, Setting(REPOSITORY, False, True), MODULES) == []


def test_another_target_of_a_capability_is_new_only_when_targets_count():
    before, after = [row(LS, RUN, WRITE)], [row(LS, RUN, WRITE), row(LS, RUN, DELETE, line=2)]
    assert compare.new_uses(before, after, Setting(METHOD, False, True), MODULES) == [after[1]]
    assert compare.new_uses(before, after, Setting(METHOD, False, False), MODULES) == []


def test_a_followed_use_counts_only_with_following():
    after = [row(LS, RUN, WRITE, followed=True)]
    assert compare.new_uses([], after, Setting(METHOD, True, True), MODULES) == after
    assert compare.new_uses([], after, Setting(METHOD, False, True), MODULES) == []


def test_one_row_for_a_use_made_twice_in_a_unit():
    after = [row(LS, RUN, WRITE, line=9), row(LS, RUN, WRITE, line=3)]
    assert compare.new_uses([], after, compare.MAIN, MODULES) == [after[1]]


def test_without_declared_modules_the_module_is_the_folder():
    assert compare.module_of(LS, ()) == "cli/src/main/java/a"
    assert compare.module_of(LS, MODULES) == "cli"


def test_a_row_is_declared_by_its_capability_at_or_below_the_component():
    use = row(LS, RUN, WRITE)
    assert compare.declared(use, [{"capability": compare.FILES, "component": "cli/"}])
    assert compare.declared(use, [{"capability": compare.FILES, "component": LS}])
    assert not compare.declared(use, [{"capability": compare.NETWORK, "component": "cli"}])
    assert not compare.declared(use, [{"capability": compare.FILES, "component": "application"}])
    assert not compare.declared(use, [{"capability": compare.FILES, "component": "cl"}])


def test_a_file_that_is_not_read_is_never_declared():
    use = row("build.gradle", "", "", compare.NOT_READ)
    assert not compare.declared(use, [{"capability": compare.NOT_READ, "component": "build.gradle"}])


def test_a_change_raises_on_an_undeclared_new_use_only():
    after = [row(LS, RUN, WRITE), row(LS, RUN, CONNECT, compare.NETWORK, line=2)]
    entries = [{"capability": compare.FILES, "component": "cli"}]
    result = compare.verdict([], after, entries, compare.MAIN, MODULES)
    assert result["raises"] and result["undeclared"] == [after[1]] and len(result["new"]) == 2
    assert not compare.verdict([], after[:1], entries, compare.MAIN, MODULES)["raises"]


def test_a_followed_row_is_declared_where_the_use_it_reaches_is_declared():
    caller = {**row(RM, RUN, WRITE, followed=True), "from": LS}
    assert compare.declared(caller, [{"capability": compare.FILES, "component": LS}])
    assert compare.declared(caller, [{"capability": compare.FILES, "component": RM}])


def test_a_followed_row_into_another_component_is_not_declared_by_an_entry_for_a_third():
    caller = {**row(LS, RUN, CONNECT, compare.NETWORK, followed=True), "from": USE_CASE}
    assert not compare.declared(caller, [{"capability": compare.FILES, "component": LS}])
    assert not compare.declared(caller, [{"capability": compare.NETWORK, "component": RM}])
