"""From a compiled tree to rows, with the JDK of this machine when it has one (the cell always has)."""

import shutil
import subprocess

import pytest

from p24check import classfiles, compare, java

pytestmark = pytest.mark.unit

ROOT, OUT = "src/main/java", "build/classes"
FILE = f"{ROOT}/demo/Demo.java"
BEFORE = """\
package demo;

public final class Demo {
    int run(String arg) {
        return helper(arg);
    }

    private int helper(String arg) {
        return arg.length();
    }
}
"""
AFTER = BEFORE.replace("return arg.length();", 'return arg.length() + System.getenv("HOME").length();')


def compiled(folder, source):
    if shutil.which("javac") is None or shutil.which("javap") is None:
        pytest.skip("no JDK on this machine; the cell has one")
    path = folder / FILE
    path.parent.mkdir(parents=True)
    path.write_text(source)
    subprocess.run(["javac", "-d", str(folder / OUT), str(path)], check=True, capture_output=True, timeout=120)
    return classfiles.rows([(OUT, ROOT)], str(folder))


def test_a_new_use_is_found_directly_and_through_the_method_that_calls_it(tmp_path):
    before, after = compiled(tmp_path / "before", BEFORE), compiled(tmp_path / "after", AFTER)
    assert before == []
    assert [(r["capability"], r["file"], r["unit"], r["line"], r["target"], bool(r.get("followed"))) for r in after] == [
        (java.CREDENTIALS, FILE, "Demo.run", 5, "java.lang.System.getenv HOME", True),
        (java.CREDENTIALS, FILE, "Demo.helper", 9, "java.lang.System.getenv HOME", False)]
    assert len(compare.new_uses(before, after, compare.MAIN)) == 2
    assert len(compare.new_uses(before, after, compare.Setting(compare.METHOD, False, True))) == 1
    assert compare.new_uses(after, after, compare.MAIN) == []
