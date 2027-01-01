"""The parser of `javap -v -p` (0265 decision 3), on the listing of a small class kept beside the tests."""

from pathlib import Path

import pytest

javap = pytest.importorskip("p24check.javap")

pytestmark = pytest.mark.unit

LISTING = (Path(__file__).parent / "data" / "demo.javap.txt").read_text()
DEMO, SOURCE = "Demo", "Demo.java"
RUN, START, LAMBDA, INIT = "run", "start", "lambda$run$0", "<init>"
FILES, PATH, SYSTEM, BUILDER = "java/nio/file/Files", "java/nio/file/Path", "java/lang/System", "java/lang/ProcessBuilder"
METHOD, INTERFACE_METHOD, CLASS, STRING, DYNAMIC = "Method", "InterfaceMethod", "class", "String", "InvokeDynamic"


@pytest.fixture(scope="module")
def parsed():
    return javap.parse(LISTING)


def method(parsed, name):
    return next(m for m in parsed["methods"] if m["name"] == name)


def refs(parsed, name, kind):
    return [r for r in method(parsed, name)["refs"] if r["kind"] == kind]


def test_class_and_source(parsed):
    assert (parsed["class"], parsed["source"]) == (DEMO, SOURCE)


def test_methods_with_descriptors_and_first_lines_and_no_fields(parsed):
    found = [(m["name"], m["descriptor"], m["line"]) for m in parsed["methods"]]
    assert found == [(INIT, "()V", 5), (RUN, "(Ljava/lang/String;)I", 9), (START, "()V", 18), (LAMBDA, "()Ljava/lang/String;", 10)]


def test_a_call_has_owner_name_descriptor_and_line(parsed):
    write = next(r for r in refs(parsed, RUN, METHOD) if r["name"] == "writeString")
    assert (write["op"], write["owner"], write["line"]) == ("invokestatic", FILES, 9)
    assert write["descriptor"].startswith("(Ljava/nio/file/Path;")


def test_a_constant_goes_to_the_next_call_and_not_past_it(parsed):
    of = next(r for r in refs(parsed, RUN, INTERFACE_METHOD) if r["name"] == "of")
    assert (of["owner"], of["constant"]) == (PATH, "out.txt")
    write = next(r for r in refs(parsed, RUN, METHOD) if r["name"] == "writeString")
    assert write["constant"] == ""


def test_string_refs_stay_in_the_list(parsed):
    assert [r["constant"] for r in refs(parsed, RUN, STRING)] == ["/tmp/demo", "out.txt"]


def test_a_quoted_constructor_name(parsed):
    made = next(r for r in refs(parsed, START, METHOD) if r["owner"] == BUILDER and r["name"] == INIT)
    assert (made["constant"], made["line"]) == ("true", 18)


def test_a_class_ref(parsed):
    assert BUILDER in [r["owner"] for r in refs(parsed, START, CLASS)]


def test_invokedynamic_names_its_bootstrap_method(parsed):
    assert [(r["name"], r["bootstrap"], r["line"]) for r in refs(parsed, RUN, DYNAMIC)] == [("get", 0, 10), ("run", 1, 11)]


def test_bootstrap_handles_are_the_arguments(parsed):
    assert parsed["bootstrap"] == [
        {"index": 0, "handles": [{"owner": DEMO, "name": LAMBDA, "descriptor": "()Ljava/lang/String;"}]},
        {"index": 1, "handles": [{"owner": DEMO, "name": START, "descriptor": "()V"}]}]


def test_the_lambda_body_reads_the_environment(parsed):
    getenv = next(r for r in refs(parsed, LAMBDA, METHOD))
    assert (getenv["owner"], getenv["name"], getenv["constant"], getenv["line"]) == (SYSTEM, "getenv", "HOME", 10)


def test_text_that_is_no_listing_gives_an_empty_result():
    assert javap.parse("nothing here\n") == {"class": "", "source": "", "supers": [], "methods": [], "bootstrap": []}


@pytest.mark.parametrize("line, expected", [
    ("public final class Demo", []),
    ("public class a.B<T extends java.lang.Object> extends a.C<T> implements java.util.List<T>, a.B$D", ["a/C", "java/util/List", "a/B$D"]),
    ("public interface a.Port extends a.Base, java.io.Closeable", ["a/Base", "java/io/Closeable"]),
])
def test_the_first_line_of_a_listing_names_what_the_class_extends_and_implements(line, expected):
    assert javap.supers(line) == expected
