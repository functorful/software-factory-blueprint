"""The Java part of the check: the table, the rows of a tree and the uses reached through the product's own methods."""

import pytest

from p24check import java

pytestmark = pytest.mark.unit

A, B, FILE_A, FILE_B = "pkg/A", "pkg/B", "src/main/java/pkg/A.java", "src/main/java/pkg/B.java"
VOID = "()V"
GETENV, WRITE = "java.lang.System.getenv", "java.nio.file.Files.writeString"


def ref(owner, name, kind="Method", line=1, constant="", **more):
    return {"op": "invoke", "kind": kind, "owner": owner, "name": name, "descriptor": VOID, "line": line, "constant": constant, **more}


def cls(name, file, methods, bootstrap=(), supers=()):
    return {"class": name, "source": file.rpartition("/")[2], "file": file, "bootstrap": list(bootstrap), "supers": list(supers),
            "methods": [{"name": method, "descriptor": VOID, "line": 1, "refs": refs} for method, refs in methods.items()]}


def found(rows, followed=False):
    return [(r["capability"], r["unit"], r["target"]) for r in rows if bool(r.get("followed")) == followed]


@pytest.mark.parametrize("owner, member, expected", [
    ("java/net/Socket", "connect", java.NETWORK), ("java/net/URI", "create", ""), ("java/net/http/HttpClient", "send", java.NETWORK),
    ("java/net/URLClassLoader", "<init>", java.DYNAMIC), ("java/lang/ProcessBuilder", "start", java.PROCESS),
    ("java/lang/Runtime", "exec", java.PROCESS), ("java/lang/Runtime", "availableProcessors", ""),
    ("java/nio/file/Files", "delete", java.FILES), ("java/io/File", "delete", java.FILES), ("java/io/File", "getName", ""),
    ("java/lang/Class", "forName", java.DYNAMIC), ("java/lang/Class", "getSimpleName", ""),
    ("java/lang/reflect/Method", "invoke", java.DYNAMIC), ("java/lang/System", "getenv", java.CREDENTIALS),
    ("java/lang/System", "getProperty", ""), ("java/util/List", "of", ""),
    ("software/amazon/awssdk/services/s3/S3Client", "putObject", java.NETWORK),
    ("software/amazon/awssdk/services/s3/model/PutObjectRequest", "builder", ""),
    ("software/amazon/awssdk/auth/credentials/DefaultCredentialsProvider", "create", java.CREDENTIALS),
])
def test_the_table(owner, member, expected):
    assert java.capability(owner, member) == expected


def test_a_direct_use_with_its_constant():
    rows = java.rows([cls(A, FILE_A, {"run": [ref("java/lang/System", "getenv", line=7, constant="HOME")]})])
    assert rows == [{"capability": java.CREDENTIALS, "file": FILE_A, "unit": "A.run", "line": 7, "how": java.CALL,
                     "target": f"{GETENV} HOME"}]


def test_a_lambda_is_counted_to_the_method_that_holds_it():
    bootstrap = [{"index": 0, "handles": [{"owner": A, "name": "lambda$run$0", "descriptor": VOID}]}]
    rows = java.rows([cls(A, FILE_A, {"run": [ref("", "get", kind="InvokeDynamic", bootstrap=0)],
                                      "lambda$run$0": [ref("java/lang/System", "getenv")]}, bootstrap)])
    assert found(rows) == [(java.CREDENTIALS, "A.run", GETENV)] and found(rows, followed=True) == []


def test_a_method_reference_to_the_jdk_is_a_use():
    bootstrap = [{"index": 0, "handles": [{"owner": "java/lang/System", "name": "getenv", "descriptor": VOID}]}]
    rows = java.rows([cls(A, FILE_A, {"run": [ref("", "apply", kind="InvokeDynamic", bootstrap=0)]}, bootstrap)])
    assert [(r["capability"], r["how"]) for r in rows] == [(java.CREDENTIALS, java.HANDLE)]


def test_a_use_is_followed_through_the_product_and_through_a_cycle():
    classes = [cls(A, FILE_A, {"run": [ref(B, "middle", line=4)]}),
               cls(B, FILE_B, {"middle": [ref(B, "deep"), ref(A, "run")], "deep": [ref("java/nio/file/Files", "writeString")]})]
    rows = java.rows(classes)
    assert found(rows) == [(java.FILES, "B.deep", WRITE)]
    assert sorted(found(rows, followed=True)) == [(java.FILES, "A.run", WRITE), (java.FILES, "B.middle", WRITE)]
    assert next(r["line"] for r in rows if r["unit"] == "A.run") == 4


PORT, FILE_PORT = "pkg/Port", "src/main/java/pkg/Port.java"


def test_a_call_through_a_type_reaches_the_methods_of_its_subtypes():
    classes = [cls(A, FILE_A, {"run": [ref(PORT, "put", kind="InterfaceMethod")]}), cls(PORT, FILE_PORT, {}),
               cls(B, FILE_B, {"put": [ref("java/net/Socket", "connect")]}, supers=[PORT])]
    assert found(java.rows(classes), followed=True) == [(java.NETWORK, "A.run", "java.net.Socket.connect")]


def test_a_call_does_not_reach_a_method_of_the_same_name_in_an_unrelated_class():
    classes = [cls(A, FILE_A, {"run": [ref(PORT, "put", kind="InterfaceMethod")]}), cls(PORT, FILE_PORT, {}),
               cls(B, FILE_B, {"put": [ref("java/net/Socket", "connect")]})]
    assert found(java.rows(classes), followed=True) == []


def test_a_call_on_a_subtype_reaches_the_method_it_inherits():
    classes = [cls(A, FILE_A, {"run": [ref(B, "put")]}), cls(B, FILE_B, {}, supers=[PORT]),
               cls(PORT, FILE_PORT, {"put": [ref("java/net/Socket", "connect")]})]
    assert found(java.rows(classes), followed=True) == [(java.NETWORK, "A.run", "java.net.Socket.connect")]


def test_a_use_a_unit_makes_itself_is_not_also_followed():
    classes = [cls(A, FILE_A, {"run": [ref("java/lang/System", "getenv"), ref(A, "other")], "other": [ref("java/lang/System", "getenv")]})]
    assert found(java.rows(classes), followed=True) == []


def test_the_same_classes_give_the_same_rows_in_any_order():
    classes = [cls(A, FILE_A, {"run": [ref(B, "deep")]}), cls(B, FILE_B, {"deep": [ref("java/nio/file/Files", "writeString")]})]
    assert java.rows(classes) == java.rows(classes[::-1])
